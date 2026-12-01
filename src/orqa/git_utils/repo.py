import subprocess

"""

Unified place for all git commands.

Every other file in the project calls these functions
instead of running git directly.
"""



class GitError(Exception):
    """
    Raised exception when the git command fails.
    """
    def __init__(self, git_args : list[str] , stderr : str) -> None:
        super().__init__(f"git {' '.join(git_args)} failed: {stderr}")
        self.git_args = git_args
        self.stderr = stderr

    



def _run_git(args: list[str], cwd: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False,
        )

    except (OSError, subprocess.SubprocessError):
        return None

    if result.returncode != 0:
        return None

    return result.stdout.strip()

def _run_git_checked(args : list[str] , cwd : str) -> str:
    try:
        result = subprocess.run(
            ["git" , *args] , 
            cwd = cwd ,
            capture_output=True,
            text = True,
            check = False
        )
    except (OSError , subprocess.SubprocessError) as e:
        raise GitError(args , str(e)) from e

    if result.returncode != 0:
        raise GitError(args , result.stderr.strip())

    return result.stdout.strip()


def is_git_repo(dir_path: str) -> bool:
    return _run_git(["-C", dir_path, "rev-parse", "--git-dir"],
                 dir_path) is not None


def detect_default_branch(repo_path: str) -> str | None:
    ref = _run_git(["-C", repo_path, "symbolic-ref", "refs/remotes/origin/HEAD"], repo_path)
    if ref:
        branch = ref.rsplit("/", 1)[-1]
        if branch:
            return branch

    if _run_git(["-C", repo_path, "rev-parse", "--verify", "master"], repo_path) is not None:
        return "master"

    if _run_git(["-C", repo_path, "rev-parse", "--verify", "main"], repo_path) is not None:
        return "main"

    output = _run_git(["-C", repo_path, "branch", "--list"], repo_path)
    if output:
        lines = [line.lstrip("* ").strip() for line in output.splitlines() if line.strip()]
        if lines:
            return lines[0]

    return None


def branch_exists(repo_path : str , branch : str) -> bool:
    return _run_git(
        ["-C" , repo_path ,"rev-parse" ,  "--verify" , branch],repo_path ) is not None


def rev_parse(repo_path: str , ref : str) -> str:
    return _run_git_checked(
        ["-C" , repo_path , "rev-parse" , ref] , repo_path)

def worktree_add(repo_path : str , worktree_path: str , branch : str , base_branch : str) -> None:
    _run_git_checked(
        ["-C" , repo_path , "worktree" , "add" , "-b" , branch , worktree_path , base_branch ]
        , repo_path)

def worktree_remove(repo_path:str , worktree_path : str ) -> None:
    _run_git_checked(
        ["-C" , repo_path , "worktree" , "remove" , "--force" , worktree_path] ,repo_path)

