from __future__ import annotations

import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime, timezone

import pandas as pd

from .config import DB_PATH
from .data import ensure_db, price_history
from .kis import domestic_quote
from .portfolio import PaperOrder, portfolio_summary, submit_paper_order


@dataclass(frozen=True)
class SignalDecision:
    market: str
    symbol: str
    price: float
    direction: str
    action: str
    strength: str
    whipsaw_risk: str
    volume_ratio: float | None
    trend_alignment: str
    invalidation_level: float | None
    rationale: str


def ensure_strategy_db() -> None:
    conn = ensure_db()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS strategy_signals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            market TEXT NOT NULL,
            symbol TEXT NOT NULL,
            price REAL NOT NULL,
            direction TEXT NOT NULL,
            action TEXT NOT NULL,
            strength TEXT NOT NULL,
            whipsaw_risk TEXT NOT NULL,
            volume_ratio REAL,
            trend_alignment TEXT NOT NULL,
            invalidation_level REAL,
            rationale TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def _current_kr_price(symbol: str, fallback: float) -> float:
    try:
        quote = domestic_quote(symbol)
        output = quote.get("output", {}) or {}
        price = float(str(output.get("stck_prpr", "")).replace(",", ""))
        return price if price > 0 else fallback
    except Exception:
        return fallback


def evaluate_kr_signal(symbol: str) -> SignalDecision:
    history = price_history("kr", symbol)
    if len(history) < 30:
        return SignalDecision("kr", symbol, 0.0, "neutral", "watch", "weak", "high", None, "insufficient", None, "Not enough data.")

    close = history["close"].astype(float)
    high = history["high"].astype(float)
    low = history["low"].astype(float)
    volume = history["volume"].astype(float)
    fallback_price = float(close.iloc[-1])
    price = _current_kr_price(symbol, fallback_price)

    ma5 = float(close.tail(5).mean())
    ma20 = float(close.tail(20).mean())
    ma60 = float(close.tail(60).mean()) if len(close) >= 60 else ma20
    vol20 = float(volume.tail(20).mean()) if volume.tail(20).mean() else 0.0
    volume_ratio = float(volume.iloc[-1] / vol20) if vol20 > 0 else None
    true_range = pd.concat(
        [
            (high - low),
            (high - close.shift(1)).abs(),
            (low - close.shift(1)).abs(),
        ],
        axis=1,
    ).max(axis=1)
    atr14 = float(true_range.tail(14).mean())
    invalidation = max(price - atr14 * 1.5, 0)

    short_up = price > ma5 > ma20
    higher_up = price > ma20 >= ma60
    trend_alignment = "aligned_up" if short_up and higher_up else "mixed"
    volume_ok = volume_ratio is not None and volume_ratio >= 1.5

    if trend_alignment == "aligned_up" and volume_ok:
        return SignalDecision(
            "kr",
            symbol,
            price,
            "bullish",
            "paper_buy",
            "moderate",
            "medium",
            volume_ratio,
            trend_alignment,
            invalidation,
            "Trend is aligned and recent volume is at least 1.5x the 20-period average.",
        )
    if trend_alignment == "aligned_up":
        return SignalDecision(
            "kr",
            symbol,
            price,
            "bullish",
            "watch",
            "weak",
            "medium",
            volume_ratio,
            trend_alignment,
            invalidation,
            "Trend is constructive, but volume confirmation is not strong enough.",
        )
    return SignalDecision(
        "kr",
        symbol,
        price,
        "neutral",
        "watch",
        "weak",
        "high",
        volume_ratio,
        trend_alignment,
        invalidation,
        "Trend alignment is mixed, so whipsaw risk remains high.",
    )


def record_signal(signal: SignalDecision) -> None:
    ensure_strategy_db()
    conn = ensure_db()
    conn.execute(
        """
        INSERT INTO strategy_signals(
            created_at, market, symbol, price, direction, action, strength, whipsaw_risk,
            volume_ratio, trend_alignment, invalidation_level, rationale
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            datetime.now(timezone.utc).isoformat(),
            signal.market,
            signal.symbol,
            signal.price,
            signal.direction,
            signal.action,
            signal.strength,
            signal.whipsaw_risk,
            signal.volume_ratio,
            signal.trend_alignment,
            signal.invalidation_level,
            signal.rationale,
        ),
    )
    conn.commit()
    conn.close()


def _paper_quantity(symbol: str) -> float:
    positions, _ = portfolio_summary()
    row = positions[(positions["market"] == "kr") & (positions["symbol"] == symbol)]
    if row.empty:
        return 0.0
    return float(row.iloc[0]["quantity"])


def run_strategy_once(symbols: tuple[str, ...] = ("005930", "000660")) -> list[dict]:
    results = []
    for symbol in symbols:
        signal = evaluate_kr_signal(symbol)
        record_signal(signal)
        order_result = None
        if signal.action == "paper_buy" and _paper_quantity(symbol) < 3:
            order_result = submit_paper_order(
                PaperOrder(
                    market=signal.market,
                    symbol=signal.symbol,
                    side="buy",
                    quantity=1,
                    price=signal.price,
                    memo=f"strategy:{signal.rationale}",
                )
            )
        row = asdict(signal)
        row["paper_order"] = order_result
        results.append(row)
    return results


def strategy_signal_history(limit: int = 50) -> pd.DataFrame:
    ensure_strategy_db()
    conn = sqlite3.connect(DB_PATH)
    frame = pd.read_sql_query(
        """
        SELECT id, created_at, market, symbol, price, direction, action, strength, whipsaw_risk,
               volume_ratio, trend_alignment, invalidation_level, rationale
        FROM strategy_signals
        ORDER BY id DESC
        LIMIT ?
        """,
        conn,
        params=(limit,),
    )
    conn.close()
    return frame

