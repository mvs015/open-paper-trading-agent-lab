from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict
from pathlib import Path
from typing import Any

import pandas as pd

from .agents import run_agent_panel
from .backtest import backtest_table
from .config import PROJECT_ROOT
from .data import ensure_db, latest_summary
from .news import news_sentiment_summary
from .risk import risk_table

REPORT_DIR = PROJECT_ROOT / "reports" / "daily"


def ensure_decision_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS decision_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            regime TEXT NOT NULL,
            action TEXT NOT NULL,
            confidence REAL NOT NULL,
            summary TEXT NOT NULL,
            payload TEXT NOT NULL
        )
        """
    )


def _stance_score(stance: str) -> float:
    mapping = {
        "risk_on": 1.0,
        "watchlist": 0.65,
        "neutral": 0.5,
        "risk_off": 0.0,
    }
    return mapping.get(stance, 0.5)


def _macro_context(indicators: pd.DataFrame) -> dict[str, float | None]:
    values: dict[str, float | None] = {"DGS10": None, "DFF": None, "VIXCLS": None}
    if indicators.empty:
        return values
    for symbol in values:
        rows = indicators[indicators["symbol"] == symbol]
        if not rows.empty:
            values[symbol] = float(rows.iloc[-1]["value"])
    return values


def _choose_action(score: float, risk: pd.DataFrame) -> tuple[str, str]:
    if risk.empty:
        if score >= 0.65:
            return "watch", "Signals lean constructive, but risk data is not ready."
        return "wait", "Risk data is not ready; preserve optionality."

    max_drawdown = float(risk["max_drawdown"].dropna().min()) if "max_drawdown" in risk else 0.0
    volatility = float(risk["volatility_ann"].dropna().max()) if "volatility_ann" in risk else 0.0

    if score < 0.35:
        return "defensive", "Macro or agent mix is defensive; avoid new aggressive entries."
    if max_drawdown < -0.25 or volatility > 0.8:
        return "small_watch", "Opportunity exists, but volatility/drawdown require smaller sizing."
    if score >= 0.65:
        return "prepare_entry", "Signals are constructive enough to prepare a controlled entry plan."
    return "watch", "Signals are mixed; keep a watchlist and wait for cleaner confirmation."


def _deepseek_review(base_summary: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    try:
        from .llm import deepseek_chat

        compact_payload = {
            "macro": payload.get("macro"),
            "agents": payload.get("agents"),
            "risk": payload.get("risk"),
            "backtests": payload.get("backtests"),
            "news": payload.get("news"),
        }
        response = deepseek_chat(
            [
                {
                    "role": "system",
                    "content": (
                        "You are an AI investment review agent. "
                        "You do not give live trading orders. "
                        "Focus on market regime, whipsaw risk, missing risks, and paper-trading next steps. "
                        "Return JSON only."
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "base_summary": base_summary,
                            "data": compact_payload,
                            "required_schema": {
                                "regime_review": "string",
                                "whipsaw_risk": "low|medium|high",
                                "key_risks": ["string"],
                                "paper_trading_action": "string",
                                "rationale": "string",
                            },
                        },
                        ensure_ascii=False,
                    ),
                },
            ],
            temperature=0.1,
            max_tokens=900,
            response_format={"type": "json_object"},
        )
        return json.loads(response["choices"][0]["message"]["content"])
    except Exception as exc:
        return {"error": str(exc)}


def generate_decision_report() -> dict[str, object]:
    prices, indicators = latest_summary()
    agent_views = run_agent_panel(prices, indicators)
    risk = risk_table()
    backtests = backtest_table()
    news = news_sentiment_summary()

    score = sum(_stance_score(view.stance) * view.confidence for view in agent_views) / max(
        sum(view.confidence for view in agent_views),
        1,
    )
    if score >= 0.65:
        regime = "risk_on_watch"
    elif score <= 0.35:
        regime = "risk_off"
    else:
        regime = "mixed"

    action, reason = _choose_action(score, risk)
    macro = _macro_context(indicators)
    confidence = min(max(abs(score - 0.5) * 1.4 + 0.45, 0.0), 0.85)
    summary = (
        f"Regime is {regime}. Recommended action is {action}. "
        f"{reason} Macro snapshot: DGS10={macro['DGS10']}, DFF={macro['DFF']}, VIXCLS={macro['VIXCLS']}."
    )
    payload = {
        "score": score,
        "macro": macro,
        "agents": [asdict(view) for view in agent_views],
        "risk": risk.to_dict(orient="records"),
        "backtests": backtests.to_dict(orient="records"),
        "news": news.to_dict(orient="records"),
    }
    ai_review = _deepseek_review(summary, payload)
    if ai_review:
        payload["ai_review"] = ai_review

    conn = ensure_db()
    ensure_decision_schema(conn)
    created_at = pd.Timestamp.utcnow().isoformat()
    conn.execute(
        """
        INSERT INTO decision_reports(created_at, regime, action, confidence, summary, payload)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (created_at, regime, action, float(confidence), summary, json.dumps(payload, ensure_ascii=False)),
    )
    conn.commit()
    report_id = int(conn.execute("SELECT last_insert_rowid()").fetchone()[0])
    conn.close()
    return {
        "id": report_id,
        "created_at": created_at,
        "regime": regime,
        "action": action,
        "confidence": float(confidence),
        "summary": summary,
        "payload": payload,
    }


