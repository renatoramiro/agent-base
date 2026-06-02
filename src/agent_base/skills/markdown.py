"""Suporte a skills em formato Markdown (SKILL.md)."""

import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import yaml

from .base import Skill


@dataclass
class MarkdownSkillResources:
    """Recursos associados a uma skill Markdown."""

    scripts: dict[str, Path] = field(default_factory=dict)
    references: dict[str, Path] = field(default_factory=dict)
    assets: dict[str, Path] = field(default_factory=dict)


@dataclass
class MarkdownSkill(Skill):
    """Skill baseada em arquivo Markdown com YAML frontmatter.
    
    Diferente de skills Python regulares, esta skill:
    - Carrega instruções em markdown para o LLM
    - Pode executar scripts auxiliares em scripts/
    - Carrega referências dinamicamente
    """

    md_path: Path = field(default_factory=lambda: Path("SKILL.md"))
    resources: MarkdownSkillResources = field(default_factory=MarkdownSkillResources)
    instructions: str = ""
    
    def __post_init__(self):
        """Carrega conteúdo do markdown após inicialização."""
        if self.md_path.exists():
            self._load_markdown()
    
    def _load_markdown(self) -> None:
        """Carrega e parseia o arquivo SKILL.md."""
        content = self.md_path.read_text(encoding="utf-8")
        
        # Extrai frontmatter YAML
        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 3:
                frontmatter = yaml.safe_load(parts[1])
                self.instructions = parts[2].strip()
                
                # Atualiza metadata do frontmatter
                if frontmatter:
                    if "name" in frontmatter and not self.name:
                        self.name = frontmatter["name"]
                    if "description" in frontmatter:
                        self.description = frontmatter["description"]
        else:
            self.instructions = content
        
        # Descobre recursos
        self._discover_resources()
    
    def _discover_resources(self) -> None:
        """Descobre scripts, references e assets."""
        skill_dir = self.md_path.parent
        
        # Scripts executáveis
        scripts_dir = skill_dir / "scripts"
        if scripts_dir.exists():
            for script in scripts_dir.glob("*"):
                if script.is_file() and not script.name.startswith("."):
                    self.resources.scripts[script.stem] = script
        
        # References (documentação)
        refs_dir = skill_dir / "references"
        if refs_dir.exists():
            for ref in refs_dir.glob("*.md"):
                self.resources.references[ref.stem] = ref
        
        # Assets
        assets_dir = skill_dir / "assets"
        if assets_dir.exists():
            for asset in assets_dir.glob("*"):
                if asset.is_file():
                    self.resources.assets[asset.name] = asset
    
    def get_system_prompt_addition(self) -> str:
        """Retorna texto para adicionar ao system prompt do LLM.
        
        Isso instrui o LLM sobre como usar esta skill.
        """
        prompt_parts = [
            f"\n## Skill: {self.name}",
            f"\n{self.description}",
            f"\n{self.instructions[:2000]}..." if len(self.instructions) > 2000 else f"\n{self.instructions}",
        ]
        
        # Adiciona info sobre recursos disponíveis
        if self.resources.scripts:
            prompt_parts.append("\n### Scripts disponíveis:")
            for name, path in self.resources.scripts.items():
                prompt_parts.append(f"- `{name}`: execute via skill call")
        
        if self.resources.references:
            prompt_parts.append("\n### Referências:")
            for name in self.resources.references.keys():
                prompt_parts.append(f"- `{name}.md`")
        
        return "\n".join(prompt_parts)
    
    def execute(self, **kwargs: Any) -> str:
        """Executa a skill.
        
        Para skills markdown, a execução pode:
        1. Chamar um script auxiliar
        2. Retornar instruções para o LLM processar
        """
        # Se há um script com o mesmo nome da skill, executa ele
        if self.name in self.resources.scripts:
            return self._execute_script(self.name, **kwargs)
        
        # Se há parâmetro 'script' nos kwargs, executa esse script
        if "script" in kwargs and kwargs["script"] in self.resources.scripts:
            script_name = kwargs.pop("script")
            return self._execute_script(script_name, **kwargs)
        
        # Retorna instruções para o LLM (comportamento padrão)
        return f"Instruções da skill '{self.name}':\n{self.instructions[:1000]}"
    
    def _execute_script(self, script_name: str, **kwargs: Any) -> str:
        """Executa um script auxiliar."""
        script_path = self.resources.scripts.get(script_name)
        if not script_path:
            return f"Script '{script_name}' não encontrado"
        
        try:
            # Converte kwargs para argumentos de linha de comando
            args = []
            for key, value in kwargs.items():
                args.extend([f"--{key}", str(value)])
            
            result = subprocess.run(
                [str(script_path)] + args,
                capture_output=True,
                text=True,
                timeout=30,
            )
            
            if result.returncode == 0:
                return result.stdout.strip()
            else:
                return f"Erro no script: {result.stderr.strip()}"
        
        except subprocess.TimeoutExpired:
            return "Timeout executando script"
        except Exception as e:
            return f"Erro executando script: {e}"
    
    def get_schema(self) -> dict[str, Any]:
        """Schema para function calling."""
        schema = {
            "name": self.name,
            "description": self.description,
            "parameters": {
                "type": "object",
                "properties": {
                    "script": {
                        "type": "string",
                        "description": f"Nome do script a executar. Disponíveis: {list(self.resources.scripts.keys())}",
                        "enum": list(self.resources.scripts.keys()) if self.resources.scripts else None,
                    },
                    "query": {
                        "type": "string",
                        "description": "Query ou instrução para a skill",
                    },
                },
            },
        }
        return schema


def markdown_skill(md_path: str | Path) -> Callable[[Callable], MarkdownSkill]:
    """Decorator para criar uma skill a partir de um arquivo Markdown.
    
    Uso:
        @markdown_skill("skills/buscar_cnpj/SKILL.md")
        def buscar_cnpj():
            pass  # A função é ignorada, a skill vem do markdown
    """
    def decorator(func: Callable) -> MarkdownSkill:
        return MarkdownSkill(
            name="",  # Será carregado do frontmatter
            description="",  # Será carregado do frontmatter
            func=lambda **kwargs: "",  # Placeholder
            md_path=Path(md_path),
        )
    return decorator
