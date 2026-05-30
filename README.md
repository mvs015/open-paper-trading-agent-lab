# Open Paper Trading Agent Lab

Open Paper Trading Agent Lab is a lightweight research dashboard for testing
AI-assisted market analysis, broker mock APIs, paper orders, risk checks, and
whipsaw-focused trading reviews on low-cost infrastructure.

The project is intentionally **paper/mock-first**. It is not financial advice,
does not guarantee investment performance, and should not be connected to live
orders without independent review and explicit operator approval.

## What It Does

- Collects market data for US equities, Korean equities, and macro indicators.
- Stores prices, indicators, paper orders, and strategy signals in SQLite.
- Provides a Streamlit dashboard for market state, risk, decisions, and paper
  portfolio review.
- Supports DeepSeek-compatible LLM review for daily decision reports.
- Supports Korea Investment Securities mock API checks for domestic and
  overseas quotes/orders where the account has permission.
- Falls back to internal paper orders when broker mock orders are unavailable.
- Logs technical signals with a focus on trend confirmation, volume, and
  whipsaw risk.

## Safety Defaults

- `TRADING_MODE=paper` is the default.
- Broker URLs in `.env.example` point to mock/paper endpoints.
- No secrets are committed. Copy `.env.example` to `.env` locally and fill in
  your own test credentials.
- Live trading should remain disabled unless a human operator explicitly
  reviews code, credentials, endpoint URLs, order sizes, and risk controls.

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
PYTHONPATH=src python -m investbot.smoke_test
PYTHONPATH=src streamlit run src/investbot/dashboard.py
```

## Example Paper Order

```bash
PYTHONPATH=src python -m investbot.paper_order \
  --market us \
  --symbol NVDA \
  --side buy \
  --quantity 1 \
  --price 100 \
  --memo example
```

## Project Goals

This repository is meant to help solo developers and small open-source teams
experiment with AI-assisted trading workflows safely:

- Broker API integration without live orders.
- Evidence-based agent reviews.
- Risk and whipsaw logging.
- Paper-trading validation before production use.
- Low-spec deployment patterns for small VPS instances.

## Not Included

- No live brokerage credentials.
- No live order automation.
- No paid market data subscription.
- No guarantee that broker mock endpoints are available for every account.

## License

MIT.
