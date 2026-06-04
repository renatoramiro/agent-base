"""Entry point para rodar agente via WhatsApp (Evolution API).

Usage:
    python -m agent_base.whatsapp_bot
    python -m agent_base.whatsapp_bot --config agent.yaml --port 8000

Environment variables:
    EVOLUTION_BASE_URL - URL da Evolution API
    EVOLUTION_INSTANCE - Nome da instância WhatsApp
    EVOLUTION_API_KEY - API key da instância
    EVOLUTION_WEBHOOK_PATH - Path para webhooks (default: /webhook/whatsapp)
"""

import argparse
import logging
import os
import sys
from pathlib import Path

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(
        description="Agente WhatsApp via Evolution API"
    )
    parser.add_argument(
        "--config",
        default="agent.yaml",
        help="Caminho para o arquivo agent.yaml (default: agent.yaml)",
    )
    parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="Host para bind do servidor (default: 0.0.0.0)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Porta para o servidor (default: 8000)",
    )
    parser.add_argument(
        "--setup-webhook",
        action="store_true",
        help="Configura webhook automaticamente na Evolution API",
    )
    parser.add_argument(
        "--webhook-url",
        default=None,
        help="URL pública para webhooks (requerido com --setup-webhook)",
    )
    args = parser.parse_args()

    # Verifica configuração
    config_path = Path(args.config)
    if not config_path.exists():
        logger.error(f"Arquivo de configuração não encontrado: {args.config}")
        sys.exit(1)

    # Verifica variáveis de ambiente
    base_url = os.getenv("EVOLUTION_BASE_URL")
    instance = os.getenv("EVOLUTION_INSTANCE")
    api_key = os.getenv("EVOLUTION_API_KEY")

    if not all([base_url, instance, api_key]):
        logger.error(
            "Variáveis de ambiente obrigatórias não configuradas:\n"
            "  - EVOLUTION_BASE_URL\n"
            "  - EVOLUTION_INSTANCE\n"
            "  - EVOLUTION_API_KEY"
        )
        sys.exit(1)

    # Importa aqui para permitir verificação de env antes
    from .adapters.fastapi_app import create_app, run_server
    from .adapters.whatsapp import WhatsAppConfig

    # Cria configuração
    whatsapp_config = WhatsAppConfig(
        base_url=base_url,
        instance=instance,
        api_key=api_key,
        webhook_path=os.getenv("EVOLUTION_WEBHOOK_PATH", "/webhook/whatsapp"),
    )

    # Configura webhook se solicitado
    if args.setup_webhook:
        if not args.webhook_url:
            logger.error("--webhook-url é obrigatório com --setup-webhook")
            sys.exit(1)

        from .adapters.whatsapp import WhatsAppClient

        client = WhatsAppClient(whatsapp_config)
        try:
            result = client.set_webhook(args.webhook_url)
            logger.info(f"Webhook configurado: {result}")
        except Exception as e:
            logger.error(f"Erro ao configurar webhook: {e}")
            sys.exit(1)
        finally:
            client.close()

        print("✅ Webhook configurado com sucesso!")
        return

    # Inicia servidor
    logger.info(f"Iniciando {config_path.stem} via WhatsApp...")
    logger.info(f"Servidor: http://{args.host}:{args.port}")
    logger.info(f"Webhook: POST http://{args.host}:{args.port}{whatsapp_config.webhook_path}")

    run_server(
        agent_config_path=str(config_path),
        whatsapp_config=whatsapp_config,
        host=args.host,
        port=args.port,
    )


if __name__ == "__main__":
    main()
