"""FastAPI app para receber webhooks do WhatsApp.

Este módulo fornece um servidor web para receber webhooks da Evolution API
e processar mensagens através do BaseAgent.
"""

import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from .. import BaseAgent
from .whatsapp import WhatsAppAdapter, WhatsAppConfig

logger = logging.getLogger(__name__)


def create_app(
    agent_config_path: str | Path | None = None,
    whatsapp_config: WhatsAppConfig | None = None,
) -> FastAPI:
    """Cria aplicação FastAPI com webhook handler.

    Args:
        agent_config_path: Caminho para agent.yaml
        whatsapp_config: Configuração WhatsApp (opcional, pode usar env vars)

    Returns:
        Aplicação FastAPI configurada
    """
    app = FastAPI(title="Agent WhatsApp Bot", version="1.0.0")

    # Carrega agente
    if agent_config_path:
        agent = BaseAgent(str(agent_config_path))
    else:
        # Procura agent.yaml no diretório atual
        default_path = Path("agent.yaml")
        if default_path.exists():
            agent = BaseAgent(str(default_path))
        else:
            raise ValueError("agent.yaml não encontrado. Especifique agent_config_path.")

    # Configura WhatsApp
    if whatsapp_config is None:
        import os

        base_url = os.getenv("EVOLUTION_BASE_URL")
        instance = os.getenv("EVOLUTION_INSTANCE")
        api_key = os.getenv("EVOLUTION_API_KEY")

        if not all([base_url, instance, api_key]):
            raise ValueError(
                "Configuração WhatsApp incompleta. "
                "Defina EVOLUTION_BASE_URL, EVOLUTION_INSTANCE e EVOLUTION_API_KEY "
                "ou passe whatsapp_config."
            )

        whatsapp_config = WhatsAppConfig(
            base_url=base_url,
            instance=instance,
            api_key=api_key,
            webhook_path=os.getenv("EVOLUTION_WEBHOOK_PATH", "/webhook/whatsapp"),
        )

    # Cria adapter
    adapter = WhatsAppAdapter(whatsapp_config, agent)
    app.state.adapter = adapter
    app.state.agent = agent

    @app.get("/")
    async def health_check():
        """Health check endpoint."""
        return {"status": "ok", "agent": agent.config.name}

    @app.get("/status")
    async def whatsapp_status():
        """Retorna status da conexão WhatsApp."""
        try:
            status = adapter.get_status()
            return {"status": "ok", "whatsapp": status}
        except Exception as e:
            logger.exception("Error getting WhatsApp status")
            raise HTTPException(status_code=500, detail=str(e))

    @app.post(whatsapp_config.webhook_path)
    async def whatsapp_webhook(request: Request):
        """Recebe webhooks da Evolution API."""
        try:
            payload = await request.json()
            logger.debug(f"Webhook received: {payload}")

            result = adapter.process_webhook(payload)
            return JSONResponse(content=result)

        except Exception as e:
            logger.exception("Error processing webhook")
            raise HTTPException(status_code=500, detail=str(e))

    @app.post("/send")
    async def send_message(request: Request):
        """Endpoint para enviar mensagem manualmente."""
        try:
            data = await request.json()
            number = data.get("number")
            text = data.get("text")

            if not number or not text:
                raise HTTPException(
                    status_code=400,
                    detail="Campos 'number' e 'text' são obrigatórios"
                )

            result = adapter.send_message(number, text)
            return {"status": "sent", "result": result}

        except Exception as e:
            logger.exception("Error sending message")
            raise HTTPException(status_code=500, detail=str(e))

    return app


def run_server(
    agent_config_path: str | Path | None = None,
    whatsapp_config: WhatsAppConfig | None = None,
    host: str = "0.0.0.0",
    port: int = 8000,
) -> None:
    """Inicia servidor FastAPI.

    Args:
        agent_config_path: Caminho para agent.yaml
        whatsapp_config: Configuração WhatsApp
        host: Host para bind
        port: Porta para bind
    """
    import uvicorn

    app = create_app(agent_config_path, whatsapp_config)
    uvicorn.run(app, host=host, port=port)
