"""Gerenciamento de sessão de conversa."""

from collections import deque
from dataclasses import dataclass, field
from uuid import uuid4

from ..memory.short_term import ShortTermMemory
from ..providers.base import Message


@dataclass
class Session:
    """Estado de uma sessão de conversa."""

    session_id: str = field(default_factory=lambda: str(uuid4()))
    messages: deque[Message] = field(default_factory=lambda: deque(maxlen=20))
    metadata: dict = field(default_factory=dict)
    memory: ShortTermMemory = field(default_factory=ShortTermMemory)

    def add_message(
        self,
        role: str,
        content: str,
        tool_calls: list[dict] | None = None,
        tool_call_id: str | None = None,
    ) -> None:
        """Adiciona mensagem ao histórico."""
        self.messages.append(
            Message(
                role=role,
                content=content,
                tool_calls=tool_calls,
                tool_call_id=tool_call_id,
            )
        )

    def get_history(self) -> list[Message]:
        """Retorna histórico como lista."""
        return list(self.messages)

    def clear(self) -> None:
        """Limpa histórico."""
        self.messages.clear()


class SessionManager:
    """Gerencia múltiplas sessões em memória."""

    def __init__(self, max_history: int = 20):
        self.max_history = max_history
        self._sessions: dict[str, Session] = {}

    def get_or_create(self, session_id: str | None = None) -> Session:
        """Obtém sessão existente ou cria nova."""
        if session_id and session_id in self._sessions:
            return self._sessions[session_id]

        session = Session()
        if self.max_history:
            session.messages = deque(maxlen=self.max_history)
        self._sessions[session.session_id] = session
        return session

    def get(self, session_id: str) -> Session | None:
        """Obtém sessão por ID."""
        return self._sessions.get(session_id)

    def remove(self, session_id: str) -> bool:
        """Remove sessão. Retorna True se existia."""
        existed = session_id in self._sessions
        self._sessions.pop(session_id, None)
        return existed
