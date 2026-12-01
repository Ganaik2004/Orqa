from dataclasses import dataclass

from orqa.git_utils.repo import branch_exists

MAX_LEN = 200

@dataclass(frozen=True)
class ValidationResult:
    ok : bool
    reason : str | None = None

def _valid_chars(name:str) -> bool:
    if not name:
        return False

    first = name[0]
    if not (first.isascii() and first.isalnum()):
        return False

    return all(c.isascii() and (c.isalnum() or c in "._/-")  for c in name[1:])

def validate_branch(name:str) -> ValidationResult:
    if name.strip() == "":
        return ValidationResult(False , "Branch name cannot be empty")
    if len(name) > MAX_LEN:
        return ValidationResult(False , f"Branch name exceeds {MAX_LEN} character limit")

    if ".." in name:
        return ValidationResult(False , 'Branch name cannot contain ".."')

    if not _valid_chars(name):
        return ValidationResult(
            False , "Branch name must start with an alphanumeric character"
            "and contain only [a-zA-Z0-9._/-]"
        )
    return ValidationResult(True)

def branch_exists_in_repo(repo_path: str , branch : str) -> bool:
    return branch_exists(repo_path , branch)