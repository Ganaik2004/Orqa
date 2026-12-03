from dataclasses import dataclass

from orqa.git_utils.repo import branch_exists

MAX_LEN = 200


"""
This is present so that the brach validator can give the uniform answer . 

"""

@dataclass(frozen=True)
class ValidationResult:
    ok : bool
    reason : str | None = None


"""
This function will check the first characted which should be alpha numeric and the char should be only present in the englih keyboard.
"""

def _valid_chars(name:str) -> bool:
    if not name:
        return False

    first = name[0]
    if not (first.isascii() and first.isalnum()):
        return False

    return all(c.isascii() and (c.isalnum() or c in "._/-")  for c in name[1:])

"""
4 rules are applied there 
1) Fist check where the string is empty or not after the removinf the extra spaces from start and end.
2) The length of the branch name should be less then 200 
3) the branch name shoudl not contain ".."
4) Then check each character from the above function if not raise error.
5) if all check pass return standard response .
"""

def validate_branch(name:str) -> ValidationResult:
    if name.strip() == "":
        return ValidationResult(False , "Branch name cannot be empty")
    if len(name) > MAX_LEN:
        return ValidationResult(False , f"Branch name exceeds {MAX_LEN} character limit")

    if ".." in name:
        return ValidationResult(False , 'Branch name cannot contain ".."')

    if not _valid_chars(name):
        return ValidationResult(
            False, "Branch name must start with an alphanumeric character "
            "and contain only [a-zA-Z0-9._/-]",
        )
    return ValidationResult(True)

def branch_exists_in_repo(repo_path: str , branch : str) -> bool:
    return branch_exists(repo_path , branch)