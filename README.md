# 🤖 Agent Base

Harness Python minimalista e extensível para criar agentes LLM prontos para prototipagem rápida e produção.

## ✨ Features

- **🔧 Provider Swappable**: Groq (default), fácil adicionar outros
- **🧠 Memória Dual**: Short-term (sessão) + Long-term (SQLite)
- **🎯 Skills System**: Auto-descoberta com decorator `@skill`
- **📱 WhatsApp Ready**: Arquitetura preparada para integração
- **⚡ Rápido**: Zero frameworks pesados, controle total

## 🚀 Quick Start

### Instalação

```bash
git clone <repo>
cd agent_base
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

### Configure API Key

```bash
cp .env.example .env
# Edite .env e adicione sua GROQ_API_KEY
```

### Execute Exemplo

```bash
# Hello World
agent-base run examples/hello_world

# Agente com memória
agent-base run examples/memory_demo

# Supermercado com alertas proativos
cd examples/supermarket_inventory
python demo_setup.py
agent-base run .
```

## 📁 Estrutura do Projeto

```
agent_base/
├── src/agent_base/
│   ├── config.py          # Config YAML + Pydantic Settings
│   ├── core/
│   │   ├── agent.py       # BaseAgent - orquestração
│   │   └── session.py     # Gerenciamento de sessões
│   ├── memory/
│   │   ├── base.py        # ABC MemoryProvider
│   │   ├── short_term.py  # Memória em memória
│   │   └── long_term.py   # SQLite persistence
│   ├── providers/
│   │   ├── base.py        # ABC LLMProvider
│   │   └── groq.py        # Groq implementation
│   ├── skills/
│   │   ├── base.py        # @skill decorator
│   │   ├── registry.py    # Auto-descoberta
│   │   └── builtin/       # Skills embutidas
│   │       ├── echo.py
│   │       └── memory.py  # remember/recall
│   └── cli.py             # CLI entry point
└── examples/
    ├── hello_world/       # Exemplo básico
    ├── memory_demo/       # Memória persistente
    └── supermarket_inventory/  # Agente proativo
```

## 🛠️ Criando Seu Agente

### 1. Estrutura Mínima

```bash
mkdir meu_agente
cd meu_agente
```

### 2. Configuração (agent.yaml)

```yaml
name: "meu-agente"
version: "1.0.0"

provider:
  type: "groq"
  model: "llama-3.1-8b-instant"

system_prompt: |
  Você é um assistente especializado em...

memory:
  short_term:
    max_messages: 20
  long_term:
    enabled: true
    db_path: "./memory.db"

skills:
  auto_discover: false
  enabled: ["echo", "remember", "recall"]
```

### 3. Execute

```bash
agent-base run .
```

## 🎯 Skills Customizadas

### Criando uma Skill

```python
# skills/minha_skill.py
from agent_base.skills import skill

@skill(
    name="calcular_frete",
    description="Calcula frete baseado no CEP. Parâmetros: cep (str), peso_kg (float)"
)
def calcular_frete(cep: str, peso_kg: float) -> str:
    """Calcula valor do frete."""
    # Lógica aqui
    valor = peso_kg * 2.5  # simplificado
    return f"Frete para {cep}: R${valor:.2f}"
```

### Registro

```yaml
skills:
  auto_discover: true
  paths: ["./skills"]
  enabled: ["calcular_frete"]
```

### Skills Markdown (SKILL.md)

Suporte nativo ao formato SKILL.md (OpenCode/Claude style):

```markdown
---
name: buscar_cep
description: Busca endereço pelo CEP brasileiro
---

# Buscar CEP

## Quando Usar
- Usuário fornece um CEP
- Pergunta sobre endereço

## Fluxo
1. Valide o CEP (8 dígitos)
2. Execute script em `scripts/consultar.py`
3. Parseie JSON
4. Retorne informações legíveis
```

**Estrutura:**
```
skills/
└── buscar_cep/
    ├── SKILL.md           # Instruções + YAML frontmatter
    ├── scripts/           # Scripts auxiliares
    │   └── consultar.py
    └── references/        # Docs adicionais (opcional)
```

**Diferença:**
- **Python Skills**: Código executa diretamente (function calling)
- **Markdown Skills**: LLM lê instruções e decide workflow

## 🧠 Memória

### Short-term (Sessão)

```python
from agent_base import BaseAgent

