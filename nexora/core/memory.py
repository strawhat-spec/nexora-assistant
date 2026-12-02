import sqlite3
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[2]
APP_DIR = PROJECT_DIR / "data"
DB_PATH = APP_DIR / "nexora.db"


class ConversationMemory:
    def __init__(self, enabled: bool = True):
        self.enabled = enabled
        if self.enabled:
            APP_DIR.mkdir(parents=True, exist_ok=True)
            with sqlite3.connect(DB_PATH) as conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS messages (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        role TEXT NOT NULL,
                        content TEXT NOT NULL,
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
                conn.commit()

    def add(self, role: str, content: str) -> None:
        if not self.enabled:
            return
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "INSERT INTO messages(role, content) VALUES(?, ?)",
                (role, content),
            )
            conn.commit()

    def recent(self, limit: int = 16) -> list[dict[str, str]]:
        if not self.enabled:
            return []
        with sqlite3.connect(DB_PATH) as conn:
            rows = conn.execute(
                "SELECT role, content FROM messages ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        rows.reverse()
        return [{"role": role, "content": content} for role, content in rows]

    def clear(self) -> None:
        if not self.enabled:
            return
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("DELETE FROM messages")
            conn.commit()
