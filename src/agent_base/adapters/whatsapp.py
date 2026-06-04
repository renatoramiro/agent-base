"""Adapter WhatsApp via Evolution API.

Este módulo fornece integração com WhatsApp através da Evolution API,
permitindo enviar e receber mensagens via webhooks.

Documentação: https://doc.evolution-api.com/
"""

import logging
from dataclasses import dataclass
from typing import Any

import httpx

logger = logging.getLogger(__name__)


@dataclass
class WhatsAppConfig:
    """Configuração para Evolution API."""

    base_url: str  # Ex: https://evolution.seuservidor.com
    instance: str  # Nome da instância WhatsApp
    api_key: str   # API key da instância
    webhook_path: str = "/webhook/whatsapp"  # Path para receber webhooks


class WhatsAppClient:
    """Cliente HTTP para Evolution API."""

    def __init__(self, config: WhatsAppConfig):
        self.config = config
        self._client = httpx.Client(timeout=30.0)

    def _headers(self) -> dict[str, str]:
        return {
            "Content-Type": "application/json",
            "apikey": self.config.api_key,
        }

    def send_text(
        self,
        number: str,
        text: str,
        delay: int = 0,
        link_preview: bool = True,
    ) -> dict[str, Any]:
        """Envia mensagem de texto.

        Args:
            number: Número com código do país (ex: 5511999999999)
            text: Texto da mensagem
            delay: Atraso em ms antes de enviar
            link_preview: Mostrar preview de links

        Returns:
            Resposta da API com dados da mensagem enviada
        """
        url = f"{self.config.base_url}/message/sendText/{self.config.instance}"

        payload = {
            "number": number,
            "text": text,
            "delay": delay,
            "linkPreview": link_preview,
        }

        try:
            response = self._client.post(
                url,
                headers=self._headers(),
                json=payload,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error sending message: {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            raise

    def set_webhook(self, webhook_url: str, events: list[str] | None = None) -> dict[str, Any]:
        """Configura webhook para receber eventos.

        Args:
            webhook_url: URL completa para receber webhooks
            events: Lista de eventos (default: MESSAGES_UPSERT)

        Returns:
            Resposta da API
        """
        url = f"{self.config.base_url}/webhook/set/{self.config.instance}"

        if events is None:
            events = ["MESSAGES_UPSERT", "CONNECTION_UPDATE"]

        payload = {
            "url": webhook_url,
            "webhook_by_events": False,
            "webhook_base64": False,
            "events": events,
        }

        try:
            response = self._client.post(
                url,
                headers=self._headers(),
                json=payload,
            )
            response.raise_for_status()
            logger.info(f"Webhook configurado: {webhook_url}")
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error setting webhook: {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"Error setting webhook: {e}")
            raise

    def get_instance_status(self) -> dict[str, Any]:
        """Retorna status da instância WhatsApp."""
        url = f"{self.config.base_url}/instance/connectionState/{self.config.instance}"

        try:
            response = self._client.get(url, headers=self._headers())
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error getting status: {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"Error getting status: {e}")
            raise

    def close(self) -> None:
        """Fecha conexão HTTP."""
        self._client.close()


class WhatsAppAdapter:
    """Adapter completo para WhatsApp via Evolution API.

    Integra com BaseAgent para processar mensagens recebidas
    e enviar respostas.
    """

    def __init__(self, config: WhatsAppConfig, agent=None):
        """Inicializa adapter.

        Args:
            config: Configuração da Evolution API
            agent: Instância de BaseAgent (opcional, pode setar depois)
        """
        self.config = config
        self.client = WhatsAppClient(config)
        self.agent = agent
        self._session_prefix = f"whatsapp_{config.instance}"

    def set_agent(self, agent) -> None:
        """Define o agente após inicialização."""
        self.agent = agent

    def process_webhook(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Processa payload de webhook da Evolution API.

        Args:
            payload: JSON recebido no webhook

        Returns:
            Resultado do processamento
        """
        event = payload.get("event")
        data = payload.get("data", {})

        logger.debug(f"Received webhook event: {event}")

        if event == "MESSAGES_UPSERT":
            return self._handle_message_upsert(data)
        elif event == "CONNECTION_UPDATE":
            return self._handle_connection_update(data)
        else:
            logger.debug(f"Ignoring event: {event}")
            return {"status": "ignored", "event": event}

    def _handle_message_upsert(self, data: dict[str, Any]) -> dict[str, Any]:
        """Processa nova mensagem recebida."""
        message_data = data.get("message", {})

        # Ignora mensagens enviadas pelo próprio bot
        key = data.get("key", {})
        if key.get("fromMe"):
            return {"status": "ignored", "reason": "message_from_me"}

        # Extrai informações da mensagem
        remote_jid = key.get("remoteJid", "")
        sender_number = remote_jid.split("@")[0] if "@" in remote_jid else ""

        # Extrai texto da mensagem (pode estar em diferentes campos)
        text = ""
        if "conversation" in message_data:
            text = message_data["conversation"]
        elif "extendedTextMessage" in message_data:
            text = message_data["extendedTextMessage"].get("text", "")

        if not text:
            return {"status": "ignored", "reason": "no_text_content"}

        logger.info(f"Message from {sender_number}: {text[:50]}...")

        # Processa com o agente se disponível
        if self.agent:
            session_id = f"{self._session_prefix}_{sender_number}"
            try:
                response = self.agent.process(text, session_id)
                # Envia resposta de volta
                self.send_message(sender_number, response)
                return {
                    "status": "processed",
                    "sender": sender_number,
                    "response": response[:100] + "..." if len(response) > 100 else response,
                }
            except Exception as e:
                logger.exception("Error processing message with agent")
                return {"status": "error", "error": str(e)}

        return {"status": "received", "sender": sender_number, "text": text}

    def _handle_connection_update(self, data: dict[str, Any]) -> dict[str, Any]:
        """Processa atualização de conexão."""
        state = data.get("state")
        logger.info(f"Connection state changed: {state}")
        return {"status": "connection_update", "state": state}

    def send_message(self, number: str, text: str) -> dict[str, Any]:
        """Envia mensagem para um número.

        Args:
            number: Número do destinatário (com código do país)
            text: Texto da mensagem

        Returns:
            Resposta da API
        """
        # Remove caracteres não numéricos
        clean_number = "".join(c for c in number if c.isdigit())
        return self.client.send_text(clean_number, text)

    def setup_webhook(self, base_url: str) -> dict[str, Any]:
        """Configura webhook automaticamente.

        Args:
            base_url: URL base do servidor (ex: https://meubot.com)

        Returns:
            Resposta da API
        """
        webhook_url = f"{base_url.rstrip('/')}{self.config.webhook_path}"
        return self.client.set_webhook(webhook_url)

    def get_status(self) -> dict[str, Any]:
        """Retorna status da conexão WhatsApp."""
        return self.client.get_instance_status()

    def close(self) -> None:
        """Fecha conexões."""
        self.client.close()