agent = BaseAgent(config_path=".")
session = agent.get_session()
session.memory.store("preferencia", "dark_mode")
```

### Long-term (Persistente)

```yaml
memory:
  long_term:
    enabled: true
    db_path: "./memory.db"
```

Skills automáticas: `remember`, `recall`, `search_memory`

## 📱 CLI

```bash
# Listar comandos
agent-base --help

# Executar agente
agent-base run ./meu_agente

# Listar skills disponíveis
agent-base skills

# Criar estrutura exemplo
agent-base init
```

## 🔌 Providers

### Groq (Default)

```yaml
provider:
  type: "groq"
  model: "llama-3.1-8b-instant"
  temperature: 0.7
  max_tokens: 1024
```

### Adicionar Novo Provider

```python
# providers/meuprovider.py
from agent_base.providers import LLMProvider, Message, Response

class MeuProvider(LLMProvider):
    def generate(self, messages, tools=None) -> Response:
        # Implementação
        ...
    
    def supports_tools(self) -> bool:
        return True
```

## 📊 Exemplos

### Hello World

Agente básico com histórico de conversa.

```bash
agent-base run examples/hello_world
```

### Memory Demo

Demonstra memória persistente com skills `remember`/`recall`.

```bash
agent-base run examples/memory_demo
> Lembre que meu nome é João
> Qual é meu nome?
```

### Supermarket Inventory

Agente **proativo** de gestão de estoque.

```bash
cd examples/supermarket_inventory
python demo_setup.py  # Cria dados de demo
agent-base run .

# O agente automaticamente alerta:
# 🚨 ALERTA DE ESTOQUE BAIXO:
#    • Leite Condensado: 5 unidades (mínimo: 15)
# ⏰ PRODUTOS PRÓXIMOS AO VENCIMENTO:
#    • Requeijão: vence em 1 dia
```

### Markdown Skill Demo

Demonstração de **SKILL.md** — skills em formato Markdown com instruções.

```bash
agent-base run examples/markdown_skill_demo

# Interaja:
> Qual o endereço do CEP 01310-100?
# O agente usa a skill em SKILL.md para responder
```

**Estrutura:**
```
skills/buscar_cep/
├── SKILL.md              # YAML frontmatter + instruções
└── scripts/
    └── consultar_viacep.py  # Script auxiliar
```

## 🎓 Para Redes Sociais

**Script de demo rápida:**

```bash
# 1. Setup (30s)
cd examples/supermarket_inventory
python demo_setup.py

# 2. Execute (mostre o alerta proativo)
agent-base run .

# 3. Interaja:
# > Qual o estoque de arroz?
# > Adicione 50 unidades de café
# > Liste produtos vencendo essa semana
```

## � WhatsApp Integration (Evolution API)

Integração nativa com WhatsApp via [Evolution API](https://doc.evolution-api.com/).

### Instalação

```bash
pip install -e ".[whatsapp]"
```

### Uso

```bash
# 1. Configure variáveis de ambiente
export EVOLUTION_BASE_URL="https://evolution.seuservidor.com"
export EVOLUTION_INSTANCE="nome_da_instancia"
export EVOLUTION_API_KEY="sua_api_key"

# 2. Inicie o servidor
whatsapp-bot --config agent.yaml --port 8000

# 3. Configure webhook (opcional)
whatsapp-bot --setup-webhook --webhook-url https://seubot.com/webhook/whatsapp
```

Veja exemplo completo em `examples/whatsapp_bot/`.

### API Endpoints

| Endpoint | Descrição |
|----------|-----------|
| `POST /webhook/whatsapp` | Recebe mensagens do WhatsApp |
| `POST /send` | Envia mensagem manualmente |
| `GET /status` | Status da conexão WhatsApp |

## �🚧 Roadmap

- [x] Core + Config + Groq
- [x] Short-term Memory
- [x] Skills System (@skill decorator)
- [x] Long-term Memory (SQLite)
- [x] Exemplos (hello_world, memory, supermarket)
- [x] Polish (logs, CLI, README)
- [x] **Markdown Skills (SKILL.md)** ⭐ Novo!
- [x] **WhatsApp Integration (Evolution API)** ⭐ Novo!
- [ ] Async support
- [ ] Streaming responses
- [ ] More providers (Ollama, OpenAI)

## 📄 License

MIT

---

**Built with ❤️ for rapid prototyping**
