#!/usr/bin/env python3
"""Script para popular o estoque com dados de demonstração."""

from pathlib import Path
import sys

# Adiciona src ao path para importar agent_base
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

# Importa as skills usando o decorator diretamente
from agent_base.skills import skill
from agent_base.memory.long_term import LongTermMemory
from datetime import datetime, timedelta

DB_PATH = Path("./inventory.db")


def _init_db():
    """Inicializa o banco de dados de estoque."""
    import sqlite3
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                category TEXT,
                quantity INTEGER NOT NULL DEFAULT 0,
                min_stock INTEGER DEFAULT 10,
                expiry_date TEXT,
                price REAL,
                last_updated TEXT
            )
        """)
        conn.commit()


def add_product(name: str, quantity: int, min_stock: int = 10, category: str = "", price: float = 0.0, expiry_date: str = ""):
    """Adiciona produto diretamente ao banco."""
    import sqlite3
    _init_db()
    try:
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO products 
                (name, category, quantity, min_stock, expiry_date, price, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (name, category, quantity, min_stock, expiry_date if expiry_date else None, 
                 price, datetime.now().isoformat()),
            )
            conn.commit()
        return f"✅ {name}"
    except Exception as e:
        return f"❌ Erro: {e}"


def setup_demo_inventory():
    """Cria dados de demonstração para o supermercado."""
    from datetime import datetime, timedelta

    print("🚀 Configurando estoque de demonstração...\n")

    # Produtos com estoque OK
    products_ok = [
        ("Arroz Tio João 5kg", 50, 15, "Grãos", 28.90),
        ("Feijão Carioca 1kg", 45, 20, "Grãos", 8.50),
        ("Macarrão Espaguete", 30, 15, "Massas", 5.90),
        ("Óleo de Soja 900ml", 40, 20, "Óleos", 7.80),
        ("Leite Integral 1L", 60, 25, "Laticínios", 6.50),
        ("Café Pilão 500g", 25, 12, "Bebidas", 18.90),
        ("Açúcar Refinado 1kg", 35, 15, "Grãos", 5.40),
        ("Sal Refinado 1kg", 20, 10, "Grãos", 3.20),
    ]

    # Produtos com estoque BAIXO (para demonstrar alertas)
    products_low_stock = [
        ("Leite Condensado", 5, 15, "Laticínios", 6.80),
        ("Creme de Leite", 3, 12, "Laticínios", 4.50),
        ("Farinha de Trigo", 4, 20, "Grãos", 7.90),
        ("Fermento em Pó", 2, 10, "Padaria", 3.80),
        ("Chocolate em Pó", 6, 15, "Bebidas", 12.50),
    ]

    # Produtos próximos ao vencimento (para demonstrar alertas)
    today = datetime.now()
    expiring_soon = [
        ("Iogurte Natural", 15, 10, "Laticínios", 4.20, (today + timedelta(days=2)).strftime("%Y-%m-%d")),
        ("Queijo Mussarela", 8, 8, "Laticínios", 45.90, (today + timedelta(days=3)).strftime("%Y-%m-%d")),
        ("Presunto Fatiado", 5, 6, "Frios", 32.50, (today + timedelta(days=5)).strftime("%Y-%m-%d")),
        ("Margarina", 12, 10, "Laticínios", 8.90, (today + timedelta(days=6)).strftime("%Y-%m-%d")),
        ("Requeijão", 7, 8, "Laticínios", 12.40, (today + timedelta(days=1)).strftime("%Y-%m-%d")),
    ]

    # Produtos com validade distante
    valid_far = [
        ("Biscoito Cream Cracker", 20, 15, "Biscoitos", 5.60, (today + timedelta(days=180)).strftime("%Y-%m-%d")),
        ("Achocolatado em Pó", 18, 12, "Bebidas", 9.90, (today + timedelta(days=365)).strftime("%Y-%m-%d")),
    ]

    # Adiciona produtos com estoque OK
    print("📦 Adicionando produtos com estoque adequado...")
    for name, qty, min_stock, category, price in products_ok:
        result = add_product(
            name=name,
            quantity=qty,
            min_stock=min_stock,
            category=category,
            price=price,
        )
        print(f"   {result}")

    # Adiciona produtos com estoque BAIXO
    print("\n⚠️ Adicionando produtos com estoque BAIXO (para demonstrar alertas)...")
    for name, qty, min_stock, category, price in products_low_stock:
        result = add_product(
            name=name,
            quantity=qty,
            min_stock=min_stock,
            category=category,
            price=price,
        )
        print(f"   {result}")

    # Adiciona produtos próximos ao vencimento
    print("\n⏰ Adicionando produtos próximos ao VENCIMENTO (para demonstrar alertas)...")
    for name, qty, min_stock, category, price, expiry in expiring_soon:
        result = add_product(
            name=name,
            quantity=qty,
            min_stock=min_stock,
            category=category,
            price=price,
            expiry_date=expiry,
        )
        print(f"   {result}")

    # Adiciona produtos com validade distante
    print("\n✅ Adicionando produtos com validade OK...")
    for name, qty, min_stock, category, price, expiry in valid_far:
        result = add_product(
            name=name,
            quantity=qty,
            min_stock=min_stock,
            category=category,
            price=price,
            expiry_date=expiry,
        )
        print(f"   {result}")

    print("\n" + "=" * 60)
    print("✨ Dados de demonstração configurados com sucesso!")
    print("=" * 60)
    print("\n📊 Resumo do estoque:")
    print(f"   • {len(products_ok)} produtos com estoque adequado")
    print(f"   • {len(products_low_stock)} produtos com estoque BAIXO")
    print(f"   • {len(expiring_soon)} produtos próximos ao vencimento")
    print(f"   • {len(valid_far)} produtos com validade distante")
    print("\n🚀 Execute agora:")
    print("   agent-base run examples/supermarket_inventory")


if __name__ == "__main__":
    setup_demo_inventory()
