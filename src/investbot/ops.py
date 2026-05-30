from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import PROJECT_ROOT


def pending_decisions() -> pd.DataFrame:
    rows = [
        {
            "area": "AI model",
            "status": "pending_owner_discussion",
            "decision_needed": "Choose hosted/cloud model vs local/hybrid model.",
            "notes": "Must balance reasoning quality, cost, latency, Korean support, tool use, and privacy.",
        },
        {
            "area": "Broker API",
            "status": "pending_owner_discussion",
            "decision_needed": "Choose broker and confirm paper/live order workflow.",
            "notes": "Start with paper mode. Live trading requires explicit approval and safety limits.",
        },
        {
            "area": "US market data",
            "status": "needs_api_key",
            "decision_needed": "Choose data feed for US stocks/ETFs.",
            "notes": "Yahoo is rate-limited on the server. Stooq/Alpha Vantage keys are supported as fallbacks.",
        },
        {
            "area": "News sources",
            "status": "pending_policy",
            "decision_needed": "Agree allowed sources and scraping/API method.",
            "notes": "Candidates include broker HTS news, RSS/API feeds, filings, Korean financial news, and US market news.",
        },
        {
            "area": "Agent design",
            "status": "draft_ready",
            "decision_needed": "Finalize agent roles and debate protocol.",
            "notes": "Current scaffold supports macro, investor views, risk, news, backtest, and final decision reports.",
        },
        {
            "area": "Whipsaw filter",
            "status": "owner_principle_recorded",
            "decision_needed": "Define how real signals are separated from fake moves.",
            "notes": "Start with volume confirmation and multi-timeframe alignment; add regime/noise/ML layers only after paper labels accumulate.",
        },
        {
            "area": "Compute placement",
            "status": "principle_recorded",
            "decision_needed": "Offload heavy analysis to AI/API while Tencent stores requests and results.",
            "notes": "Tencent is the command center and ledger, not the place for heavy Kronos/QuantAgent-style compute.",
        },
        {
            "area": "Paper validation",
            "status": "principle_recorded",
            "decision_needed": "Run several months of paper trading before live brokerage execution.",
            "notes": "Historical backtests are secondary. Daily live-market paper review and error correction are the main path.",
        },
    ]
    return pd.DataFrame(rows)


def local_artifact_status() -> pd.DataFrame:
    paths = [
        ("database", PROJECT_ROOT / "data" / "market.sqlite3"),
        ("daily_reports", PROJECT_ROOT / "reports" / "daily"),
        ("logs", PROJECT_ROOT / "logs"),
        ("backups", PROJECT_ROOT / "backups"),
        ("agent_architecture", PROJECT_ROOT / "docs" / "agent_architecture.md"),
        ("technical_signal_design", PROJECT_ROOT / "docs" / "technical_signal_design.md"),
        ("compute_strategy", PROJECT_ROOT / "docs" / "compute_strategy.md"),
        ("analysis_job_contract", PROJECT_ROOT / "docs" / "analysis_job_contract.md"),
        ("paper_trading_validation", PROJECT_ROOT / "docs" / "paper_trading_validation.md"),
        ("operations_runbook", PROJECT_ROOT / "docs" / "operations_runbook.md"),
    ]
    rows = []
    for name, path in paths:
        exists = path.exists()
        if path.is_dir():
            count = len(list(path.glob("*")))
            size = None
        elif path.is_file():
            count = None
            size = path.stat().st_size
        else:
            count = None
            size = None
        rows.append(
            {
                "artifact": name,
                "path": str(path),
                "exists": exists,
                "items": count,
                "size_bytes": size,
            }
        )
    return pd.DataFrame(rows)


def latest_daily_reports(limit: int = 5) -> pd.DataFrame:
    report_dir = PROJECT_ROOT / "reports" / "daily"
    if not report_dir.exists():
        return pd.DataFrame(columns=["name", "path", "modified_at", "size_bytes"])
    files = sorted(report_dir.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True)[:limit]
    return pd.DataFrame(
        [
            {
                "name": path.name,
                "path": str(path),
                "modified_at": pd.to_datetime(path.stat().st_mtime, unit="s").isoformat(),
                "size_bytes": path.stat().st_size,
            }
            for path in files
        ]
    )
