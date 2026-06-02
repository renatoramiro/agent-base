"""Registro e auto-descoberta de skills."""

import importlib.util
import os
from pathlib import Path
from typing import Any

from .base import Skill


class SkillRegistry:
    """Registro de skills com auto-descoberta."""

    def __init__(self):
        self._skills: dict[str, Skill] = {}

    def register(self, skill: Skill) -> None:
        """Registra uma skill."""
        self._skills[skill.name] = skill

    def unregister(self, name: str) -> bool:
        """Remove uma skill. Retorna True se existia."""
        existed = name in self._skills
        self._skills.pop(name, None)
        return existed

    def get(self, name: str) -> Skill | None:
        """Obtém skill por nome."""
        return self._skills.get(name)

    def list_skills(self) -> list[str]:
        """Lista nomes de todas as skills registradas."""
        return list(self._skills.keys())

    def get_all(self) -> list[Skill]:
        """Retorna todas as skills registradas."""
        return list(self._skills.values())

    def execute(self, name: str, **kwargs: Any) -> Any:
        """Executa uma skill por nome."""
        skill = self.get(name)
        if not skill:
            raise ValueError(f"Skill não encontrada: {name}")
        return skill.execute(**kwargs)

    def discover_from_module(self, module_path: str | Path) -> int:
        """Descobre skills de um arquivo Python.

        Retorna número de skills encontradas.
        """
        module_path = Path(module_path)
        if not module_path.exists() or not module_path.suffix == ".py":
            return 0

        # Carrega módulo dinamicamente
        spec = importlib.util.spec_from_file_location(
            module_path.stem, str(module_path)
        )
        if not spec or not spec.loader:
            return 0

        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        # Procura por objetos Skill (o decorator @skill retorna Skill diretamente)
        count = 0
        for attr_name in dir(module):
            obj = getattr(module, attr_name)

            # O decorator @skill retorna um objeto Skill
            if isinstance(obj, Skill):
                self.register(obj)
                count += 1

        return count

    def discover_from_directory(self, directory: str | Path, recursive: bool = True) -> int:
        """Descobre skills de todos os arquivos em um diretório.

        Suporta .py (Python skills) e .md (Markdown skills).
        Retorna número total de skills encontradas.
        """
        directory = Path(directory)
        if not directory.exists():
            return 0

        count = 0

        # Descobre Python skills
        py_pattern = "**/*.py" if recursive else "*.py"
        for py_file in directory.glob(py_pattern):
            if py_file.name.startswith("_"):
                continue
            count += self.discover_from_module(py_file)

        # Descobre Markdown skills (SKILL.md ou *.skill.md)
        md_patterns = ["**/SKILL.md", "**/*.skill.md"] if recursive else ["SKILL.md", "*.skill.md"]
        for pattern in md_patterns:
            for md_file in directory.glob(pattern):
                if md_file.name.startswith("_"):
                    continue
                count += self._load_markdown_skill(md_file)

        return count

    def _load_markdown_skill(self, md_path: Path) -> int:
        """Carrega uma skill de arquivo Markdown.
        
        Retorna 1 se carregou com sucesso, 0 caso contrário.
        """
        try:
            from .markdown import MarkdownSkill
            
            skill = MarkdownSkill(
                name="",  # Será carregado do frontmatter
                description="",
                func=lambda **kwargs: "",
                md_path=md_path,
            )
            
            # Só registra se conseguiu carregar nome válido
            if skill.name:
                self.register(skill)
                return 1
            return 0
        except Exception:
            return 0

    def load_builtin(self) -> int:
        """Carrega skills embutidas do pacote.

        Retorna número de skills carregadas.
        """
        import importlib

        count = 0
        # Importa módulo echo e extrai skills
        try:
            echo_module = importlib.import_module(".builtin.echo", package="agent_base.skills")
            for attr_name in dir(echo_module):
                obj = getattr(echo_module, attr_name)
                # O decorator @skill retorna um objeto Skill diretamente
                if isinstance(obj, Skill):
                    self.register(obj)
                    count += 1
        except ImportError:
            pass

        return count

    def clear(self) -> None:
        """Limpa todas as skills registradas."""
        self._skills.clear()


# Registro global singleton
GLOBAL_REGISTRY = SkillRegistry()
