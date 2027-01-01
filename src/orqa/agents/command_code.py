import asyncio
import json
import os
from collections import deque
from typing import Any

from orqa.agents.adapter import (
    PROTOCOL_VERSION,
    AgentAdapter,
    InitializeResult,
    NewSessionResult,
    PromptTurn,
    PromptTurnOutcome,
)
from orqa.errors import CliError
from orqa.proc.spawn import capture_shell_path, check_binary

REQUEST_TIMEOUT = 30.0


class _TurnState:
    """Everything one prompt turn needs while it is running."""

    def __init__(self, request_id: int) -> None:
        self.request_id = request_id
        self.answered = False
        self.updates: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue()
        self.out_of_band: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue()


class CommandCodeAdapter(AgentAdapter):
    """One Command Code ACP connection: `cmd acp` as a child process, JSON-RPC over stdio."""

    def __init__(self, binary: str = "cmd", args: list[str] | None = None) -> None:
        self._binary = binary
        self._args = args if args is not None else ["acp"]
        self._proc: asyncio.subprocess.Process | None = None
        self._reader_task: asyncio.Task[None] | None = None
        self._stderr_task: asyncio.Task[None] | None = None
        self._stderr_tail: deque[str] = deque(maxlen=5)
        self._write_lock = asyncio.Lock()
        self._next_id = 0
        self._pending: dict[int, asyncio.Future[dict[str, Any]]] = {}
        self._turn: _TurnState | None = None
        self._acp_session_id: str | None = None

    # ---------- process + wire ----------

    async def _start(self) -> None:
        path = capture_shell_path()
        binary = check_binary(self._binary, path)
        env = dict(os.environ)
        env["PATH"] = path
        self._proc = await asyncio.create_subprocess_exec(
            binary, *self._args,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
            limit=1024 * 1024,
        )
        self._reader_task = asyncio.create_task(self._read_loop())
        self._stderr_task = asyncio.create_task(self._drain_stderr())

    async def _send(self, message: dict[str, Any]) -> None:
        proc = self._proc
        if proc is None or proc.stdin is None:
            raise CliError("Command Code adapter is not running.")
        data = (json.dumps(message) + "\n").encode("utf-8")
        async with self._write_lock:
            proc.stdin.write(data)
            await proc.stdin.drain()

    async def _request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        if self._proc is None:
            raise CliError("Command Code adapter is not running. Call initialize() first.")
        self._next_id += 1
        request_id = self._next_id
        future: asyncio.Future[dict[str, Any]] = asyncio.get_running_loop().create_future()
        self._pending[request_id] = future
        await self._send({"jsonrpc": "2.0", "id": request_id, "method": method, "params": params})
        try:
            return await asyncio.wait_for(future, timeout=REQUEST_TIMEOUT)
        except TimeoutError as exc:
            raise CliError(f"adapter did not answer {method} within {REQUEST_TIMEOUT:.0f}s") from exc
        finally:
            self._pending.pop(request_id, None)

    async def _read_loop(self) -> None:
        proc = self._proc
        if proc is None or proc.stdout is None:
            return
        while True:
            line = await proc.stdout.readline()
            if not line:
                break
            try:
                message = json.loads(line)
            except json.JSONDecodeError:
                continue
            await self._dispatch(message)
        self._fail_pending("the adapter closed its output")

    async def _drain_stderr(self) -> None:
        proc = self._proc
        if proc is None or proc.stderr is None:
            return
        while True:
            line = await proc.stderr.readline()
            if not line:
                return
            self._stderr_tail.append(line.decode("utf-8", errors="replace").rstrip())

    async def _dispatch(self, message: dict[str, Any]) -> None:
        if "id" in message and ("result" in message or "error" in message):
            self._finish_request(message)
            return
        method = message.get("method")
        if not isinstance(method, str):
            return
        if "id" in message:
            await self._answer_request(message)
        else:
            self._handle_notification(message)

    def _finish_request(self, message: dict[str, Any]) -> None:
        request_id = message["id"]
        turn = self._turn
        if turn is not None and turn.request_id == request_id and not turn.answered:
            turn.answered = True
            turn.updates.put_nowait(None)
        future = self._pending.get(request_id)
        if future is None or future.done():
            return
        if "error" in message:
            error = message.get("error") or {}
            future.set_exception(CliError(f"adapter error: {error.get('message', error)}"))
        else:
            future.set_result(message.get("result") or {})

    def _handle_notification(self, message: dict[str, Any]) -> None:
        if message.get("method") != "session/update":
            return
        params = message.get("params") or {}
        if self._acp_session_id is not None and params.get("sessionId") != self._acp_session_id:
            return
        update = params.get("update")
        if not isinstance(update, dict) or self._turn is None:
            return
        if self._turn.answered:
            self._turn.out_of_band.put_nowait(update)
        else:
            self._turn.updates.put_nowait(update)

    async def _answer_request(self, message: dict[str, Any]) -> None:
        request_id = message["id"]
        method = message.get("method")
        if method == "session/request_permission":
            params = message.get("params") or {}
            options = params.get("options") or []
            reject = next((o for o in options if o.get("kind") == "reject_once"), None)
            if reject is not None:
                outcome: dict[str, Any] = {"outcome": "selected", "optionId": reject.get("optionId")}
            else:
                outcome = {"outcome": "cancelled"}
            await self._send({"jsonrpc": "2.0", "id": request_id, "result": {"outcome": outcome}})
            return
        await self._send({
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        })

    def _fail_pending(self, reason: str) -> None:
        detail = f" ({self._stderr_tail[-1]})" if self._stderr_tail else ""
        error = CliError(f"Command Code adapter stopped: {reason}{detail}")
        for future in list(self._pending.values()):
            if not future.done():
                future.set_exception(error)
        self._pending.clear()
        turn = self._turn
        if turn is not None:
            if not turn.answered:
                turn.answered = True
                turn.updates.put_nowait(None)
            turn.out_of_band.put_nowait(None)

    async def initialize(self) -> InitializeResult:
        if self._proc is None:
            await self._start()
        result = await self._request("initialize", {
            "protocolVersion": PROTOCOL_VERSION,
            "clientCapabilities": {"fs": {"readTextFile": False, "writeTextFile": False}},
            "clientInfo": {"name": "orqa", "version": "0.0.1"},
        })
        return InitializeResult.model_validate(result)

    async def new_session(self, cwd: str) -> NewSessionResult:
        result = await self._request("session/new", {"cwd": cwd, "mcpServers": []})
        parsed = NewSessionResult.model_validate(result)
        self._acp_session_id = parsed.session_id
        return parsed

    async def set_mode(self, session_id: str, mode_id: str) -> None:
        await self._request("session/set_mode", {"sessionId": session_id, "modeId": mode_id})

    async def send_prompt(self, session_id: str, prompt: str) -> PromptTurn:
        self._next_id += 1
        request_id = self._next_id
        turn = _TurnState(request_id)
        self._turn = turn
        future: asyncio.Future[dict[str, Any]] = asyncio.get_running_loop().create_future()
        self._pending[request_id] = future
        await self._send({
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "session/prompt",
            "params": {"sessionId": session_id, "prompt": [{"type": "text", "text": prompt}]},
        })

        async def result_coro() -> PromptTurnOutcome:
            try:
                result = await future
            finally:
                self._pending.pop(request_id, None)
            return PromptTurnOutcome.model_validate(result)

        async def updates_iter():
            while True:
                item = await turn.updates.get()
                if item is None:
                    break
                yield item

        async def out_of_band_iter():
            while True:
                item = await turn.out_of_band.get()
                if item is None:
                    break
                yield item

        return PromptTurn(
            updates=updates_iter(),
            result=result_coro(),
            out_of_band=out_of_band_iter(),
        )

    async def cancel(self, session_id: str) -> None:
        await self._send({
            "jsonrpc": "2.0",
            "method": "session/cancel",
            "params": {"sessionId": session_id},
        })

    async def dispose(self) -> None:
        proc = self._proc
        if proc is not None and proc.returncode is None:
            proc.terminate()
            try:
                await asyncio.wait_for(proc.wait(), timeout=5)
            except TimeoutError:
                proc.kill()
                await proc.wait()
        for task in (self._reader_task, self._stderr_task):
            if task is not None:
                task.cancel()
                try:
                    await task
                except (asyncio.CancelledError, Exception):
                    pass
        self._proc = None
        self._reader_task = None
        self._stderr_task = None









        