def _format_records(records: list[dict[str, object]], fields: tuple[str, ...], limit: int = 8) -> str:
    if not records:
        return "- No data"
    lines = []
    for row in records[:limit]:
        parts = [f"{field}={row.get(field)}" for field in fields if field in row]
        lines.append(f"- {', '.join(parts)}")
    return "\n".join(lines)


def render_markdown_report(report: dict[str, object]) -> str:
    payload = report["payload"]
    if not isinstance(payload, dict):
        payload = {}

    agents = payload.get("agents", [])
    risk = payload.get("risk", [])
    backtests = payload.get("backtests", [])
    news = payload.get("news", [])
    macro = payload.get("macro", {})

    return "\n".join(
        [
            f"# Daily Decision Report #{report['id']}",
            "",
            f"- Created at: {report['created_at']}",
            f"- Regime: {report['regime']}",
            f"- Action: {report['action']}",
            f"- Confidence: {float(report['confidence']):.2f}",
            "",
            "## Summary",
            "",
            str(report["summary"]),
            "",
            "## Macro",
            "",
            _format_records([macro] if isinstance(macro, dict) else [], ("DGS10", "DFF", "VIXCLS")),
            "",
            "## Agent Views",
            "",
            _format_records(agents if isinstance(agents, list) else [], ("agent", "stance", "confidence", "rationale")),
            "",
            "## Risk Snapshot",
            "",
            _format_records(
                risk if isinstance(risk, list) else [],
                ("source", "symbol", "return_20d", "volatility_ann", "max_drawdown", "var_95_1d"),
            ),
            "",
            "## Backtest Snapshot",
            "",
            _format_records(
                backtests if isinstance(backtests, list) else [],
                ("source", "symbol", "status", "strategy_return", "buy_hold_return", "last_signal"),
            ),
            "",
            "## News Sentiment",
            "",
            _format_records(
                news if isinstance(news, list) else [],
                ("query", "items", "avg_sentiment", "positive_items", "negative_items"),
            ),
            "",
            "## AI Review",
            "",
            json.dumps(payload.get("ai_review", {"status": "not_available"}), ensure_ascii=False, indent=2),
            "",
            "## Execution Boundary",
            "",
            "- This is not a live trading instruction.",
            "- Brokerage execution requires explicit owner approval.",
            "- AI model and external API choices are still pending.",
            "",
        ]
    )


def save_markdown_report(report: dict[str, object], report_dir: Path = REPORT_DIR) -> Path:
    report_dir.mkdir(parents=True, exist_ok=True)
    created = str(report["created_at"]).replace(":", "").replace("-", "").split(".")[0]
    path = report_dir / f"decision_{created}_id{report['id']}.md"
    path.write_text(render_markdown_report(report), encoding="utf-8")
    return path


def latest_decision_reports(limit: int = 10) -> pd.DataFrame:
    conn = ensure_db()
    ensure_decision_schema(conn)
    frame = pd.read_sql_query(
        """
        SELECT id, created_at, regime, action, confidence, summary
        FROM decision_reports
        ORDER BY id DESC
        LIMIT ?
        """,
        conn,
        params=(limit,),
    )
    conn.close()
    return frame
