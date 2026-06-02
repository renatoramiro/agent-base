"""Base abstrata para providers de memória."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass
class MemoryEntry:
    """Entrada de memória."""

    key: str
    value: Any
    timestamp: datetime
    metadata: dict[str, Any] | None = None


class MemoryProvider(ABC):
    """Provider de memória abstrato."""

    @abstractmethod
    def store(self, key: str, value: Any, metadata: dict[str, Any] | None = None) -> None:
        """Armazena valor associado a uma chave."""
        ...

    @abstractmethod
    def retrieve(self, key: str) -> MemoryEntry | None:
        """Recupera entrada por chave."""
        ...

    @abstractmethod
    def search(self, query: str, limit: int = 10) -> list[MemoryEntry]:
        """Busca entradas por query (se suportado)."""
        ...

    @abstractmethod
    def delete(self, key: str) -> bool:
        """Remove entrada. Retorna True se existia."""
        ...

    @abstractmethod
    def clear(self) -> None:
        """Limpa todas as entradas."""
        ...
