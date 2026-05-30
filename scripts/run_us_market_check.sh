#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
. .venv/bin/activate

PYTHONPATH=src python -m investbot.us_market_check \
  --symbols NVDA,AAPL,MSFT,QQQ,SPY \
  --order-symbol NVDA \
  --option-series '1EAM26 C6500'
