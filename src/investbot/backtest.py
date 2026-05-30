from __future__ import annotations

import pandas as pd

from .data import ensure_db, price_history


def moving_average_backtest(source: str, symbol: str, short: int = 5, long: int = 20) -> dict:
    frame = price_history(source, symbol)
    if len(frame) < long + 2:
        return {
            "source": source,
            "symbol": symbol,
            "status": "insufficient_data",
            "observations": len(frame),
        }
    close = frame["close"].astype(float)
    returns = close.pct_change().fillna(0)
    signal = (close.rolling(short).mean() > close.rolling(long).mean()).astype(float)
    strategy_returns = signal.shift(1).fillna(0) * returns
    equity = (1 + strategy_returns).cumprod()
    buy_hold = close / close.iloc[0]
    return {
        "source": source,
        "symbol": symbol,
        "status": "ok",
        "observations": int(len(frame)),
        "strategy_return": float(equity.iloc[-1] - 1),
        "buy_hold_return": float(buy_hold.iloc[-1] - 1),
        "exposure": float(signal.mean()),
        "last_signal": "long" if signal.iloc[-1] > 0 else "cash",
    }


def backtest_table() -> pd.DataFrame:
    conn = ensure_db()
    symbols = pd.read_sql_query("SELECT DISTINCT source, symbol FROM prices ORDER BY source, symbol", conn)
    conn.close()
    rows = [moving_average_backtest(row.source, row.symbol) for row in symbols.itertuples(index=False)]
    return pd.DataFrame(rows)
