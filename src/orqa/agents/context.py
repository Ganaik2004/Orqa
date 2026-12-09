from orqa.store.store import data_home
from orqa.types import Session


def build_orqa_env(* , project_id : str , worktree_id : str | None , session : Session) -> dict[str , str]:
    env = {
        "ORQA_SESSION" : session.id,
        "ORQA_PROJECT" : project_id , 
        "ORQA_DATA_DIR" : str(data_home() / "projects" / project_id),
    }

    if worktree_id is not None:
        env["ORQA_WORKTREE"] = worktree_id
    return env