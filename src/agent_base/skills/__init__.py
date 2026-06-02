"""Sistema de skills."""

from .base import Skill, SkillProvider, skill
from .markdown import MarkdownSkill, markdown_skill
from .registry import GLOBAL_REGISTRY, SkillRegistry

__all__ = [
    "Skill",
    "SkillProvider",
    "skill",
    "MarkdownSkill",
    "markdown_skill",
    "SkillRegistry",
    "GLOBAL_REGISTRY",
]
