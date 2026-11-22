import os
import sqlite3
from pathlib import Path 

from orqa.errors import ConflictError , NotFoundError
from orqa.types import Project

from .schema import ensure_schema

def data_home() -> Path:
    """ This function is only giving you the path where the database file shoudl be there."""
    override = os.environ.get("ORQA_HOME")
    if override:
        return Path(override)
    return Path.home() / ".orqa"

def ensure_data_dir() -> Path:

    """The Path we have but we need to make the file in that path this
      function do it . It also make the config.json filw which later user to store the config depend on the machine to machine."""

    home = data_home()
    home.mkdir(parents=True , exist_ok=True)
    config = home / "config.json"
    if not config.exists():
        config.write_text("{}\n" , encoding="utf-8")
        os.chmod(config , 0o600)
    return home


class Store:


    def __init__(self , db_path : Path | None = None ) -> None:
        if db_path is None:
            db_path = ensure_data_dir() / ".orqa.db"
        db_path.parent.mkdir(parents = True , exist_ok=True)
        self.conn = sqlite3.connect(str(db_path))
        self.conn.row_factory = sqlite3.Row
        ensure_schema(self.conn) 

    def close(self) -> None:
        self.conn.close()

    def add_project(self, project : Project )-> None:
        if self.get_project(project.id) is not None:
            raise ConflictError(f"Project '{project.id}' already exists." , project.id)
        self.conn.execute(
            "INSERT INTO projects "
                            "(id, absolutePath, prefix, isGit, defaultBranch, createdAt, hidden, directSessionSeq, nextWorktreeNum)  "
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
                           "FROM projects WHERE id = ?", (project_id,),
        ).fetchone()

        return self._row_to_project(row) if row is not None  else None 

    def get_all_projects(self) -> list[Project]:
        rows = self.conn.execute(
                "SELECT id, absolutePath, prefix, isGit, defaultBranch, createdAt, hidden "
                "FROM projects"
            ).fetchall()

        return [self._row_to_project(row)  for row in rows]

    def delete_project(self , project_id : str) -> None:
        cur  = self.conn.execute("DELETE FROM projects WHERE id = ?" , (project_id,))
        self.conn.commit()
        if cur.rowcount == 0:
            raise NotFoundError(f"Project '{project_id}' not found.")

    @staticmethod
    def _row_to_project(row : sqlite3.Row) -> Project:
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

    


    