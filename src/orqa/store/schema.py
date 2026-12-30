import sqlite3


def add_column_if_missing(conn: sqlite3.Connection , table : str , column: str , ddl : str) -> None:
    cols = [row[1] for row in conn.execute(f"PRAGMA table_info({table})")]

    if column in cols:
        return 

    conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")




import sqlite3


def ensure_schema(conn: sqlite3.Connection) -> None:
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
            createdAt TEXT NOT NULL,
            hidden INTEGER NOT NULL DEFAULT 0,
            nextWorktreeNum INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS worktrees (
            id TEXT PRIMARY KEY,
            projectId TEXT NOT NULL REFERENCES projects(id) ON
DELETE CASCADE,
            name TEXT,
            label TEXT NOT NULL,
            branch TEXT NOT NULL,
            baseBranch TEXT,
            path TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            createdAt TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS agent_sessions (
            id TEXT PRIMARY KEY,
            worktreeId TEXT REFERENCES worktrees(id) ON DELETE
CASCADE,
            projectId TEXT NOT NULL REFERENCES projects(id) ON
DELETE CASCADE,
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

        CREATE INDEX IF NOT EXISTS idx_worktrees_projectId ON
worktrees(projectId);
        CREATE INDEX IF NOT EXISTS idx_sessions_worktreeId ON
agent_sessions(worktreeId);
        CREATE INDEX IF NOT EXISTS idx_sessions_projectId ON
agent_sessions(projectId);

        CREATE TABLE IF NOT EXISTS chat_events (
            id TEXT PRIMARY KEY,
            sessionId TEXT NOT NULL REFERENCES
agent_sessions(id) ON DELETE CASCADE,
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
            sessionId TEXT NOT NULL REFERENCES
agent_sessions(id) ON DELETE CASCADE,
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
    conn.commit()