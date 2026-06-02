# 🤖 Supermarket Inventory Agent

Agente de gestão de estoque de supermercado com comportamento **proativo** - alerta automaticamente sobre produtos com estoque baixo e proximidade de vencimento.

## 🚀 Quick Start

### 1. Configure o ambiente

```bash
cd /home/renato/projects/pindorama_software/agent_base
source .venv/bin/activate
```

### 2. Popule o estoque com dados de demonstração

```bash
cd examples/supermarket_inventory
python demo_setup.py
```

Isso cria:
- 8 produtos com estoque ✅ adequado
- 5 produtos com estoque 🔴 BAIXO
- 5 produtos ⏰ próximos ao vencimento
- 2 produtos com validade distante

### 3. Execute o agente

```bash
agent-base run .
```

## 🎯 Comportamento Proativo

O agente **sempre verifica** ao iniciar conversa:

1. **Estoque baixo**: Produtos abaixo do mínimo configurado
2. **Validade próxima**: Produtos vencendo em 7 dias ou menos

## 🛠️ Skills Disponíveis

| Skill | Descrição |
|-------|-----------|
| `check_low_stock` | Lista produtos com estoque baixo |
| `check_expiring` | Lista produtos próximos ao vencimento |
| `get_stock` | Consulta estoque de produto específico |
| `update_stock` | Atualiza quantidade em estoque |
| `add_product` | Cadastra novo produto |
| `list_products` | Lista todo o inventário |
| `remove_product` | Remove produto do estoque |

## 💬 Exemplos de Uso

```
> check_low_stock
🚨 ALERTA DE ESTOQUE BAIXO:
   • Leite Condensado: 5 unidades (mínimo: 15)
   • Creme de Leite: 3 unidades (mínimo: 12)
   ...

> get_stock Iogurte Natural
📦 Iogurte Natural: 15 unidades (mín: 10) 🟢 OK | Validade: 2024-06-03

> check_expiring
⏰ PRODUTOS PRÓXIMOS AO VENCIMENTO (7 dias):
   • Requeijão: vence em 1 dia (2024-06-03) - 7 unidades 🔴 URGENTE
   • Iogurte Natural: vence em 2 dias (2024-06-04) - 15 unidades 🔴 URGENTE
   ...

> add_product name=Pão de Forma quantity=20 min_stock=10 category=Padaria price=8.90 expiry_date=2024-06-15
✅ Produto 'Pão de Forma' adicionado/atualizado. Estoque: 20 unidades.
```

## 📁 Estrutura

```
supermarket_inventory/
├── agent.yaml           # Configuração do agente
├── demo_setup.py        # Script de dados de demonstração
├── skills/
│   └── inventory.py     # Skills de gestão de estoque
└── README.md
```

## 🔧 Configuração

Edite `agent.yaml` para ajustar:
- **system_prompt**: Comportamento e tom de voz
- **memory**: Persistência de conversas
- **skills.enabled**: Quais skills estão disponíveis

## 🎓 Para Redes Sociais

Este exemplo demonstra:
- ✅ **Skills customizadas** com lógica de negócio
- ✅ **Memória persistente** SQLite
- ✅ **Comportamento proativo** baseado em regras
- ✅ **Integração com LLM** para respostas naturais

**Script para vídeo/demo:**
```bash
# 1. Mostre o setup
python demo_setup.py

# 2. Execute o agente
agent-base run .

# 3. O agente automaticamente alertará sobre:
#    - Leite Condensado: só 5 unidades
#    - Creme de Leite: só 3 unidades  
#    - Requeijão: vence em 1 dia!
#    - Iogurte: vence em 2 dias!
```
