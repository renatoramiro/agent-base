"""Memória de curto prazo - session-scoped, in-memory."""

from datetime import datetime
from typing import Any

from .base import MemoryEntry, MemoryProvider


class ShortTermMemory(MemoryProvider):
    """Memória volátil por sessão (em memória)."""

    def __init__(self):
        self._data: dict[str, MemoryEntry] = {}

    def store(self, key: str, value: Any, metadata: dict[str, Any] | None = None) -> None:
        """Armazena valor na memória de sessão."""
        self._data[key] = MemoryEntry(
            key=key,
            value=value,
            timestamp=datetime.utcnow(),
            metadata=metadata or {},
        )

    def retrieve(self, key: str) -> MemoryEntry | None:
        """Recupera entrada da memória de sessão."""
        return self._data.get(key)

    def search(self, query: str, limit: int = 10) -> list[MemoryEntry]:
        """Busca simples (substring match) na memória de sessão."""
        query_lower = query.lower()
        results = [
            entry
            for entry in self._data.values()
            if query_lower in str(entry.value).lower()
        ]
        return results[:limit]

    def delete(self, key: str) -> bool:
        """Remove entrada da memória de sessão."""
        existed = key in self._data
        self._data.pop(key, None)
        return existed

    def clear(self) -> None:
        """Limpa toda a memória de sessão."""
        self._data.clear()

    def get_all(self) -> dict[str, MemoryEntry]:
        """Retorna todas as entradas (debug/introspecção)."""
        return dict(self._data)
