"""Memória de longo prazo - SQLite persistence."""

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from .base import MemoryEntry, MemoryProvider


class LongTermMemory(MemoryProvider):
    """Memória persistente via SQLite."""

    def __init__(self, db_path: str = "./memory.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        """Inicializa schema do banco."""
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS facts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key TEXT NOT NULL,
                    value TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    metadata TEXT,
                    session_id TEXT,
                    UNIQUE(key, session_id)
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_facts_key ON facts(key)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_facts_session ON facts(session_id)
            """)
            conn.commit()

    def store(
        self,
        key: str,
        value: Any,
        metadata: dict[str, Any] | None = None,
        session_id: str | None = None,
    ) -> None:
        """Armazena fato na memória persistente."""
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO facts (key, value, timestamp, metadata, session_id)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    key,
                    json.dumps(value, ensure_ascii=False),
                    datetime.utcnow().isoformat(),
                    json.dumps(metadata, ensure_ascii=False) if metadata else None,
                    session_id,
                ),
            )
            conn.commit()

    def retrieve(self, key: str, session_id: str | None = None) -> MemoryEntry | None:
        """Recupera fato por chave."""
        with sqlite3.connect(str(self.db_path)) as conn:
            if session_id:
                row = conn.execute(
                    "SELECT key, value, timestamp, metadata FROM facts WHERE key = ? AND session_id = ?",
                    (key, session_id),
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT key, value, timestamp, metadata FROM facts WHERE key = ? AND session_id IS NULL",
                    (key,),
                ).fetchone()

            if not row:
                return None

            return MemoryEntry(
                key=row[0],
                value=json.loads(row[1]),
                timestamp=datetime.fromisoformat(row[2]),
                metadata=json.loads(row[3]) if row[3] else None,
            )

    def search(self, query: str, limit: int = 10, session_id: str | None = None) -> list[MemoryEntry]:
        """Busca fatos por substring na chave ou valor."""
        query_pattern = f"%{query}%"

        with sqlite3.connect(str(self.db_path)) as conn:
            if session_id:
                rows = conn.execute(
                    """
                    SELECT key, value, timestamp, metadata FROM facts
                    WHERE (key LIKE ? OR value LIKE ?) AND session_id = ?
                    ORDER BY timestamp DESC
                    LIMIT ?
                    """,
                    (query_pattern, query_pattern, session_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT key, value, timestamp, metadata FROM facts
                    WHERE (key LIKE ? OR value LIKE ?) AND session_id IS NULL
                    ORDER BY timestamp DESC
                    LIMIT ?
                    """,
                    (query_pattern, query_pattern, limit),
                ).fetchall()

            return [
                MemoryEntry(
                    key=row[0],
                    value=json.loads(row[1]),
                    timestamp=datetime.fromisoformat(row[2]),
                    metadata=json.loads(row[3]) if row[3] else None,
                )
                for row in rows
            ]

    def delete(self, key: str, session_id: str | None = None) -> bool:
        """Remove fato. Retorna True se existia."""
        with sqlite3.connect(str(self.db_path)) as conn:
            if session_id:
                cursor = conn.execute(
                    "DELETE FROM facts WHERE key = ? AND session_id = ?",
                    (key, session_id),
                )
            else:
                cursor = conn.execute(
                    "DELETE FROM facts WHERE key = ? AND session_id IS NULL",
                    (key,),
                )
            conn.commit()
            return cursor.rowcount > 0

    def clear(self, session_id: str | None = None) -> None:
        """Limpa fatos. Se session_id fornecido, limpa só daquela sessão."""
        with sqlite3.connect(str(self.db_path)) as conn:
            if session_id:
                conn.execute("DELETE FROM facts WHERE session_id = ?", (session_id,))
            else:
                conn.execute("DELETE FROM facts WHERE session_id IS NULL")
            conn.commit()

    def get_all(self, session_id: str | None = None, limit: int = 100) -> list[MemoryEntry]:
        """Retorna todos os fatos (útil para debug/introspecção)."""
        with sqlite3.connect(str(self.db_path)) as conn:
            if session_id:
                rows = conn.execute(
                    """
                    SELECT key, value, timestamp, metadata FROM facts
                    WHERE session_id = ?
                    ORDER BY timestamp DESC
                    LIMIT ?
                    """,
                    (session_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT key, value, timestamp, metadata FROM facts
                    WHERE session_id IS NULL
                    ORDER BY timestamp DESC
                    LIMIT ?
                    """,
                    (limit,),
                ).fetchall()

            return [
                MemoryEntry(
                    key=row[0],
                    value=json.loads(row[1]),
                    timestamp=datetime.fromisoformat(row[2]),
                    metadata=json.loads(row[3]) if row[3] else None,
                )
                for row in rows
            ]
