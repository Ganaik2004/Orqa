import sqlite3


def add_column_if_missing(conn: sqlite3.Connection , table : str , column: str , ddl : str) -> None:
    cols = [row[1] for row in conn.execute(f"PRAGMA table_info({table})")]

    if column in cols:
        return 

    conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")




def ensure_schema(conn: sqlite3.Connection) -> None:
    """Create the projects table if absent and apply required pragmas."""
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(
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

        CREATE TABLE IF NOT EXISTS worktrees (
            id TEXT PRIMARY KEY,
            projectId TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
            name TEXT,
            branch TEXT NOT NULL,
            baseBranch TEXT,
            baseSha TEXT,
            createdAt TEXT NOT NULL,
            pinnedAt TEXT,
            hiddenAt TEXT,
            sortOrder REAL NOT NULL,
            terminalSeq INTEGER NOT NULL DEFAULT 0,
            agentSeq INTEGER NOT NULL DEFAULT 0,
            branchIsPlaceholder INTEGER NOT NULL DEFAULT 0
        );

        CREATE INDEX IF NOT EXISTS idx_worktrees_projectId ON worktrees(projectId);

        CREATE TABLE IF NOT EXISTS user_ordered_lists (
            userId TEXT NOT NULL,
            scopeKey TEXT NOT NULL,
            itemIds TEXT NOT NULL,
            updatedAt TEXT NOT NULL,
            PRIMARY KEY (userId, scopeKey)
        );

        CREATE TABLE IF NOT EXISTS sessions (
        id TEXT PRIMARY KEY,
        worktreeId TEXT REFERENCES worktrees(id) ON DELETE CASCADE,
        projectId TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
        isMain INTEGER NOT NULL DEFAULT 0 CHECK (isMain = 0 OR worktreeId IS NOT NULL),
        sortOrder REAL NOT NULL,
        type TEXT NOT NULL CHECK (type IN ('agent','terminal')),
        modeId TEXT,
        name TEXT,
        nameSource TEXT CHECK (nameSource IN ('auto','user') OR nameSource IS NULL),
        tmuxName TEXT NOT NULL,
        useTmux INTEGER NOT NULL,
        channel TEXT,
        state TEXT NOT NULL,
        reason TEXT,
        lastTransitionAt TEXT NOT NULL,
        transcriptKind TEXT,
        transcriptPath TEXT,
        agentChatId TEXT,
        modelOverride TEXT,
        pinnedAt TEXT,
        initialPrompt TEXT,
        archivedAt TEXT,
        handoffSummary TEXT
        );

        CREATE INDEX IF NOT EXISTS idx_sessions_worktreeId ON sessions(worktreeId);
        CREATE INDEX IF NOT EXISTS idx_sessions_projectId ON sessions(projectId);
        """
    )
    conn.commit()
