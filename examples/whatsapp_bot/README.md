# 🤖 WhatsApp Bot com agent-base + Evolution API

Este exemplo demonstra como criar um agente que responde mensagens de WhatsApp
usando a Evolution API como gateway.

## 📋 Pré-requisitos

1. **Evolution API** rodando (local ou hospedada)
   - GitHub: https://github.com/evolution-foundation/evolution-api
   - Documentação: https://doc.evolution-api.com/

2. **Instância WhatsApp** criada e conectada na Evolution API

3. **API Key** da instância (disponível no painel da Evolution)

## 🚀 Instalação

### 1. Instale o agent-base com suporte WhatsApp

```bash
cd /caminho/para/agent_base
pip install -e ".[whatsapp]"
```

### 2. Configure o ambiente

```bash
cd examples/whatsapp_bot
cp .env.example .env
# Edite .env com suas configurações
```

### 3. Inicie o servidor

```bash
# Usando o comando instalado
whatsapp-bot --config agent.yaml --port 8000

# Ou via Python
python -m agent_base.whatsapp_bot --config agent.yaml
```

## 🔧 Configuração do Webhook

### Opção 1: Configuração automática

```bash
whatsapp-bot --setup-webhook --webhook-url https://seubot.com/webhook/whatsapp
```

### Opção 2: Configuração manual

Use o painel da Evolution API ou chame o endpoint:

```bash
curl -X POST https://evolution.seuservidor.com/webhook/set/nome_da_instancia \
  -H "Content-Type: application/json" \
  -H "apikey: SUA_API_KEY" \
  -d '{
    "url": "https://seubot.com/webhook/whatsapp",
    "webhook_by_events": false,
    "webhook_base64": false,
    "events": ["MESSAGES_UPSERT", "CONNECTION_UPDATE"]
  }'
```

## 📁 Estrutura

```
whatsapp_bot/
├── agent.yaml              # Configuração do agente
├── .env.example           # Template de variáveis
├── skills/                # Skills customizadas (opcional)
└── README.md              # Este arquivo
```

## 🔍 Testando

### Enviar mensagem manualmente

```bash
curl -X POST http://localhost:8000/send \
  -H "Content-Type: application/json" \
  -d '{
    "number": "5511999999999",
    "text": "Olá! Esta é uma mensagem de teste."
  }'
```

### Verificar status

```bash
curl http://localhost:8000/status
```

## 📚 Endpoints disponíveis

| Endpoint | Método | Descrição |
|----------|--------|-----------|
| `/` | GET | Health check |
| `/status` | GET | Status da conexão WhatsApp |
| `/webhook/whatsapp` | POST | Recebe webhooks da Evolution |
| `/send` | POST | Envia mensagem manualmente |

## 🌐 Expondo para internet

Para receber webhooks, seu servidor precisa estar acessível publicamente:

### Ngrok (desenvolvimento)

```bash
ngrok http 8000
# Use a URL HTTPS fornecida no webhook
whatsapp-bot --setup-webhook --webhook-url https://XXXX.ngrok-free.app/webhook/whatsapp
```

### Deploy (produção)

Deploy em serviços como Railway, Render, Fly.io, etc.

## 🛠️ Customizando

### Adicionar skills

Crie arquivos em `skills/` usando o decorator `@skill`:

```python
from agent_base import skill

@skill(
    name="consultar_dados",
    description="Consulta dados do sistema"
)
def consultar_dados(query: str) -> str:
    # Implementação...
    return f"Resultado para {query}"
```

Depois habilite em `agent.yaml`:

```yaml
skills:
  enabled: ["consultar_dados"]
```

### Usar em código

```python
from agent_base import BaseAgent, WhatsAppAdapter, WhatsAppConfig

# Cria agente
agent = BaseAgent("agent.yaml")

# Configura WhatsApp
config = WhatsAppConfig(
    base_url="https://evolution.seuservidor.com",
    instance="minha_instancia",
    api_key="sua_api_key",
)

# Cria adapter
adapter = WhatsAppAdapter(config, agent)

# Envia mensagem
adapter.send_message("5511999999999", "Olá!")
```

## 🐛 Troubleshooting

### Mensagens não chegam

1. Verifique se o webhook está configurado corretamente
2. Confira os logs do servidor: `whatsapp-bot --config agent.yaml`
3. Teste o endpoint manualmente com curl

### Erro de conexão

- Verifique se a instância está conectada: `GET /status`
- Confirme a API key no painel da Evolution

### Respostas lentas

- Verifique a latência da API Groq
- Considere usar modelo mais rápido (ex: `llama-3.1-8b-instant`)

## 📖 Referências

- [Evolution API Docs](https://doc.evolution-api.com/)
- [Evolution API GitHub](https://github.com/evolution-foundation/evolution-api)
- [agent-base](../..)
