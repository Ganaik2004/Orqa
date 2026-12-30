import os
import sqlite3
from pathlib import Path

from orqa.errors import ConflictError, NotFoundError
from orqa.types import LifecycleState, Project, WorktreeStatus, Worktree

from .schema import ensure_schema

"""
the store.py is the single gate way to .orqa.db . Nothing else writes SQL.

"""

# def _parse_session_type(value: str) -> SessionType:
#     return  SessionType.AGENT


# def _parse_lifecycle_state(value: str) -> LifecycleState:
#     try:
#         return LifecycleState(value)
#     except ValueError:
#         return LifecycleState.IDLE


# def _parse_name_source(value: str | None) -> SessionNameSource | None:
#     if value is None:
#         return None
#     try:
#         return SessionNameSource(value)
#     except ValueError:
#         return None




def data_home() -> Path:
    """This function is only giving you the path where the database file shoudl be there."""
    override = os.environ.get("ORQA_HOME")
    if override:
        return Path(override)
    return Path.home() / ".orqa"


def ensure_data_dir() -> Path:
    """Create ~/.orqa/ and its config.json (mode 0600) if they don't exist.

    config.json will later hold machine-specific settings."""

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
        self.conn = sqlite3.connect(str(db_path) , check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        ensure_schema(self.conn)

    def close(self) -> None:
        self.conn.close()

    def add_project(self, project: Project) -> None:
        if self.get_project(project.id) is not None:
            raise ConflictError(f"Project '{project.id}' already exists.", project.id)
        self.conn.execute(
            "INSERT INTO projects "
            "(id, absolutePath, prefix, isGit, defaultBranch, createdAt,"
            " hidden, directSessionSeq, nextWorktreeNum)  "
            "VALUES (?, ?, ?, ?, ?, ?, ?, 0, 1)",
            (
                project.id,
                project.path,
                project.prefix,
                int(project.is_git),
                project.default_branch,
                project.created_at,
                int(project.hidden),
            ),
        )
        self.conn.commit()

    def get_project(self, project_id: str) -> Project | None:
        row = self.conn.execute(
            "SELECT id, absolutePath, prefix, isGit, defaultBranch, createdAt, hidden "
            "FROM projects WHERE id = ?",
            (project_id,),
        ).fetchone()

        return self._row_to_project(row) if row is not None else None

    def get_all_projects(self) -> list[Project]:
        rows = self.conn.execute(
            "SELECT id, absolutePath, prefix, isGit, defaultBranch, createdAt, hidden FROM projects"
        ).fetchall()

        return [self._row_to_project(row) for row in rows]

    def delete_project(self, project_id: str) -> None:
        cur = self.conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        self.conn.commit()
        if cur.rowcount == 0:
            raise NotFoundError(f"Project '{project_id}' not found.")

    def add_worktree(self , worktree : Worktree) -> None:
        if self.get_worktree(worktree.id) is not  None:
            raise ConflictError(f"Worktree '{worktree.id}' already exists.", worktree.id)

        self.conn.execute(

            "INSERT INTO worktrees "
            "(id, projectId, name, branch, baseBranch, baseSha, createdAt, pinnedAt,"
            " hiddenAt, sortOrder, agentSeq, branchIsPlaceholder) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)",
            (
                worktree.id,
                worktree.project_id,
                worktree.name,
                worktree.branch,
                worktree.base_branch,
                worktree.base_sha,
                worktree.created_at,
                worktree.pinned_at,
                worktree.hidden_at,
                worktree.sort_order,
                int(worktree.branch_is_placeholder),
            ),
        )

        self.conn.commit()

    def get_worktree(self, worktree_id : str) -> Worktree | None:
        row = self.conn.execute(
            "SELECT id, projectId, name, branch, baseBranch, baseSha, createdAt,"
            " pinnedAt, hiddenAt, sortOrder, branchIsPlaceholder "
            "FROM worktrees WHERE id = ?",
            (worktree_id,),
        ).fetchone()

        return self._row_to_worktree(row) if row is not None else None

    def get_worktrees_for_project(self, project_id : str) -> list[Worktree]:
        rows = self.conn.execute(
            "SELECT id, projectId, name, branch, baseBranch, baseSha, createdAt,"
            " pinnedAt, hiddenAt, sortOrder, branchIsPlaceholder "
            "FROM worktrees WHERE projectId = ? ORDER BY sortOrder ASC",
            (project_id,),
        ).fetchall()

        return [self._row_to_worktree(row) for row in rows]

    def delete_worktree(self , worktree_id : str) -> None:
        cur = self.conn.execute("DELETE FROM worktrees WHERE id = ?", (worktree_id,))
        self.conn.commit()
        if cur.rowcount==0:
            raise NotFoundError(f"Worktree '{worktree_id}' not found.")
    def set_project_hidden(self, project_id: str, hidden: bool) -> bool:
        cursor = self.conn.execute(
            "UPDATE projects SET hidden = ? WHERE id = ?",
            (1 if hidden else 0, project_id),
        )
        self.conn.commit()
        return cursor.rowcount > 0

    def rename_worktree(self, worktree_id : str , name : str | None) -> None:
        cur = self.conn.execute(
            "UPDATE worktrees SET name = ? WHERE id = ?" , (name , worktree_id)
        )
        self.conn.commit() 
        if cur.rowcount == 0:
            raise NotFoundError(f"Worktree '{worktree_id}' not found.")

    def get_next_worktree_num(self , project_id : str)-> int:
        row = self.conn.execute(
            "SELECT nextWorktreeNum FROM projects WHERE id = ?", (project_id,)
        ).fetchone()

        if row is None:
            raise NotFoundError(f"Project '{project_id}' not found.")

        return int(row["nextWorktreeNum"])

    def set_next_worktree_num(self,project_id : str , num  : int ) -> None:
        cur = self.conn.execute(
            "UPDATE projects SET nextWorktreeNum = ? WHERE id = ?" , (num,project_id )
        )
        self.conn.commit()
        if cur.rowcount == 0:
            raise NotFoundError(f"Project '{project_id}' not found.")

    def add_session(self, session: Session) -> None:
        if self.get_session(session.id) is not None:
            raise ConflictError(f"Session '{session.id}' already exists.", session.id)
        self.conn.execute(
            "INSERT INTO sessions "
            "(id, worktreeId, projectId, sortOrder, type, modeId, name, nameSource,"
            " state, reason, lastTransitionAt, modelOverride, pinnedAt,"
            " initialPrompt, archivedAt) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                session.id,
                session.worktree_id,
                session.project_id,
                session.sort_order,
                session.type.value,
                session.mode_id,
                session.name,
                session.name_source.value if session.name_source else None,
                session.state.value,
                session.reason,
                session.last_transition_at,
                session.model_override,
                session.pinned_at,
                session.initial_prompt,
                session.archived_at,
            ),
        )
        self.conn.commit()

    def get_session(self, session_id: str) -> Session | None:
        row = self.conn.execute(
            "SELECT * FROM sessions WHERE id = ?", (session_id,)
        ).fetchone()
        return self._row_to_session(row) if row is not None else None

    def get_sessions_for_worktree(self, worktree_id: str) -> list[Session]:
        rows = self.conn.execute(
            "SELECT * FROM sessions WHERE worktreeId = ? ORDER BY sortOrder ASC",
            (worktree_id,),
        ).fetchall()
        return [self._row_to_session(row) for row in rows]

    def get_sessions_for_project(self, project_id: str) -> list[Session]:
        rows = self.conn.execute(
            "SELECT * FROM sessions WHERE projectId = ? ORDER BY sortOrder ASC",
            (project_id,),
        ).fetchall()
        return [self._row_to_session(row) for row in rows]

    def update_session_state(
        self, session_id: str, state: LifecycleState, reason: str | None, last_transition_at: str
    ) -> bool:
        cur = self.conn.execute(
            "UPDATE sessions SET state = ?, reason = ?, lastTransitionAt = ? WHERE id = ?",
            (state.value, reason, last_transition_at, session_id),
        )
        self.conn.commit()
        return cur.rowcount > 0

    def rename_session(
        self, session_id: str, name: str | None, name_source: SessionNameSource | None = None
    ) -> None:
        cur = self.conn.execute(
            "UPDATE sessions SET name = ?, nameSource = ? WHERE id = ?",
            (name, name_source.value if name_source else None, session_id),
        )
        self.conn.commit()
        if cur.rowcount == 0:
            raise NotFoundError(f"Session '{session_id}' not found.")

    def delete_session(self, session_id: str) -> None:
        cur = self.conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
        self.conn.commit()
        if cur.rowcount == 0:
            raise NotFoundError(f"Session '{session_id}' not found.")

    def get_next_agent_seq(self , worktree_id : str) -> int:
        row = self.conn.execute(
            "SELECT agentSeq FROM worktrees WHERE id = ?" , (worktree_id,)
        ).fetchone()
        if row is None:
            raise NotFoundError(f"Worktree '{worktree_id}' not found.")
        return int(row["agentSeq"])

    def set_next_agent_seq(self , worktree_id: str , seq : int) -> None:
        cur = self.conn.execute(
            "UPDATE worktrees SET agentSeq = ? WHERE id = ?" , (seq,worktree_id)
        )
        self.conn.commit()
        if cur.rowcount == 0:
            raise NotFoundError(f"Worktree '{worktree_id}' not found.")

    def set_worktree_sort_order(self, worktree_id: str, sort_order: float) -> bool:
        cursor = self.conn.execute(
            "UPDATE worktrees SET sortOrder = ? WHERE id = ?",
            (sort_order, worktree_id),
        )
        self.conn.commit()
        return cursor.rowcount > 0


    def set_session_sort_order(self, session_id: str, sort_order: float) -> bool:
        cursor = self.conn.execute(
            "UPDATE sessions SET sortOrder = ? WHERE id = ?",
            (sort_order, session_id),
        )
        self.conn.commit()
        return cursor.rowcount > 0


    
    @staticmethod
    def _row_to_project(row: sqlite3.Row) -> Project:
        return Project(
            id=row["id"],
            name=row["name"],
            repo_path=row["repoPath"],
            created_at=row["createdAt"],
            hidden=bool(row["hidden"]),
        )


    @staticmethod
    def _row_to_worktree(row: sqlite3.Row) -> Worktree:
        return Worktree(
            id=row["id"],
            project_id=row["projectId"],
            name=row["name"],
            label=row["label"],
            branch=row["branch"],
            base_branch=row["baseBranch"],
            path=row["path"],
            status=WorktreeStatus(row["status"]),
            created_at=row["createdAt"],
        )


    @staticmethod
    def _row_to_session(row: sqlite3.Row) -> AgentSession:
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