from __future__ import annotations

import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime, timezone

import pandas as pd

from .config import DB_PATH


@dataclass(frozen=True)
class PaperOrder:
    market: str
    symbol: str
    side: str
    quantity: float
    price: float
    memo: str = ""


def ensure_portfolio_db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS paper_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            market TEXT NOT NULL,
            symbol TEXT NOT NULL,
            side TEXT NOT NULL,
            quantity REAL NOT NULL,
            price REAL NOT NULL,
            memo TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS paper_positions (
            market TEXT NOT NULL,
            symbol TEXT NOT NULL,
            quantity REAL NOT NULL,
            avg_price REAL NOT NULL,
            updated_at TEXT NOT NULL,
            PRIMARY KEY (market, symbol)
        )
        """
    )
    return conn


def submit_paper_order(order: PaperOrder) -> dict:
    if order.quantity <= 0:
        raise ValueError("quantity must be positive")
    if order.price <= 0:
        raise ValueError("price must be positive")
    if order.side not in {"buy", "sell"}:
        raise ValueError("side must be buy or sell")

    conn = ensure_portfolio_db()
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        """
        INSERT INTO paper_orders(created_at, market, symbol, side, quantity, price, memo)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (now, order.market, order.symbol, order.side, order.quantity, order.price, order.memo),
    )
    existing = conn.execute(
        "SELECT quantity, avg_price FROM paper_positions WHERE market=? AND symbol=?",
        (order.market, order.symbol),
    ).fetchone()
    current_qty, current_avg = existing if existing else (0.0, 0.0)
    signed_qty = order.quantity if order.side == "buy" else -order.quantity
    new_qty = current_qty + signed_qty
    if new_qty < -1e-9:
        raise ValueError("paper position cannot go negative")
    if order.side == "buy" and new_qty > 0:
        new_avg = ((current_qty * current_avg) + (order.quantity * order.price)) / new_qty
    else:
        new_avg = current_avg if new_qty > 0 else 0.0
    conn.execute(
        """
        INSERT OR REPLACE INTO paper_positions(market, symbol, quantity, avg_price, updated_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (order.market, order.symbol, new_qty, new_avg, now),
    )
    conn.commit()
    conn.close()
    result = asdict(order)
    result["created_at"] = now
    result["mode"] = "paper"
    return result


def portfolio_summary() -> tuple[pd.DataFrame, pd.DataFrame]:
    conn = ensure_portfolio_db()
    positions = pd.read_sql_query("SELECT * FROM paper_positions ORDER BY market, symbol", conn)
    orders = pd.read_sql_query("SELECT * FROM paper_orders ORDER BY id DESC LIMIT 50", conn)
    conn.close()
    return positions, orders
