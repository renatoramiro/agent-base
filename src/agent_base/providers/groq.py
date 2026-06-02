"""Provider Groq."""

import json
import logging
import os
import re
from typing import Any

from groq import Groq

from .base import LLMProvider, Message, Response, Tool

logger = logging.getLogger(__name__)


class GroqProvider(LLMProvider):
    """Provider Groq usando SDK oficial."""

    def __init__(self, api_key: str | None = None, model: str = "llama-3.1-8b-instant"):
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        if not self.api_key:
            raise ValueError("Groq API key required (GROQ_API_KEY env var or constructor)")

        self.model = model
        self.client = Groq(api_key=self.api_key)

    def _convert_message(self, msg: Message) -> dict[str, Any]:
        """Converte Message para formato Groq."""
        result: dict[str, Any] = {"role": msg.role, "content": msg.content}

        if msg.tool_calls:
            result["tool_calls"] = msg.tool_calls
        if msg.tool_call_id:
            result["tool_call_id"] = msg.tool_call_id

        return result

    def _convert_tool(self, tool: Tool) -> dict[str, Any]:
        """Converte Tool para formato Groq function."""
        return {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.parameters,
            },
        }

    def generate(
        self,
        messages: list[Message],
        tools: list[Tool] | None = None,
    ) -> Response:
        """Gera resposta via Groq API."""
        groq_messages = [self._convert_message(m) for m in messages]
        groq_tools = [self._convert_tool(t) for t in tools] if tools else None

        kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": groq_messages,
        }

        if groq_tools:
            kwargs["tools"] = groq_tools
            kwargs["tool_choice"] = "auto"

        try:
            completion = self.client.chat.completions.create(**kwargs)
        except Exception as e:
            # Captura erros de tool_use_failed e extrai a chamada do failed_generation
            error_body = getattr(e, "body", None) or {}
            if isinstance(error_body, dict):
                failed_gen = error_body.get("error", {}).get("failed_generation", "")
            else:
                failed_gen = ""
            
            if failed_gen:
                logger.warning(f"Groq rejected XML tool call, parsing: {failed_gen}")
                parsed = self._parse_failed_generation(failed_gen)
                if parsed:
                    return Response(content=None, tool_calls=parsed)
            raise

        choice = completion.choices[0]
        message = choice.message

        # Converte tool_calls para formato dict
        tool_calls = None
        if hasattr(message, "tool_calls") and message.tool_calls:
            tool_calls = []
            for tc in message.tool_calls:
                tool_calls.append({
                    "id": tc.id,
                    "type": tc.type,
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    }
                })

        return Response(
            content=message.content,
            tool_calls=tool_calls,
            usage={
                "prompt_tokens": completion.usage.prompt_tokens,
                "completion_tokens": completion.usage.completion_tokens,
                "total_tokens": completion.usage.total_tokens,
            }
            if completion.usage
            else None,
        )

    def _parse_failed_generation(self, failed_gen: str) -> list[dict[str, Any]] | None:
        """Extrai tool calls de failed_generation da Groq.
        
        O LLM gera vários formatos malformados. Este parser é bem permissivo:
        - <function=name>{"key": value}</function>
        - <function=name({"key": value})></function>
        - <function=name":{"key": value}</function>
        - <function=name,{"key": value}</function>
        - <function=name />\n
        """
        # Estratégia: extrair nome da função e JSON de argumentos de forma permissiva
        # Captura: <function= seguido do nome (word chars), seguido de qualquer separador, seguido de JSON
        pattern_general = r'<function=(\w+)[^{]*(\{[^}]*\})'
        # Sem argumentos
        pattern_noargs = r'<function=(\w+)\s*/>'
        
        tool_calls = []
        
        matches = re.findall(pattern_general, failed_gen, re.DOTALL)
        for i, (name, args_str) in enumerate(matches):
            arguments = self._parse_args_string(args_str)
            tool_calls.append({
                "id": f"recovered_{i}",
                "type": "function",
                "function": {
                    "name": name,
                    "arguments": arguments,
                }
            })
        
        if not tool_calls:
            # Sem argumentos
            matches = re.findall(pattern_noargs, failed_gen)
            for i, name in enumerate(matches):
                tool_calls.append({
                    "id": f"recovered_noargs_{i}",
                    "type": "function",
                    "function": {
                        "name": name,
                        "arguments": {},
                    }
                })
        
        return tool_calls if tool_calls else None

    def _parse_args_string(self, args_str: str) -> dict[str, Any]:
        """Parse flexível de argumentos em vários formatos."""
        args_str = args_str.strip()
        if not args_str:
            return {}
        
        # Tenta JSON padrão
        try:
            return json.loads(args_str)
        except json.JSONDecodeError:
            pass
        
        # Tenta key: value sem aspas nas keys
        arguments = {}
        for pair in args_str.strip('{}').split(','):
            if ':' in pair:
                k, v = pair.split(':', 1)
                k = k.strip().strip('"\'')
                v = v.strip().strip('"\'')
                try:
                    v = int(v)
                except ValueError:
                    try:
                        v = float(v)
                    except ValueError:
                        pass
                arguments[k] = v
        return arguments

    def supports_tools(self) -> bool:
        return True
