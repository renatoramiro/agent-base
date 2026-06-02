"""Skill echo - repete o input (para testes)."""

from ..base import skill


@skill(name="echo", description="Repete o texto fornecido. Útil para testes.")
def echo_skill(text: str) -> str:
    """Retorna o mesmo texto recebido."""
    return f"Echo: {text}"


@skill(name="reverse", description="Inverte o texto fornecido.")
def reverse_skill(text: str) -> str:
    """Retorna o texto invertido."""
    return text[::-1]


@skill(name="uppercase", description="Converte texto para maiúsculas.")
def uppercase_skill(text: str) -> str:
    """Retorna o texto em maiúsculas."""
    return text.upper()
