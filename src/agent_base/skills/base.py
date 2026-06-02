"""Base abstrata e decorators para skills."""

import inspect
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class Skill:
    """Definição de uma skill."""

    name: str
    description: str
    func: Callable[..., Any]
    parameters: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)

    def execute(self, **kwargs: Any) -> Any:
        """Executa a skill com os parâmetros fornecidos."""
        # Filtra valores None para garantir que não passem argumentos inválidos
        filtered_kwargs = {k: v for k, v in kwargs.items() if v is not None}
        return self.func(**filtered_kwargs)

    def get_schema(self) -> dict[str, Any]:
        """Retorna schema JSON da skill para function calling."""
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.parameters,
        }


def _get_type_schema(annotation: Any) -> dict[str, Any]:
    """Converte anotação de tipo para schema JSON."""
    if annotation is str:
        return {"type": "string"}
    elif annotation is int:
        return {"type": "integer"}
    elif annotation is float:
        return {"type": "number"}
    elif annotation is bool:
        return {"type": "boolean"}
    elif annotation is list or getattr(annotation, "__origin__", None) is list:
        return {"type": "array"}
    elif annotation is dict or getattr(annotation, "__origin__", None) is dict:
        return {"type": "object"}
    else:
        return {"type": "string"}


def _build_parameters(func: Callable) -> dict[str, Any]:
    """Constrói schema de parâmetros a partir da assinatura da função."""
    sig = inspect.signature(func)
    properties: dict[str, Any] = {}
    required: list[str] = []

    for name, param in sig.parameters.items():
        if param.default is inspect.Parameter.empty:
            required.append(name)

        annotation = param.annotation if param.annotation is not inspect.Parameter.empty else str
        properties[name] = _get_type_schema(annotation)

    schema: dict[str, Any] = {
        "type": "object",
        "properties": properties,
    }
    if required:
        schema["required"] = required

    return schema


def skill(name: str | None = None, description: str | None = None) -> Callable:
    """Decorator para registrar uma função como skill.

    Uso:
        @skill(name="echo", description="Repete o texto")
        def echo_skill(text: str) -> str:
            return text
    """

    def decorator(func: Callable) -> Skill:
        skill_name = name or func.__name__
        skill_description = description or func.__doc__ or f"Skill: {skill_name}"
        parameters = _build_parameters(func)

        skill_instance = Skill(
            name=skill_name,
            description=skill_description,
            func=func,
            parameters=parameters,
            metadata={"source_function": func.__name__, "module": func.__module__},
        )

        # Marca a função para auto-descoberta
        func._skill = skill_instance  # type: ignore
        return skill_instance

    return decorator


class SkillProvider(ABC):
    """Provider abstrato de skills (para skills complexas com estado)."""

    @abstractmethod
    def get_skills(self) -> list[Skill]:
        """Retorna lista de skills disponíveis."""
        ...
