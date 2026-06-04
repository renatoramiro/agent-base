"""Agent Base - Harness para agentes LLM."""

from .adapters import WhatsAppAdapter
from .config import AgentConfig, Settings, load_agent_config
from .core.agent import BaseAgent
from .core.session import Session, SessionManager
from .memory.base import MemoryEntry, MemoryProvider
from .memory.long_term import LongTermMemory
from .memory.short_term import ShortTermMemory
from .providers.base import LLMProvider, Message, Response, Tool
from .skills.base import Skill, skill
from .skills.markdown import MarkdownSkill, markdown_skill
from .skills.registry import GLOBAL_REGISTRY, SkillRegistry

__all__ = [
    "AgentConfig",
    "BaseAgent",
    "WhatsAppAdapter",
    "Session",
    "SessionManager",
    "MemoryEntry",
    "MemoryProvider",
    "ShortTermMemory",
    "LongTermMemory",
    "LLMProvider",
    "Message",
    "Response",
    "Tool",
    "Skill",
    "MarkdownSkill",
    "SkillRegistry",
    "GLOBAL_REGISTRY",
    "skill",
    "markdown_skill",
    "Settings",
    "load_agent_config",
]
