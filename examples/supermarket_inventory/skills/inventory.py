"""Skills de gestão de estoque para supermercado."""

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from agent_base.skills import skill


# Path do banco de dados de estoque
DB_PATH = Path("./inventory.db")


def _init_db():
    """Inicializa o banco de dados de estoque."""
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


def _get_connection():
    """Retorna conexão com o banco."""
    _init_db()
    return sqlite3.connect(str(DB_PATH))


@skill(
    name="add_product",
    description="Adiciona um novo produto ao estoque. Parâmetros: name (nome), quantity (quantidade), min_stock (estoque mínimo, padrão 10), expiry_date (data de validade AAAA-MM-DD), category (categoria), price (preço).",
)
def add_product(
    name: str,
    quantity: int,
    min_stock: int = 10,
    expiry_date: str = "",
    category: str = "",
    price: float = 0.0,
) -> str:
    """Adiciona novo produto ao estoque."""
    try:
        with _get_connection() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO products 
                (name, category, quantity, min_stock, expiry_date, price, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    name,
                    category,
                    quantity,
                    min_stock,
                    expiry_date if expiry_date else None,
                    price,
                    datetime.now().isoformat(),
                ),
            )
            conn.commit()
        return f"✅ Produto '{name}' adicionado/atualizado. Estoque: {quantity} unidades."
    except Exception as e:
        return f"❌ Erro ao adicionar produto: {e}"


@skill(
    name="get_stock",
    description="Consulta o estoque atual de um produto específico. Parâmetro: name (nome do produto).",
)
def get_stock(name: str) -> str:
    """Consulta estoque de um produto."""
    with _get_connection() as conn:
        row = conn.execute(
            "SELECT name, quantity, min_stock, expiry_date FROM products WHERE name = ?",
            (name,),
        ).fetchone()

    if not row:
        return f"❓ Produto '{name}' não encontrado no estoque."

    product, qty, min_stock, expiry = row
    status = "🔴 BAIXO" if qty < min_stock else "🟢 OK"
    expiry_info = f" | Validade: {expiry}" if expiry else ""
    return f"📦 {product}: {qty} unidades (mín: {min_stock}) {status}{expiry_info}"


@skill(
    name="update_stock",
    description="Atualiza a quantidade em estoque de um produto. Parâmetros: name (nome do produto), quantity (nova quantidade, ou use delta para alteração relativa).",
)
def update_stock(name: str, quantity: Optional[int] = None, delta: int = 0) -> str:
    """Atualiza estoque de um produto."""
    with _get_connection() as conn:
        row = conn.execute(
            "SELECT quantity FROM products WHERE name = ?", (name,)
        ).fetchone()

        if not row:
            return f"❓ Produto '{name}' não encontrado. Use add_product primeiro."

        current_qty = row[0]

        if quantity is not None:
            new_qty = quantity
        else:
            new_qty = current_qty + delta

        if new_qty < 0:
            return f"❌ Erro: estoque não pode ficar negativo (atual: {current_qty}, delta: {delta})"

        conn.execute(
            "UPDATE products SET quantity = ?, last_updated = ? WHERE name = ?",
            (new_qty, datetime.now().isoformat(), name),
        )
        conn.commit()

        if new_qty < 10:
            return f"⚠️ Estoque de '{name}' atualizado para {new_qty} unidades. ATENÇÃO: Estoque baixo!"
        return f"✅ Estoque de '{name}' atualizado: {current_qty} → {new_qty} unidades."


@skill(
    name="check_low_stock",
    description="Verifica e lista todos os produtos com estoque baixo (abaixo do mínimo configurado). Retorna alertas proativos.",
)
def check_low_stock() -> str:
    """Verifica produtos com estoque baixo."""
    with _get_connection() as conn:
        rows = conn.execute(
            """
            SELECT name, quantity, min_stock 
            FROM products 
            WHERE quantity < min_stock
            ORDER BY quantity ASC
            """
        ).fetchall()

    if not rows:
        return "✅ Nenhum produto com estoque baixo. Todos os níveis estão adequados."

    lines = ["🚨 ALERTA DE ESTOQUE BAIXO:"]
    for name, qty, min_stock in rows:
        lines.append(f"   • {name}: {qty} unidades (mínimo: {min_stock})")
    lines.append(f"\n⚠️ Total de produtos em alerta: {len(rows)}")
    return "\n".join(lines)


@skill(
    name="check_expiring",
    description="Verifica e lista produtos próximos ao vencimento (7 dias ou menos). Retorna alertas proativos.",
)
def check_expiring(days: int = 7) -> str:
    """Verifica produtos próximos ao vencimento."""
    cutoff_date = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")

    with _get_connection() as conn:
        rows = conn.execute(
            """
            SELECT name, expiry_date, quantity 
            FROM products 
            WHERE expiry_date IS NOT NULL 
            AND expiry_date <= ?
            AND quantity > 0
            ORDER BY expiry_date ASC
            """,
            (cutoff_date,),
        ).fetchall()

    if not rows:
        return f"✅ Nenhum produto vence nos próximos {days} dias."

    lines = [f"⏰ PRODUTOS PRÓXIMOS AO VENCIMENTO ({days} dias):"]
    for name, expiry, qty in rows:
        days_left = (datetime.strptime(expiry, "%Y-%m-%d") - datetime.now()).days
        urgency = "🔴 URGENTE" if days_left <= 2 else "🟡 Atenção"
        lines.append(f"   • {name}: vence em {days_left} dias ({expiry}) - {qty} unidades {urgency}")
    lines.append(f"\n⚠️ Total de produtos em risco: {len(rows)}")
    return "\n".join(lines)


@skill(
    name="list_products",
    description="Lista todos os produtos do estoque. Parâmetro opcional: category (filtrar por categoria).",
)
def list_products(category: str = "") -> str:
    """Lista produtos do estoque."""
    with _get_connection() as conn:
        if category:
            rows = conn.execute(
                "SELECT name, category, quantity, price FROM products WHERE category = ? ORDER BY name",
                (category,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT name, category, quantity, price FROM products ORDER BY category, name"
            ).fetchall()

    if not rows:
        return "📭 Estoque vazio. Nenhum produto cadastrado."

    lines = ["📋 INVENTÁRIO DE PRODUTOS:"]
    current_category = ""
    for name, cat, qty, price in rows:
        if cat != current_category:
            current_category = cat
            lines.append(f"\n【{cat or 'Sem categoria'}】")
        price_str = f" - R${price:.2f}" if price else ""
        lines.append(f"   • {name}: {qty} un{price_str}")

    lines.append(f"\n📊 Total: {len(rows)} produtos")
    return "\n".join(lines)


@skill(
    name="remove_product",
    description="Remove um produto do estoque. Parâmetro: name (nome do produto).",
)
def remove_product(name: str) -> str:
    """Remove produto do estoque."""
    with _get_connection() as conn:
        cursor = conn.execute("DELETE FROM products WHERE name = ?", (name,))
        conn.commit()

    if cursor.rowcount > 0:
        return f"🗑️ Produto '{name}' removido do estoque."
    return f"❓ Produto '{name}' não encontrado."
