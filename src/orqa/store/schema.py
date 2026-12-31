import os
import shutil
import sqlite3
from pathlib import Path

SCHEMA_VERSION = 2

def add_column_if_missing(conn: sqlite3.Connection , table : str , column: str , ddl : str) -> None:
    cols = [row[1] for row in conn.execute(f"PRAGMA table_info({table})")]

    if column in cols:
        return 

    conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")



def _data_home() -> str:
    return os.environ.get("ORQA_HOME") or str(Path.home() / ".orqa")


def backup_database(db_path: Path) -> Path | None:
    if not db_path.exists():
        return None
    backup = Path(str(db_path) + ".bak")
    shutil.copy2(db_path, backup)
    return backup


def _needs_legacy_migration(conn: sqlite3.Connection) -> bool:
    cols = [row[1] for row in conn.execute("PRAGMA table_info(projects)")]
    return "absolutePath" in cols and "repoPath" not in cols


def _drop_sort_order_column(conn: sqlite3.Connection) -> None:
    # Old (pre-V1) worktrees table had a NOT NULL `sortOrder` column that the
    # V1 store no longer writes. Drop it so inserts against migrated DBs work.
    cols = [row[1] for row in conn.execute("PRAGMA table_info(worktrees)")]
    if "sortOrder" not in cols:
        return
    try:
        conn.execute("ALTER TABLE worktrees DROP COLUMN sortOrder")
    except sqlite3.OperationalError:
        # SQLite < 3.35: fall back to rebuilding the table.
        conn.executescript(
            """
            CREATE TABLE worktrees_new (
                id TEXT PRIMARY KEY,
                projectId TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                name TEXT,
                branch TEXT NOT NULL,
                baseBranch TEXT,
                path TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active',
                createdAt TEXT NOT NULL
            );
            INSERT INTO worktrees_new (id, projectId, name, branch, baseBranch, path, status, createdAt)
            SELECT id, projectId, name, branch, baseBranch, path, status, createdAt FROM worktrees;
            DROP TABLE worktrees;
            ALTER TABLE worktrees_new RENAME TO worktrees;
            """
        )


def _migrate_legacy(conn: sqlite3.Connection) -> None:
    conn.execute("ALTER TABLE projects RENAME COLUMN absolutePath TO repoPath")
    add_column_if_missing(conn, "projects", "name", "TEXT")
    conn.execute("UPDATE projects SET name = COALESCE(name, id)")

    add_column_if_missing(conn, "worktrees", "path", "TEXT")
    add_column_if_missing(conn, "worktrees", "status", "TEXT NOT NULL DEFAULT 'active'")
    home = _data_home()
    for row in conn.execute("SELECT id, projectId FROM worktrees"):
        conn.execute(
            "UPDATE worktrees SET path = ? WHERE id = ?",
            (f"{home}/projects/{row['projectId']}/worktrees/{row['id']}", row["id"]),
        )


def ensure_schema(conn: sqlite3.Connection, db_path: Path | None = None) -> None:
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS schema_version (
            version INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS projects (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            repoPath TEXT NOT NULL UNIQUE,
            prefix TEXT,
            defaultBranch TEXT,
            createdAt TEXT NOT NULL,
            hidden INTEGER NOT NULL DEFAULT 0,
            nextWorktreeNum INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS worktrees (
            id TEXT PRIMARY KEY,
            projectId TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
            name TEXT,
            branch TEXT NOT NULL,
            baseBranch TEXT,
            path TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            createdAt TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS agent_sessions (
            id TEXT PRIMARY KEY,
            worktreeId TEXT REFERENCES worktrees(id) ON DELETE CASCADE,
            projectId TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
            name TEXT,
            cli TEXT NOT NULL DEFAULT 'claude',
            status TEXT NOT NULL,
            acpSessionId TEXT,
            pid INTEGER,
            rulesSource TEXT,
            exitReason TEXT,
            createdAt TEXT NOT NULL,
            updatedAt TEXT NOT NULL,
            lastActivityAt TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_worktrees_projectId ON worktrees(projectId);
        CREATE INDEX IF NOT EXISTS idx_sessions_worktreeId ON agent_sessions(worktreeId);
        CREATE INDEX IF NOT EXISTS idx_sessions_projectId ON agent_sessions(projectId);

        CREATE TABLE IF NOT EXISTS chat_events (
            id TEXT PRIMARY KEY,
            sessionId TEXT NOT NULL REFERENCES agent_sessions(id) ON DELETE CASCADE,
            seq INTEGER NOT NULL,
            rev INTEGER NOT NULL DEFAULT 1,
            type TEXT NOT NULL,
            content TEXT NOT NULL,
            deliveryState TEXT,
            createdAt TEXT NOT NULL,
            UNIQUE(sessionId, seq)
        );

        CREATE TABLE IF NOT EXISTS permission_requests (
            id TEXT PRIMARY KEY,
            sessionId TEXT NOT NULL REFERENCES agent_sessions(id) ON DELETE CASCADE,
            request TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            createdAt TEXT NOT NULL,
            resolvedAt TEXT
        );

        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        """
    )

    if _needs_legacy_migration(conn):
        if db_path is not None:
            backup_database(db_path)
        _migrate_legacy(conn)

    # Drop the legacy NOT NULL `sortOrder` column if present (idempotent).
    _drop_sort_order_column(conn)

    conn.execute("DELETE FROM schema_version")
    conn.execute("INSERT INTO schema_version (version) VALUES (?)", (SCHEMA_VERSION,))
    conn.commit()