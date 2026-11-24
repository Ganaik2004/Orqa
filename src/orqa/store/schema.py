import sqlite3


def ensure_schema(conn: sqlite3.Connection) -> None:
    """Create the projects table if absent and apply required pragmas."""
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS projects (
            id TEXT PRIMARY KEY,
            absolutePath TEXT NOT NULL,
            prefix TEXT NOT NULL,
            isGit INTEGER NOT NULL,
            defaultBranch TEXT,
            createdAt TEXT NOT NULL,
            hidden INTEGER NOT NULL DEFAULT 0,
            directSessionSeq INTEGER NOT NULL DEFAULT 0,
            nextWorktreeNum INTEGER NOT NULL DEFAULT 1
        );
        """
    )
    conn.commit()
