import os
import sqlite3
from pathlib import Path

from orqa.errors import ConflictError, NotFoundError
from orqa.timeutil import now_iso
from orqa.types import AgentSession, ChatEvent, ChatEventType, LifecycleState, Project, Worktree, WorktreeStatus

from .schema import ensure_schema


def data_home() -> Path:
    """Return the folder where the database file lives (override with ORQA_HOME)."""
    override = os.environ.get("ORQA_HOME")
    if override:
        return Path(override)
    return Path.home() / ".orqa"


def ensure_data_dir() -> Path:
    """Create ~/.orqa/ and its config.json (mode 0600) if they don't exist."""
    home = data_home()
    home.mkdir(parents=True, exist_ok=True)
    config = home / "config.json"
    if not config.exists():
        config.write_text("{}\n", encoding="utf-8")
        os.chmod(config, 0o600)
    return home


class Store:
    def __init__(self, db_path: Path | None = None) -> None:
        if db_path is None:
            db_path = ensure_data_dir() / ".orqa.db"
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        ensure_schema(self.conn, db_path)

    def close(self) -> None:
        self.conn.close()

    # ---- projects ----

    def add_project(self, project: Project) -> None:
        if self.get_project(project.id) is not None:
            raise ConflictError(f"Project '{project.id}' already exists.", project.id)
        self.conn.execute(
            "INSERT INTO projects "
            "(id, name, repoPath, prefix, defaultBranch, createdAt, hidden, nextWorktreeNum) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
            (
                project.id, project.name, project.repo_path, project.prefix,
                project.default_branch, project.created_at, int(project.hidden),
            ),
        )
        self.conn.commit()

    def get_project(self, project_id: str) -> Project | None:
        row = self.conn.execute(
            "SELECT id, name, repoPath, prefix, defaultBranch, createdAt, hidden "
            "FROM projects WHERE id = ?",
            (project_id,),
        ).fetchone()
        return self._row_to_project(row) if row is not None else None

    def get_all_projects(self) -> list[Project]:
        rows = self.conn.execute(
            "SELECT id, name, repoPath, prefix, defaultBranch, createdAt, hidden FROM projects"
        ).fetchall()
        return [self._row_to_project(row) for row in rows]

    def delete_project(self, project_id: str) -> None:
        cur = self.conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        self.conn.commit()
        if cur.rowcount == 0:
            raise NotFoundError(f"Project '{project_id}' not found.")

    def set_project_hidden(self, project_id: str, hidden: bool) -> bool:
        cursor = self.conn.execute(
            "UPDATE projects SET hidden = ? WHERE id = ?",
            (1 if hidden else 0, project_id),
        )
        self.conn.commit()
        return cursor.rowcount > 0

    def get_next_worktree_num(self, project_id: str) -> int:
        row = self.conn.execute(
            "SELECT nextWorktreeNum FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
        if row is None:
            raise NotFoundError(f"Project '{project_id}' not found.")
        return int(row["nextWorktreeNum"])

    def set_next_worktree_num(self, project_id: str, num: int) -> None:
        cur = self.conn.execute(
            "UPDATE projects SET nextWorktreeNum = ? WHERE id = ?", (num, project_id)
        )
        self.conn.commit()
        if cur.rowcount == 0:
            raise NotFoundError(f"Project '{project_id}' not found.")

    # ---- worktrees ----

    def add_worktree(self, worktree: Worktree) -> None:
        if self.get_worktree(worktree.id) is not None:
            raise ConflictError(f"Worktree '{worktree.id}' already exists.", worktree.id)
        self.conn.execute(
            "INSERT INTO worktrees "
            "(id, projectId, name, branch, baseBranch, path, status, createdAt) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                worktree.id, worktree.project_id, worktree.name, worktree.branch,
                worktree.base_branch, worktree.path, worktree.status.value, worktree.created_at,
            ),
        )
        self.conn.commit()

    def get_worktree(self, worktree_id: str) -> Worktree | None:
        row = self.conn.execute(
            "SELECT id, projectId, name, branch, baseBranch, path, status, createdAt "
            "FROM worktrees WHERE id = ?",
            (worktree_id,),
        ).fetchone()
        return self._row_to_worktree(row) if row is not None else None

    def get_worktrees_for_project(self, project_id: str) -> list[Worktree]:
        rows = self.conn.execute(
            "SELECT id, projectId, name, branch, baseBranch, path, status, createdAt "
            "FROM worktrees WHERE projectId = ?",
            (project_id,),
        ).fetchall()
        return [self._row_to_worktree(row) for row in rows]

    def delete_worktree(self, worktree_id: str) -> None:
        cur = self.conn.execute("DELETE FROM worktrees WHERE id = ?", (worktree_id,))
        self.conn.commit()
        if cur.rowcount == 0:
            raise NotFoundError(f"Worktree '{worktree_id}' not found.")

    def rename_worktree(self, worktree_id: str, name: str | None) -> None:
        cur = self.conn.execute(
            "UPDATE worktrees SET name = ? WHERE id = ?", (name, worktree_id)
        )
        self.conn.commit()
        if cur.rowcount == 0:
            raise NotFoundError(f"Worktree '{worktree_id}' not found.")

    # ---- agent sessions ----

    def add_session(self, session: AgentSession) -> None:
        if self.get_session(session.id) is not None:
            raise ConflictError(f"Session '{session.id}' already exists.", session.id)
        self.conn.execute(
            "INSERT INTO agent_sessions "
            "(id, worktreeId, projectId, name, cli, status, acpSessionId, pid, rulesSource, exitReason, createdAt, updatedAt, lastActivityAt) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                session.id, session.worktree_id, session.project_id, session.name, session.cli,
                session.status.value, session.acp_session_id, session.pid, session.rules_source,
                session.exit_reason, session.created_at, session.updated_at, session.last_activity_at,
            ),
        )
        self.conn.commit()

    def get_session(self, session_id: str) -> AgentSession | None:
        row = self.conn.execute(
            "SELECT * FROM agent_sessions WHERE id = ?", (session_id,)
        ).fetchone()
        return self._row_to_agent_session(row) if row is not None else None

    def get_sessions_for_worktree(self, worktree_id: str) -> list[AgentSession]:
        rows = self.conn.execute(
            "SELECT * FROM agent_sessions WHERE worktreeId = ?", (worktree_id,)
        ).fetchall()
        return [self._row_to_agent_session(row) for row in rows]

    def get_sessions_for_project(self, project_id: str) -> list[AgentSession]:
        rows = self.conn.execute(
            "SELECT * FROM agent_sessions WHERE projectId = ?", (project_id,)
        ).fetchall()
        return [self._row_to_agent_session(row) for row in rows]

    def update_session_status(
        self, session_id: str, status: LifecycleState, exit_reason: str | None = None
    ) -> bool:
        cur = self.conn.execute(
            "UPDATE agent_sessions SET status = ?, exitReason = ?, updatedAt = ?, lastActivityAt = ? WHERE id = ?",
            (status.value, exit_reason, now_iso(), now_iso(), session_id),
        )
        self.conn.commit()
        return cur.rowcount > 0

    def update_session_acp_id(self, session_id: str, acp_session_id: str) -> bool:
        cur = self.conn.execute(
            "UPDATE agent_sessions SET acpSessionId = ?, updatedAt = ? WHERE id = ?",
            (acp_session_id, now_iso(), session_id),
        )
        self.conn.commit()
        return cur.rowcount > 0

    def update_session_rules_source(self, session_id: str, rules_source: str | None) -> bool:
        cur = self.conn.execute(
            "UPDATE agent_sessions SET rulesSource = ?, updatedAt = ? WHERE id = ?",  (rules_source, now_iso(), session_id),
        )
        self.conn.commit()
        return cur.rowcount > 0

    def rename_session(self, session_id: str, name: str | None) -> None:
        cur = self.conn.execute(
            "UPDATE agent_sessions SET name = ? WHERE id = ?", (name, session_id)
        )
        self.conn.commit()
        if cur.rowcount == 0:
            raise NotFoundError(f"Session '{session_id}' not found.")

    def delete_session(self, session_id: str) -> None:
        cur = self.conn.execute("DELETE FROM agent_sessions WHERE id = ?", (session_id,))
        self.conn.commit()
        if cur.rowcount == 0:
            raise NotFoundError(f"Session '{session_id}' not found.")

    # ---- chat events ----

    def add_chat_event(self, event: ChatEvent) -> None:
            self.conn.execute(
                "INSERT INTO chat_events "
                "(id, sessionId, seq, rev, type, content, deliveryState,  createdAt) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    event.id, event.session_id, event.seq, event.rev,
                    event.type.value, __import__("json").dumps(event.content),
                    event.delivery_state, event.created_at,
                ),
            )
            self.conn.commit()

    def get_chat_event(self, session_id: str, seq: int) -> ChatEvent  | None:
        row = self.conn.execute(
            "SELECT * FROM chat_events WHERE sessionId = ? AND seq = ?",
            (session_id, seq),
        ).fetchone()
        return self._row_to_chat_event(row) if row is not None else None

    def update_chat_event(self, event: ChatEvent) -> bool:
        cur = self.conn.execute(
            "UPDATE chat_events SET rev = ?, type = ?, content = ?, deliveryState = ? "
            "WHERE sessionId = ? AND seq = ?",
            (
                event.rev, event.type.value, __import__("json").dumps(event.content),
                event.delivery_state, event.session_id, event.seq,
            ),
        )
        self.conn.commit()
        return cur.rowcount > 0

    def get_chat_events(self, session_id: str, after_seq: int = 0,limit: int = 50) -> list[ChatEvent]:
        rows = self.conn.execute(
            "SELECT * FROM chat_events WHERE sessionId = ? AND seq > ? "
            "ORDER BY seq ASC, rev ASC LIMIT ?",
            (session_id, after_seq, limit),
        ).fetchall()
        return [self._row_to_chat_event(row) for row in rows]

    def get_max_seq(self, session_id: str) -> int:
        row = self.conn.execute(
            "SELECT COALESCE(MAX(seq), 0) as max_seq FROM chat_events WHERE sessionId = ?",
            (session_id,),
        ).fetchone()
        return int(row["max_seq"]) if row is not None else 0

    def get_chat_event_by_tool_call_id(self, session_id: str, tool_call_id: str) -> ChatEvent | None:
        rows = self.conn.execute(
            "SELECT * FROM chat_events WHERE sessionId = ? AND type = ?",
            (session_id, "tool_call"),
        ).fetchall()
        for row in rows:
            event = self._row_to_chat_event(row)
            if event.content.get("toolCallId") == tool_call_id:
                return event
        return None





    # ---- row converters ----

    @staticmethod
    def _row_to_project(row: sqlite3.Row) -> Project:
        return Project(
            id=row["id"],
            name=row["name"],
            repo_path=row["repoPath"],
            prefix=row["prefix"],
            default_branch=row["defaultBranch"],
            created_at=row["createdAt"],
            hidden=bool(row["hidden"]),
        )

    @staticmethod
    def _row_to_worktree(row: sqlite3.Row) -> Worktree:
        return Worktree(
            id=row["id"],
            project_id=row["projectId"],
            name=row["name"],
            branch=row["branch"],
            base_branch=row["baseBranch"],
            path=row["path"],
            status=WorktreeStatus(row["status"]),
            created_at=row["createdAt"],
        )

    @staticmethod
    def _row_to_agent_session(row: sqlite3.Row) -> AgentSession:
        return AgentSession(
            id=row["id"],
            worktree_id=row["worktreeId"],
            project_id=row["projectId"],
            name=row["name"],
            cli=row["cli"],
            status=LifecycleState(row["status"]),
            acp_session_id=row["acpSessionId"],
            pid=row["pid"],
            rules_source=row["rulesSource"],
            exit_reason=row["exitReason"],
            created_at=row["createdAt"],
            updated_at=row["updatedAt"],
            last_activity_at=row["lastActivityAt"],
        )

    @staticmethod
    def _row_to_chat_event(row: sqlite3.Row) -> ChatEvent:
        import json
        return ChatEvent(
            id=row["id"],
            session_id=row["sessionId"],
            seq=row["seq"],
            rev=row["rev"],
            type=ChatEventType(row["type"]),
            content=json.loads(row["content"]),
            delivery_state=row["deliveryState"],
            created_at=row["createdAt"],
        )