"""Skills de memória - remember/recall para long-term memory."""

from typing import TYPE_CHECKING

from ..base import skill

if TYPE_CHECKING:
    from ...memory.long_term import LongTermMemory


# Variável global para acesso à memória - será setada pelo agente
_memory: "LongTermMemory | None" = None


def configure_memory_skills(memory: "LongTermMemory | None") -> None:
    """Configura o acesso à memória para as skills."""
    global _memory
    _memory = memory


@skill(
    name="remember",
    description="Armazena um fato na memória permanente. Use para lembrar informações importantes.",
)
def remember(key: str, value: str) -> str:
    """Armazena fato na memória longa."""
    if _memory is None:
        return "Erro: memória longa não está habilitada"

    _memory.store(key, value)
    return f"Lembrado: '{key}' = '{value}'"


@skill(
    name="recall",
    description="Recupera um fato da memória permanente pela chave.",
)
def recall(key: str) -> str:
    """Recupera fato da memória longa."""
    if _memory is None:
        return "Erro: memória longa não está habilitada"

    entry = _memory.retrieve(key)
    if entry:
        return f"Lembrei: {entry.value}"
    return f"Não lembro de nada sobre '{key}'"


@skill(
    name="search_memory",
    description="Busca fatos na memória por palavra-chave.",
)
def search_memory(query: str) -> str:
    """Busca fatos na memória longa."""
    if _memory is None:
        return "Erro: memória longa não está habilitada"

    results = _memory.search(query, limit=5)
    if not results:
        return f"Não encontrei nada sobre '{query}'"

    lines = [f"Encontrei {len(results)} resultado(s):"]
    for entry in results:
        lines.append(f"  • {entry.key}: {entry.value}")
    return "\n".join(lines)
