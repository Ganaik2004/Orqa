import os
import sqlite3
from pathlib import Path

from orqa.errors import ConflictError, NotFoundError
from orqa.types import Project, Worktree

from .schema import ensure_schema

"""
the store.py is the single gate way to .orqa.db . Nothing else writes SQL.

"""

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
        self.conn = sqlite3.connect(str(db_path))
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
            raise ConflictError(f"Worktree '{worktree.id}' is already exits.", worktree.id)

        self.conn.execute(

            "INSERT INTO worktrees "
            "(id, projectId, name, branch, baseBranch, baseSha, createdAt, pinnedAt,"
            " hiddenAt, sortOrder, terminalSeq, agentSeq, branchIsPlaceholder) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, ?)",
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

        return self._row_to_worktree(row) if row is not None else row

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
            raise NotFoundError(f"Project '{project_id} not found.'")

        return int(row["nextWorktreeNum"])

    def set_next_worktree_num(self,project_id : str , num  : int ) -> None:
        cur = self.conn.execute(
            "UPDATE projects SET nextWorktreeNum = ? WHERE id = ?" , (num,project_id )
        )
        self.conn.commit()
        if cur.rowcount == 0:
            raise NotFoundError(f"Project '{project_id}' not found.")

    @staticmethod
    def _row_to_worktree(row:sqlite3.Row) -> Worktree:
        return Worktree(
            id=row["id"],
            project_id=row["projectId"],
            name=row["name"],
            branch=row["branch"],
            base_branch=row["baseBranch"],
            base_sha=row["baseSha"],
            created_at=row["createdAt"],
            pinned_at=row["pinnedAt"],
            hidden_at=row["hiddenAt"],
            sort_order=row["sortOrder"],
            branch_is_placeholder=bool(row["branchIsPlaceholder"]),
        )

    @staticmethod
    def _row_to_project(row: sqlite3.Row) -> Project:
        return Project(
            id=row["id"],
            name=row["id"],
            path=row["absolutePath"],
            prefix=row["prefix"],
            is_git=bool(row["isGit"]),
            default_branch=row["defaultBranch"],
            created_at=row["createdAt"],
            hidden=bool(row["hidden"]),
        )
