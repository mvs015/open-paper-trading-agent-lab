from __future__ import annotations

import math

import pandas as pd

from .data import ensure_db, price_history


def compute_price_risk(source: str, symbol: str) -> dict[str, float | str | int | None]:
    frame = price_history(source, symbol)
    if len(frame) < 3:
        return {
            "source": source,
            "symbol": symbol,
            "observations": len(frame),
            "last_close": None,
            "return_20d": None,
            "volatility_ann": None,
            "max_drawdown": None,
            "var_95_1d": None,
        }

    close = frame["close"].astype(float)
    returns = close.pct_change().dropna()
    rolling_max = close.cummax()
    drawdowns = close / rolling_max - 1
    return_20d = close.iloc[-1] / close.iloc[-21] - 1 if len(close) >= 21 else close.iloc[-1] / close.iloc[0] - 1
    volatility = returns.std() * math.sqrt(252) if len(returns) > 1 else 0.0
    var_95 = returns.quantile(0.05) if not returns.empty else 0.0

    return {
        "source": source,
        "symbol": symbol,
        "observations": int(len(frame)),
        "last_close": float(close.iloc[-1]),
        "return_20d": float(return_20d),
        "volatility_ann": float(volatility),
        "max_drawdown": float(drawdowns.min()),
        "var_95_1d": float(var_95),
    }


def risk_table() -> pd.DataFrame:
    conn = ensure_db()
    symbols = pd.read_sql_query("SELECT DISTINCT source, symbol FROM prices ORDER BY source, symbol", conn)
    conn.close()
    rows = [compute_price_risk(row.source, row.symbol) for row in symbols.itertuples(index=False)]
    return pd.DataFrame(rows)
