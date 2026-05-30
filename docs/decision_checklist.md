# AI And API Decision Checklist

Use this when choosing the final AI model, market data APIs, news sources, and brokerage API.

## AI Model

Questions to decide:
- Hosted cloud model, local model, or hybrid?
- Which heavy analysis should be offloaded instead of running on Tencent?
- Korean and English financial reasoning quality?
- Tool calling and structured output quality?
- Cost per daily run and cost per deep research run?
- Latency for dashboard use?
- Privacy and API key handling?

Decision criteria:
- Strong macro and market reasoning
- Reliable structured JSON output
- Good Korean explanation quality for owner reports
- Supports multi-agent style workflows
- Cost can stay predictable during daily automation
- Can accept structured data or chart images and return auditable results

## Market Data APIs

Questions to decide:
- Which source is the primary US stock/ETF feed?
- Do we need paid data for reliability?
- Which source will cover fundamentals, earnings, and financial statements?
- Which source will cover commodities, FX, yields, and macro?

Current state:
- Korean equity data works through pykrx.
- FRED macro data works through pandas-datareader.
- Yahoo can be rate-limited on the Tencent server.
- Stooq and Alpha Vantage fallback hooks exist, but keys are not configured.

## News Sources

Questions to decide:
- Which sources are legally and technically acceptable?
- Broker HTS news, RSS/API feeds, filings, Korean financial news, and US market news should be compared.
- Bloomberg-like coverage may require a licensed feed, not scraping.
- Should news be used only for analysis, or also for alert triggers?

Decision criteria:
- Timeliness
- Reliability
- Legal/terms risk
- Coverage of Korea, US, macro, commodities, and company events
- Low false-positive rate

## Broker API

Questions to decide:
- Which broker will be used first?
- Paper mode workflow?
- Required account permissions?
- Order types needed: market, limit, stop, cancel, modify?
- Safety limits: max order size, daily loss, max exposure, manual approval gate.

Hard rules:
- No live order execution until owner explicitly approves.
- Keep paper mode as the default.
- Every order decision must be logged with agent rationale.
- Run several months of paper trading before live execution.
- Daily post-market error review is part of validation.

## Agent Debate Protocol

Questions to decide:
- Which agents can veto a trade?
- Does the risk manager always have veto power?
- When does the final decision agent ask the owner instead of acting?
- How are post-market mistakes recorded and fed into the next day?

## Compute Placement

Current decision:
- Tencent is the command center and ledger.
- Heavy time-series forecasting, chart interpretation, and agent debate should be offloaded to AI/API or larger compute.
- PC is for dashboard display and owner review.

## Validation

Current decision:
- Historical backtests are secondary.
- Real-time paper trading and daily error review are the main validation path.
- If Oracle capacity becomes available, heavier compute can move there later.
