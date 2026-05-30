from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

import pandas as pd

from .config import DB_PATH


DEFAULT_SYMBOLS = [
    ("kr", "005930", "Samsung Electronics", "equity", "core"),
    ("kr", "000660", "SK Hynix", "equity", "core"),
    ("us", "SPY", "SPDR S&P 500 ETF", "etf", "core"),
    ("us", "QQQ", "Invesco QQQ Trust", "etf", "growth"),
    ("us", "GLD", "SPDR Gold Shares", "commodity_etf", "hedge"),
    ("us", "TLT", "iShares 20+ Year Treasury Bond ETF", "bond_etf", "rates"),
]


def ensure_watchlist_db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS watchlist (
            source TEXT NOT NULL,
            symbol TEXT NOT NULL,
            name TEXT NOT NULL,
            asset_type TEXT NOT NULL,
            bucket TEXT NOT NULL,
            active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            PRIMARY KEY (source, symbol)
        )
        """
    )
    return conn


def seed_default_watchlist() -> int:
    conn = ensure_watchlist_db()
    now = datetime.now(timezone.utc).isoformat()
    rows = [(source, symbol, name, asset_type, bucket, 1, now) for source, symbol, name, asset_type, bucket in DEFAULT_SYMBOLS]
    conn.executemany(
        """
        INSERT OR IGNORE INTO watchlist(source, symbol, name, asset_type, bucket, active, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        rows,
    )
    changed = conn.total_changes
    conn.commit()
    conn.close()
    return changed


def watchlist(active_only: bool = True) -> pd.DataFrame:
    conn = ensure_watchlist_db()
    where = "WHERE active = 1" if active_only else ""
    frame = pd.read_sql_query(
        f"SELECT source, symbol, name, asset_type, bucket, active, created_at FROM watchlist {where} ORDER BY bucket, source, symbol",
        conn,
    )
    conn.close()
    return frame


def watchlist_symbols(source: str) -> tuple[str, ...]:
    frame = watchlist()
    values = frame[frame["source"] == source]["symbol"].astype(str).tolist()
    return tuple(values)
