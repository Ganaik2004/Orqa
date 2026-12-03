from enum import IntEnum

""" The Command send the code which represent the execution of the commad . 
Exit code is not specified then after every command run it will give the random exit code . """

class ExitCode(IntEnum):
    SUCCESS = 0
    FAILURE = 1
    NOT_FOUND = 2
    CONFLICT = 3
    DAEMON_DOWN = 4
    UNAUTHORIZED = 5


class CliError(Exception):
    def __init__(self, message: str, exit_code: int = ExitCode.FAILURE) -> None:
        super().__init__(message)
        self.message = message
        self.exit_code = exit_code


class NotFoundError(CliError):
    def __init__(self, message: str) -> None:
        super().__init__(message, ExitCode.NOT_FOUND)


class ConflictError(CliError):
    def __init__(self, message: str, conflict_with: str | None = None) -> None:
        super().__init__(message, ExitCode.CONFLICT)
        self.conflict_with = conflict_with
