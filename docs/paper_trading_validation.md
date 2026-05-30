# Paper Trading Validation Plan

Historical backtests are only a rough reference. The real validation path is
multi-month paper trading with daily review, error analysis, and iterative
improvement.

## Principle

The system should prove itself in live market conditions before any live
brokerage execution.

## Why Historical Backtests Are Limited

- Market microstructure changes.
- News and options flow are hard to reconstruct perfectly.
- Slippage, latency, liquidity, and intraday whipsaws are simplified away.
- Backtests can overfit rules that fail in real time.
- The real question is not only return, but whether the system explains its
  mistakes and improves.

## Paper Trading Loop

1. Pre-market or morning regime check.
2. Generate watchlist and candidate signals.
3. Record proposed paper trades with rationale.
4. Track intraday or daily outcome.
5. After market close, compare expectation versus reality.
6. Label errors:
   - false breakout
   - late entry
   - early exit
   - ignored macro risk
   - ignored sector divergence
   - news misread
   - risk sizing issue
   - data/API issue
7. Update rules, prompts, filters, or data requirements.
8. Repeat for several months before live execution.

## Required Paper Trade Fields

- Symbol
- Market
- Direction
- Proposed entry
- Proposed stop/invalidation
- Proposed target or review condition
- Position size
- Agent rationale
- Whipsaw risk
- Confidence
- Outcome
- Error label
- Post-market review note

## Infrastructure Note

Tencent Lighthouse remains the lightweight command center for now. If Oracle
capacity becomes available, heavier compute or parallel analysis services can
be migrated later without changing the core workflow.

## Live Trading Gate

Live trading is blocked until:

- Several months of paper trading are reviewed.
- The owner approves broker API integration.
- Safety limits are implemented.
- Daily/weekly loss limits are implemented.
- Every order can be traced back to a decision report and agent rationale.

