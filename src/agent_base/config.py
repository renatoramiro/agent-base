"""Configuração do agent via Pydantic Settings + YAML."""

import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


# Carrega .env do diretório atual (projeto do agente) se existir
load_dotenv(Path.cwd() / ".env", override=False)


class LLMProviderConfig(BaseModel):
    """Configuração do provider LLM."""

    type: str = "groq"
    model: str = "llama-3.1-8b-instant"
    temperature: float = 0.7
    max_tokens: int = 1024


class ShortTermMemoryConfig(BaseModel):
    """Configuração de memória de curto prazo."""

    max_messages: int = 20


class LongTermMemoryConfig(BaseModel):
    """Configuração de memória de longo prazo."""

    enabled: bool = False
    db_path: str = "./memory.db"


class MemoryConfig(BaseModel):
    """Configuração completa de memória."""

    short_term: ShortTermMemoryConfig = Field(default_factory=ShortTermMemoryConfig)
    long_term: LongTermMemoryConfig = Field(default_factory=LongTermMemoryConfig)


class SkillsConfig(BaseModel):
    """Configuração do sistema de skills."""

    auto_discover: bool = True
    paths: list[str] = Field(default_factory=list)
    enabled: list[str] = Field(default_factory=list)


class AgentConfig(BaseModel):
    """Configuração completa de um agente (vinda do YAML)."""

    name: str = "unnamed-agent"
    version: str = "1.0.0"
    provider: LLMProviderConfig = Field(default_factory=LLMProviderConfig)
    system_prompt: str = "Você é um assistente útil."
    memory: MemoryConfig = Field(default_factory=MemoryConfig)
    skills: SkillsConfig = Field(default_factory=SkillsConfig)


class Settings(BaseSettings):
    """Configurações de ambiente (secrets, hosts)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    groq_api_key: str | None = None
    ollama_host: str = "http://localhost:11434"


def load_agent_config(path: str | Path) -> AgentConfig:
    """Carrega configuração de agente de um diretório ou arquivo YAML."""
    path = Path(path)

    if path.is_dir():
        yaml_path = path / "agent.yaml"
        if not yaml_path.exists():
            yaml_path = path / "agent.yml"
    else:
        yaml_path = path

    if not yaml_path.exists():
        return AgentConfig(name=path.stem if hasattr(path, "stem") else "unnamed")

    with open(yaml_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    return AgentConfig(**data)


# Singleton de settings
ENV = Settings()
