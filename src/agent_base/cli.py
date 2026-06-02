"""CLI entry point."""

import logging
import sys
from pathlib import Path

import click

from .config import load_agent_config
from .core.agent import BaseAgent


def setup_logging(verbose: bool = False):
    """Configura logging para o CLI."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%H:%M:%S",
    )


@click.group()
def cli():
    """Agent Base - Harness para agentes LLM."""
    pass


@cli.command()
@click.argument("path", type=click.Path(exists=True))
@click.option("--verbose", "-v", is_flag=True, help="Ativa logs detalhados")
def run(path: str, verbose: bool):
    """Executa um agente a partir de diretório ou arquivo de configuração."""
    setup_logging(verbose)
    config_path = Path(path)

    if not config_path.exists():
        click.echo(f"Erro: caminho não existe: {path}", err=True)
        sys.exit(1)

    try:
        agent = BaseAgent(config_path=str(config_path))
        click.echo(f"🤖 Agente: {agent.config.name}")
        click.echo(f"🧠 Provider: {agent.config.provider.type} ({agent.config.provider.model})")
        click.echo(f"💾 Skills: {', '.join(agent.skills.list_skills()) or 'nenhuma'}")
        click.echo("─" * 50)
        agent.run_interactive()
    except Exception as e:
        click.echo(f"Erro ao executar agente: {e}", err=True)
        sys.exit(1)


@cli.command()
def skills():
    """Lista skills embutidas disponíveis."""
    from .skills.registry import SkillRegistry

    registry = SkillRegistry()
    registry.load_builtin()

    click.echo("🔧 Skills embutidas disponíveis:")
    click.echo()
    for skill in registry.get_all():
        click.echo(f"  📌 {skill.name}")
        click.echo(f"     {skill.description}")
        click.echo()


@cli.command()
def init():
    """Cria estrutura base de exemplo no diretório atual."""
    example_dir = Path("example_agent")
    example_dir.mkdir(exist_ok=True)

    # Cria agent.yaml
    yaml_content = '''name: "meu-agente"
version: "1.0.0"
description: "Meu primeiro agente"

provider:
  type: "groq"
  model: "llama-3.1-8b-instant"
  temperature: 0.7

system_prompt: |
  Você é um assistente útil e direto.

memory:
  short_term:
    max_messages: 20
  long_term:
    enabled: false

skills:
  auto_discover: true
  paths: ["./skills"]
  enabled: []
'''
    (example_dir / "agent.yaml").write_text(yaml_content)

    # Cria pasta de skills
    skills_dir = example_dir / "skills"
    skills_dir.mkdir(exist_ok=True)

    # Cria exemplo de skill
    skill_example = '''"""Minhas skills customizadas."""

from agent_base.skills import skill


@skill(
    name="hello",
    description="Saudação personalizada. Parâmetro: name (str)"
)
def hello(name: str) -> str:
    """Retorna saudação."""
    return f"Olá, {name}! 👋"
'''
    (skills_dir / "my_skills.py").write_text(skill_example)

    click.echo(f"✅ Agente criado em: {example_dir}/")
    click.echo(f"   📄 agent.yaml - configuração")
    click.echo(f"   📁 skills/ - pasta de skills")
    click.echo(f"\n🚀 Execute com: agent-base run {example_dir}")


@cli.command()
def version():
    """Mostra versão do agent-base."""
    import importlib.metadata

    try:
        v = importlib.metadata.version("agent-base")
    except importlib.metadata.PackageNotFoundError:
        v = "dev"
    click.echo(f"agent-base version {v}")


def main():
    """Entry point."""
    cli()


if __name__ == "__main__":
    main()
