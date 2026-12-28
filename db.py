import sqlite3
from datetime import datetime, timezone

def init_db(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS consents (
            chat_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            allowed INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (chat_id, user_id)
        );

        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER NOT NULL,
            message_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            author TEXT NOT NULL,
            text TEXT NOT NULL,
            created_at INTEGER NOT NULL,
            UNIQUE(chat_id, message_id)
        );

        CREATE VIRTUAL TABLE IF NOT EXISTS messages_fts USING fts5(
            text,
            content='messages',
            content_rowid='id',
            tokenize='unicode61'
        );

        CREATE TRIGGER IF NOT EXISTS messages_ai AFTER INSERT ON messages BEGIN
            INSERT INTO messages_fts(rowid, text) VALUES (new.id, new.text);
        END;

        CREATE INDEX IF NOT EXISTS idx_messages_chat_time
        ON messages (chat_id, created_at);
    """)
    conn.commit()
    return conn

def set_consent(conn: sqlite3.Connection, chat_id: int, user_id: int, allowed: bool) -> None:
    conn.execute(
        """
        INSERT INTO consents (chat_id, user_id, allowed)
        VALUES (?, ?, ?)
        ON CONFLICT(chat_id, user_id) DO UPDATE SET allowed = excluded.allowed
        """,
        (chat_id, user_id, 1 if allowed else 0),
    )
    conn.commit()

def has_consent(conn: sqlite3.Connection, chat_id: int, user_id: int) -> bool:
    cur = conn.execute(
        "SELECT allowed FROM consents WHERE chat_id = ? AND user_id = ?",
        (chat_id, user_id),
    )
    row = cur.fetchone()
    return bool(row and row["allowed"] == 1)

def save_message(
    conn: sqlite3.Connection,
    chat_id: int,
    message_id: int,
    user_id: int,
    author: str,
    text: str,
    created_at: int,
) -> None:
    conn.execute(
        """
        INSERT OR IGNORE INTO messages (chat_id, message_id, user_id, author, text, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (chat_id, message_id, user_id, author, text, created_at),
    )
    conn.commit()

def search_messages(conn: sqlite3.Connection, chat_id: int, query: str, limit: int = 20) -> list[dict]:
    tokens = [t.strip(".,!?;:()[]\"'«»") for t in query.split() if len(t) > 2]
    if tokens:
        fts_query = " OR ".join(tokens)
        cur = conn.execute(
            """
            SELECT m.chat_id, m.message_id, m.author, m.text, m.created_at
            FROM messages_fts f
            JOIN messages m ON m.id = f.rowid
            WHERE m.chat_id = ? AND messages_fts MATCH ?
            ORDER BY m.created_at ASC
            LIMIT ?
            """,
            (chat_id, fts_query, limit),
        )
        rows = [dict(r) for r in cur.fetchall()]
        if rows:
            return rows

    cur = conn.execute(
        """
        SELECT chat_id, message_id, author, text, created_at
        FROM messages
        WHERE chat_id = ?
        ORDER BY created_at DESC
        LIMIT ?
        """,
        (chat_id, limit),
    )
    rows = [dict(r) for r in cur.fetchall()]
    rows.reverse()
    return rows

def get_recent_messages(conn: sqlite3.Connection, chat_id: int, since_ts: int, limit: int = 50) -> list[dict]:
    cur = conn.execute(
        """
        SELECT chat_id, message_id, author, text, created_at
        FROM messages
        WHERE chat_id = ? AND created_at >= ?
        ORDER BY created_at ASC
        LIMIT ?
        """,
        (chat_id, since_ts, limit),
    )
    return [dict(r) for r in cur.fetchall()]

def format_ts(ts: int) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")