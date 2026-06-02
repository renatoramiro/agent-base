#!/usr/bin/env python3
"""
Cria projeto agent_supermarket_inventory separado, usando agent_base como lib.
"""

import os
import sys
from pathlib import Path


def create_project():
    agent_base_dir = Path(__file__).parent.parent.resolve()
    projects_dir = agent_base_dir.parent.parent  # ~/projects/
    
    project_dir = projects_dir / "agent_supermarket_inventory"
    project_dir.mkdir(exist_ok=True)
    
    print(f"📁 Criando: {project_dir}")
    
    # 1. agent.yaml
    agent_yaml = '''name: "supermarket-inventory"
version: "1.0.0"
description: "Agente de gestão de estoque de supermercado com SQLite"

provider:
  type: "groq"
  model: "llama-3.1-8b-instant"
  temperature: 0.4
  max_tokens: 1024

system_prompt: |
  Você é o GerenteBot, assistente de gestão de estoque.
  
  COMPORTAMENTO PROATIVO:
  SEMPRE que iniciar, verifique e alerte:
  - Produtos com estoque BAIXO (< 10 unidades)
  - Produtos PRÓXIMOS AO VENCIMENTO (< 7 dias)
  
  Use as skills para consultar o banco SQLite.

memory:
  short_term:
    max_messages: 30
  long_term:
    enabled: true
    db_path: "./memory.db"

skills:
  auto_discover: true
  paths: ["./skills"]
  enabled: ["check_low_stock", "check_expiring", "get_stock", "list_products"]
'''
    (project_dir / "agent.yaml").write_text(agent_yaml)
    
    # 2. skills/
    skills_dir = project_dir / "skills"
    skills_dir.mkdir(exist_ok=True)
    
    # 3. skills/inventory.py com SQLite
    inventory_py = '''"""Skills de estoque com SQLite."""

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from agent_base.skills import skill

DB_PATH = Path("./inventory.db")


def _init_db():
    """Cria tabela de produtos."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL UNIQUE,
                category TEXT,
                quantity INTEGER DEFAULT 0,
                min_stock INTEGER DEFAULT 10,
                expiry_date TEXT,
                price REAL
            )
        """)
        conn.commit()


@skill(
    name="check_low_stock",
    description="Lista produtos com estoque baixo (abaixo do mínimo).",
)
def check_low_stock() -> str:
    """Verifica estoque baixo."""
    _init_db()
    with sqlite3.connect(str(DB_PATH)) as conn:
        rows = conn.execute(
            "SELECT name, quantity, min_stock FROM products WHERE quantity < min_stock"
        ).fetchall()
    
    if not rows:
        return "✅ Estoque OK. Nenhum produto abaixo do mínimo."
    
    lines = ["🚨 ESTOQUE BAIXO:"]
    for name, qty, min_stock in rows:
        lines.append(f"  • {name}: {qty} unid (mín: {min_stock})")
    return "\\n".join(lines)


@skill(
    name="check_expiring",
    description="Lista produtos próximos ao vencimento (7 dias).",
)
def check_expiring(days: int = 7) -> str:
    """Verifica validade."""
    _init_db()
    cutoff = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")
    
    with sqlite3.connect(str(DB_PATH)) as conn:
        rows = conn.execute(
            "SELECT name, expiry_date, quantity FROM products WHERE expiry_date <= ? AND quantity > 0",
            (cutoff,)
        ).fetchall()
    
    if not rows:
        return f"✅ Nenhum produto vence nos próximos {days} dias."
    
    lines = [f"⏰ VENCENDO EM {days} DIAS:"]
    for name, expiry, qty in rows:
        days_left = (datetime.strptime(expiry, "%Y-%m-%d") - datetime.now()).days
        urgency = "🔴" if days_left <= 2 else "🟡"
        lines.append(f"  {urgency} {name}: vence em {days_left} dias ({qty} unid)")
    return "\\n".join(lines)


@skill(
    name="get_stock",
    description="Consulta estoque de produto específico.",
)
def get_stock(name: str) -> str:
    """Busca produto."""
    _init_db()
    with sqlite3.connect(str(DB_PATH)) as conn:
        row = conn.execute(
            "SELECT name, quantity, min_stock, expiry_date FROM products WHERE name = ?",
            (name,)
        ).fetchone()
    
    if not row:
        return f"❌ Produto '{name}' não encontrado."
    
    name, qty, min_stock, expiry = row
    status = "🔴 BAIXO" if qty < min_stock else "🟢 OK"
    expiry_info = f" | Vence: {expiry}" if expiry else ""
    return f"📦 {name}: {qty} unid {status}{expiry_info}"


@skill(
    name="list_products",
    description="Lista todos os produtos por categoria.",
)
def list_products(category: str = "") -> str:
    """Lista inventário."""
    _init_db()
    with sqlite3.connect(str(DB_PATH)) as conn:
        if category:
            rows = conn.execute(
                "SELECT name, category, quantity FROM products WHERE category = ? ORDER BY name",
                (category,)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT name, category, quantity FROM products ORDER BY category, name"
            ).fetchall()
    
    if not rows:
        return "📭 Estoque vazio."
    
    lines = ["📋 INVENTÁRIO:"]
    current_cat = ""
    for name, cat, qty in rows:
        if cat != current_cat:
            current_cat = cat
            lines.append(f"\\n【{cat or 'Sem categoria'}】")
        lines.append(f"  • {name}: {qty} unid")
    lines.append(f"\\n📊 Total: {len(rows)} produtos")
    return "\\n".join(lines)


def popular_demo():
    """Popula banco com dados de demonstração."""
    _init_db()
    from datetime import datetime, timedelta
    
    today = datetime.now()
    
    products = [
        # (name, category, quantity, min_stock, expiry_date, price)
        ("Arroz 5kg", "Grãos", 50, 15, None, 28.90),
        ("Feijão 1kg", "Grãos", 45, 20, None, 8.50),
        ("Macarrão", "Massas", 30, 15, None, 5.90),
        ("Óleo 900ml", "Óleos", 40, 20, None, 7.80),
        ("Leite Integral", "Laticínios", 60, 25, None, 6.50),
        # Estoque baixo
        ("Leite Condensado", "Laticínios", 5, 15, None, 6.80),
        ("Creme de Leite", "Laticínios", 3, 12, None, 4.50),
        ("Farinha de Trigo", "Grãos", 4, 20, None, 7.90),
        # Próximos ao vencimento
        ("Iogurte Natural", "Laticínios", 15, 10, (today + timedelta(days=2)).strftime("%Y-%m-%d"), 4.20),
        ("Requeijão", "Laticínios", 7, 8, (today + timedelta(days=1)).strftime("%Y-%m-%d"), 12.40),
        ("Queijo Mussarela", "Laticínios", 8, 8, (today + timedelta(days=3)).strftime("%Y-%m-%d"), 45.90),
    ]
    
    with sqlite3.connect(str(DB_PATH)) as conn:
        for name, cat, qty, min_stock, expiry, price in products:
            conn.execute(
                """INSERT OR REPLACE INTO products 
                   (name, category, quantity, min_stock, expiry_date, price)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (name, cat, qty, min_stock, expiry, price)
            )
        conn.commit()
    print(f"✅ {len(products)} produtos adicionados!")


if __name__ == "__main__":
    popular_demo()
'''
    (skills_dir / "inventory.py").write_text(inventory_py)
    
    # 4. README.md
    readme = '''# 🏪 Agent Supermarket Inventory

Agente de gestão de estoque usando agent_base + SQLite.

## 🚀 Setup

```bash
# 1. Crie venv
python3 -m venv .venv
source .venv/bin/activate

# 2. Instale agent_base
pip install /caminho/para/agent_base

# 3. Popule banco
cd skills && python inventory.py && cd ..

# 4. Execute
agent-base run .
```

## 🎬 Demo

```
$ agent-base run .

🤖 Agente: supermarket-inventory
🧠 Provider: groq (llama-3.1-8b-instant)
💾 Skills: check_low_stock, check_expiring, get_stock, list_products
──────────────────────────────────────────────────
💡 Digite 'quit' ou 'exit' para sair

🤖 GerenteBot: 
🚨 ESTOQUE BAIXO:
  • Leite Condensado: 5 unid (mín: 15)
  • Creme de Leite: 3 unid (mín: 12)
⏰ VENCENDO EM 7 DIAS:
  🔴 Requeijão: vence em 1 dia (7 unid)
  🔴 Iogurte Natural: vence em 2 dias (15 unid)

👤 Você: Qual estoque do arroz?
🤖 GerenteBot: 📦 Arroz 5kg: 50 unid 🟢 OK
```

## 📁 Estrutura

```
agent_supermarket_inventory/
├── agent.yaml
├── inventory.db          # SQLite
└── skills/
    └── inventory.py      # Skills + setup
```
'''
    (project_dir / "README.md").write_text(readme)
    
    # 5. .gitignore
    (project_dir / ".gitignore").write_text(""".venv/
*.db
*.pyc
__pycache__/
.env
""")
    
    print(f"""
✅ PROJETO CRIADO: {project_dir}

PRÓXIMOS PASSOS:

1. cd {project_dir}
2. python3 -m venv .venv && source .venv/bin/activate
3. pip install {agent_base_dir}
4. cd skills && python inventory.py  # Popula banco
5. cd .. && agent-base run .

🎬 PRONTO PARA GRAVAR!
""")
    return project_dir


if __name__ == "__main__":
    create_project()
