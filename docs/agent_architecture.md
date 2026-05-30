# AI Invest Agent Architecture

This document records the owner-approved target decision structure. The system
should not become a simple stock picker. It should decide the market regime
first, then asset class, sector, security, timing, and risk.

The owner principle is that there is no absolute indicator. The real edge in
entry and exit timing is detecting whipsaws: whether a signal is genuine or a
fake move that will reverse quickly.

## Boundaries

- AI model selection must be discussed with the owner before integration.
- External data APIs must be finalized after the AI model and brokerage path are chosen.
- Brokerage API integration must start in paper mode and require owner approval before live trading.
- News sources and scraping policy must be agreed before broad crawling.
- The final system must report to the owner before material execution.

## Decision Flow

1. Market regime: macro, rates, FX, commodities, US policy, liquidity, risk appetite.
2. Asset class: equities, derivatives, commodities, cash, bonds, or hedge.
3. Sector: current winners plus future AI/semiconductor beneficiaries.
4. Security: financials, valuation, news, earnings quality, and competitive position.
5. Timing: trend, momentum, support/resistance, volume, volatility.
6. Risk: position size, drawdown, correlation, event risk, cash buffer.
7. Synthesis: owner-facing recommendation with confidence and risks.
8. Post-market review: agent debate, missed signals, data gaps, next watchlist.

## Validation Principle

Historical backtests are only a rough reference. The real validation path is
multi-month paper trading in live market conditions, followed by daily error
analysis and improvement.

## Whipsaw Principle

- No indicator is authoritative by itself.
- A buy/sell signal must be judged by signal quality, not only signal direction.
- The system must ask whether this is a real breakout/trend continuation or a fake move.
- Trend, momentum, volume, volatility, macro regime, news, and sector context must agree enough before position size increases.
- If signals conflict, the correct answer may be watch, reduce size, or wait.
- Technical analysis should estimate whipsaw risk and invalidation levels.
- Post-market review should record whether a signal was genuine, late, early, or false.

## Proposed Agents

- Macro Allocation Agent
- Current-Cycle Sector Agent
- Future-Theme Sector Agent
- Contrarian/Risk Sector Agent
- Security Analyst Agent
- Technical Timing Agent
- Risk Manager Agent
- Final Decision Agent
- Post-Market Review Agent

## Deferred Decisions

- AI provider/model
- Brokerage API
- News sources
- US market data API
- Korean market data API beyond the current pykrx foundation
