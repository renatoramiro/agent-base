"""BaseAgent - orquestração principal."""

import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..config import AgentConfig, load_agent_config

logger = logging.getLogger(__name__)
from ..memory.long_term import LongTermMemory
from ..providers.base import LLMProvider, Message, Response, Tool
from ..providers.groq import GroqProvider
from ..skills.registry import SkillRegistry
from .session import Session, SessionManager


@dataclass
class AgentContext:
    """Contexto de execução do agente."""

    config: AgentConfig
    session: Session
    llm: LLMProvider


class BaseAgent:
    """Agente base com ciclo de vida definido."""

    def __init__(self, config_path: str | None = None, config: AgentConfig | None = None):
        """Inicializa agente de arquivo ou configuração direta."""
        self._config_path: Path | None = None

        if config:
            self.config = config
        elif config_path:
            self._config_path = Path(config_path).resolve()
            self.config = load_agent_config(config_path)
        else:
            self.config = AgentConfig()

        self.session_manager = SessionManager(
            max_history=self.config.memory.short_term.max_messages
        )
        self._llm: LLMProvider | None = None
        logger.info(f"Agent '{self.config.name}' initialized with provider '{self.config.provider.type}'")
        self.skills = SkillRegistry()
        self._long_term_memory: LongTermMemory | None = None
        self._load_skills()

    def _init_llm(self) -> LLMProvider:
        """Factory de LLM provider baseado na config."""
        provider_config = self.config.provider

        if provider_config.type == "groq":
            return GroqProvider(model=provider_config.model)
        # elif provider_config.type == "ollama":
        #     return OllamaProvider(model=provider_config.model)

        raise ValueError(f"Provider não suportado: {provider_config.type}")

    @property
    def llm(self) -> LLMProvider:
        """Lazy initialization do LLM."""
        if self._llm is None:
            self._llm = self._init_llm()
        return self._llm

    def _init_long_term_memory(self) -> LongTermMemory | None:
        """Inicializa memória longa se habilitada."""
        if self.config.memory.long_term.enabled:
            return LongTermMemory(db_path=self.config.memory.long_term.db_path)
        return None

    @property
    def long_term_memory(self) -> LongTermMemory | None:
        """Lazy initialization da memória longa."""
        if self._long_term_memory is None and self.config.memory.long_term.enabled:
            self._long_term_memory = self._init_long_term_memory()
        return self._long_term_memory

    def _build_messages(self, session: Session, user_input: str) -> list[Message]:
        """Constrói lista de mensagens para o LLM."""
        messages: list[Message] = []

        # System prompt
        if self.config.system_prompt:
            messages.append(Message(role="system", content=self.config.system_prompt))

        # Histórico
        messages.extend(session.get_history())

        # Input atual (só adiciona se não vazio)
        if user_input:
            messages.append(Message(role="user", content=user_input))

        return messages

    def run_interactive(self) -> None:
        """Loop interativo via CLI."""
        session = self.session_manager.get_or_create()
        print("💡 Digite 'quit' ou 'exit' para sair\n")

        while True:
            try:
                user_input = input("\n👤 Você: ").strip()
                if user_input.lower() in ("quit", "exit", "q"):
                    print("\n👋 Até logo!")
                    break
                if not user_input:
                    continue

                logger.debug(f"Processing input: {user_input[:50]}...")
                response = self.process(user_input, session.session_id)
                print(f"\n🤖 {self.config.name}: {response}")

            except KeyboardInterrupt:
                print("\n\n👋 Até logo!")
                break
            except Exception as e:
                logger.exception("Error in interactive loop")
                print(f"\n❌ Erro: {e}")

    def get_session(self, session_id: str | None = None) -> Session:
        """Obtém sessão específica ou cria nova."""
        return self.session_manager.get_or_create(session_id)

    def get_memory(self, session_id: str | None = None):
        """Obtém acesso à memória de curto prazo da sessão."""
        session = self.get_session(session_id)
        return session.memory

    def get_long_term_memory(self) -> LongTermMemory | None:
        """Obtém acesso à memória de longo prazo."""
        return self.long_term_memory

    def _load_skills(self) -> None:
        """Carrega skills baseado na configuração."""
        skills_config = self.config.skills

        # Configura skills de memória se long_term habilitado
        if self.config.memory.long_term.enabled:
            from ..skills.builtin.memory import configure_memory_skills

            configure_memory_skills(self.long_term_memory)

        # Sempre carrega builtin
        self.skills.load_builtin()

        # Carrega skills de memória adicionais se habilitado
        if self.config.memory.long_term.enabled:
            import importlib

            try:
                mem_module = importlib.import_module(
                    ".builtin.memory", package="agent_base.skills"
                )
                for attr_name in dir(mem_module):
                    obj = getattr(mem_module, attr_name)
                    from ..skills.base import Skill

                    if isinstance(obj, Skill):
                        self.skills.register(obj)
            except ImportError:
                pass

        # Auto-descoberta se habilitado
        if skills_config.auto_discover:
            for path in skills_config.paths:
                # Resolve caminho relativo a partir do diretório do config
                if self._config_path and not Path(path).is_absolute():
                    base_dir = self._config_path.parent if self._config_path.is_file() else self._config_path
                    resolved_path = base_dir / path
                else:
                    resolved_path = Path(path)
                self.skills.discover_from_directory(resolved_path)

        # Registra skills habilitadas específicas
        for skill_name in skills_config.enabled:
            # Skills já devem estar carregadas, apenas verifica existência
            if not self.skills.get(skill_name):
                print(f"Aviso: skill '{skill_name}' habilitada mas não encontrada")

    def _get_tools(self) -> list[Tool] | None:
        """Converte skills registradas em tools para LLM."""
        if not self.skills.get_all():
            return None

        return [
            Tool(
                name=skill.name,
                description=skill.description,
                parameters=skill.parameters,
            )
            for skill in self.skills.get_all()
        ]

    def _extract_xml_function_calls(self, content: str) -> list[dict[str, Any]] | None:
        """Extrai chamadas de função em formato XML do conteúdo.
        
        Alguns LLMs retornam <function=name>{args}</function> ao invés de JSON.
        Este parser extrai essas chamadas para o formato padrão.
        """
        # Padrão: <function=name>{args}</function> ou <function=name>args</function>
        pattern = r'<function=(\w+)>\s*(\{[^}]*\}|[^<]*)\s*</function>'
        matches = re.findall(pattern, content, re.DOTALL)
        
        if not matches:
            return None
        
        tool_calls = []
        for i, (name, args_str) in enumerate(matches):
            try:
                args_str = args_str.strip()
                if args_str.startswith('{'):
                    # Já é JSON
                    arguments = json.loads(args_str) if args_str else {}
                elif args_str and '=' in args_str:
                    # Formato: param=value
                    arguments = {}
                    for pair in args_str.split(','):
                        if '=' in pair:
                            k, v = pair.split('=', 1)
                            v = v.strip().strip('"\'')
                            # Tenta converter para int/float
                            try:
                                v = int(v)
                            except ValueError:
                                try:
                                    v = float(v)
                                except ValueError:
                                    pass
                            arguments[k.strip()] = v
                else:
                    arguments = {}
                
                tool_calls.append({
                    "id": f"xml_call_{i}",
                    "type": "function",
                    "function": {
                        "name": name,
                        "arguments": arguments,
                    }
                })
            except Exception:
                continue
        
        return tool_calls if tool_calls else None

    def _execute_tool_calls(self, tool_calls: list[dict[str, Any]]) -> list[Message]:
        """Executa chamadas de ferramentas e retorna resultados."""
        results: list[Message] = []

        for call in tool_calls:
            tool_name = call.get("function", {}).get("name")
            tool_args = call.get("function", {}).get("arguments", {})

            if isinstance(tool_args, str):
                tool_args = json.loads(tool_args)
            
            # Garante que tool_args seja um dict (pode ser None se LLM não enviar argumentos)
            if tool_args is None:
                tool_args = {}

            try:
                skill = self.skills.get(tool_name)
                if skill:
                    logger.info(f"Executing skill '{tool_name}' with args: {tool_args}")
                    result = skill.execute(**tool_args)
                    results.append(
                        Message(
                            role="tool",
                            content=str(result),
                            tool_call_id=call.get("id"),
                        )
                    )
                else:
                    logger.warning(f"Skill not found: {tool_name}")
                    results.append(
                        Message(
                            role="tool",
                            content=f"Skill não encontrada: {tool_name}",
                            tool_call_id=call.get("id"),
                        )
                    )
            except Exception as e:
                logger.error(f"Error executing skill '{tool_name}': {e}")
                results.append(
                    Message(
                        role="tool",
                        content=f"Erro executando {tool_name}: {e}",
                        tool_call_id=call.get("id"),
                    )
                )

        return results

    def process(self, user_input: str, session_id: str | None = None) -> str:
        """Processa input do usuário e retorna resposta."""
        # Obtém ou cria sessão
        session = self.session_manager.get_or_create(session_id)

        # Constrói mensagens
        messages = self._build_messages(session, user_input)

        # Obtém tools disponíveis
        tools = self._get_tools()

        # Chama LLM
        response = self.llm.generate(messages, tools)

        # Atualiza histórico
        session.add_message("user", user_input)

        # Processa tool calls se houver (ou extrai do conteúdo se formato XML)
        tool_calls = response.tool_calls
        
        # Fallback: extrai chamadas XML do conteúdo se não houver tool_calls nativos
        if not tool_calls and response.content:
            xml_calls = self._extract_xml_function_calls(response.content)
            if xml_calls:
                tool_calls = xml_calls
        
        if tool_calls:
            # Adiciona resposta do assistant com tool_calls
            session.add_message(
                "assistant",
                response.content or "",
                tool_calls=[
                    {"id": tc.get("id"), "type": "function", "function": tc.get("function")}
                    for tc in tool_calls
                ],
            )

            # Executa tools
            tool_results = self._execute_tool_calls(tool_calls)

            # Adiciona resultados ao histórico
            for result in tool_results:
                session.add_message(
                    result.role,
                    result.content,
                    tool_call_id=result.tool_call_id,
                )

            # Chama LLM novamente com resultados
            messages = self._build_messages(session, "")
            response = self.llm.generate(messages)

        # Limpa qualquer XML residual do conteúdo antes de retornar
        final_content = response.content or ""
        if final_content:
            # Remove tags XML de função do conteúdo final
            final_content = re.sub(r'<function=\w+>\s*(\{[^}]*\}|[^<]*)\s*</function>', '', final_content, flags=re.DOTALL)
            final_content = final_content.strip()
            session.add_message("assistant", final_content)

        return final_content or "(sem resposta)"
