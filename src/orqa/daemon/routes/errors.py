from fastapi import HTTPException

from orqa.errors import CliError, ExitCode


def raise_http(e: CliError) -> None:
        status = {ExitCode.NOT_FOUND: 404, ExitCode.CONFLICT: 409}.get(e.exit_code, 400)  # type: ignore[call-overload]
        raise HTTPException(status_code=status, detail=e.message)

