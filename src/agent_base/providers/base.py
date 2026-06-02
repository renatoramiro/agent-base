"""Base abstrata para providers LLM."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class Message:
    """Mensagem no formato universal."""

    role: str  # "system", "user", "assistant", "tool"
    content: str
    tool_calls: list[dict[str, Any]] | None = None
    tool_call_id: str | None = None


@dataclass
class Tool:
    """Definição de tool/skill para LLM."""

    name: str
    description: str
    parameters: dict[str, Any]  # JSON Schema


@dataclass
class Response:
    """Resposta do LLM."""

    content: str | None
    tool_calls: list[dict[str, Any]] | None = None
    usage: dict[str, int] | None = None


class LLMProvider(ABC):
    """Provider LLM abstrato."""

    @abstractmethod
    def generate(
        self,
        messages: list[Message],
        tools: list[Tool] | None = None,
    ) -> Response:
        """Gera resposta dado histórico de mensagens e tools disponíveis."""
        ...

    @abstractmethod
    def supports_tools(self) -> bool:
        """Retorna se provider suporta function calling."""
        ...
