import subprocess

def _run_git(args : list[str] , cwd : str ) -> str | None:
    try:
        result = subprocess.run(
            ["git" , *args] , 
            cwd = cwd ,
            capture_output=True,
            text= True,
            check = False,
        )

    except (OSError , subprocess.SubprocessError):
        return None

    if result.returncode != 0:
        return None

    return result.stdout.strip()
    



def is_git_repo(dir_path : str) -> bool:
    return _run_git(["-C" , dir_path , "rev-parse" , "--git-dir"] , dir_path) is not None 


def detect_default_branch(repo_path : str ) -> str | None:
    ref = _run_git ( ["-C" , repo_path, "symbolic-ref" , "refs/remotes/origin/HEAD"], repo_path)
    if ref:
        branch  = ref.rsplit("/" , 1)[-1]
        if branch:
            return branch

    if _run_git(["-C", repo_path, "rev-parse", "--verify", "master"], repo_path) is not None:
        return "master"

    if _run_git(["-C", repo_path, "rev-parse", "--verify", "main"], repo_path) is not None:
        return "main"

    output =_run_git(["-C" , repo_path , "branch" , "--list"], repo_path)
    if output:
        lines = [line.lstrip("* ").strip() for line in output.splitlines() if line.strip()]
        if lines:
            return lines[0]

    return None