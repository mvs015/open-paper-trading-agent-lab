# Technical Signal And Whipsaw Design

This system should not search for a magic indicator. The technical layer must
judge whether a signal is genuine or likely to be a whipsaw.

## Core Question

Every entry or exit signal must answer:

- Is this a real move or a fake move?
- Is there enough follow-through?
- Is volume confirming the move?
- Is volatility expanding in a useful way or shaking out weak hands?
- Does the macro/sector context agree with the chart?
- What price level invalidates the idea?

## Signal Quality Framework

The Technical Timing Agent should score each candidate signal across:

- Direction: bullish, bearish, neutral
- Strength: weak, moderate, strong
- Whipsaw risk: low, medium, high
- Confirmation: volume, breadth, sector, macro, news
- Invalidation: price level or condition that proves the signal wrong
- Time horizon: intraday, swing, position

## Whipsaw Risk Inputs

Potential inputs:

- Breakout without volume confirmation
- Long upper/lower wick near resistance/support
- Price crosses a moving average but closes back inside the prior range
- RSI/MACD signal against the higher-timeframe trend
- ATR expansion without trend follow-through
- Sector leader diverges from the candidate stock
- Macro regime conflicts with risk-on entry
- News spike without earnings/fundamental support

## Layered Filter Roadmap

Do not search for one perfect filter. Build a layered confirmation system.

### Phase 1: Lightweight Filters

These should come first because they are cheap, explainable, and practical.

- Volume confirmation: breakout signals need volume above a recent average threshold, such as 1.5x the 20-period average.
- Multi-timeframe alignment: lower-timeframe entries should agree with the higher-timeframe trend.
- ATR/range check: avoid entries when normal volatility makes the stop unrealistic.
- Invalidation level: every signal must include the price or condition that proves it wrong.

### Phase 2: Market Regime Filter

Add a choppiness/trend regime layer before activating trend-following entries.

- Choppy/range-bound markets should reduce signal weight or block breakout trades.
- Trending markets can allow more technical signal weight.
- Candidate indicator: Choppiness Index or a simpler trend/range proxy.

### Phase 3: Noise-Reduction Filters

Only after Phase 1 and Phase 2 are stable:

- Kalman-style smoothing for noisy price series.
- Hodrick-Prescott-style trend/cycle separation for research.
- These should create supporting evidence, not direct orders.

### Phase 4: False Signal Model

Only after enough paper trading labels exist:

- Train a false-signal detector using paper trade outcomes.
- Input features can include volume ratio, ATR, trend alignment, choppiness, sector confirmation, macro state, and news state.
- First model should be simple and explainable before using sequence models.

## Agent Responsibilities

### Technical Timing Agent

- Detect trend, momentum, support/resistance, and volatility.
- Estimate whipsaw risk.
- Propose entry/exit/invalidation levels.
- Avoid presenting a simple buy/sell label without quality and risk.

### Risk Manager Agent

- Reduce size when whipsaw risk is high.
- Require stronger confirmation for large positions.
- Prefer paper/watch mode when signal quality is uncertain.

### Final Decision Agent

- Treat technical signals as evidence, not orders.
- Require macro, sector, security, and risk context before final action.
- Report uncertainty clearly to the owner.

## Output Contract

Technical analysis outputs should use this shape:

```json
{
  "symbol": "005930",
  "direction": "bullish",
  "strength": "moderate",
  "whipsaw_risk": "medium",
  "entry_zone": "pending",
  "invalidation_level": "pending",
  "confirmation": ["trend", "sector"],
  "conflicts": ["macro_rates"],
  "rationale": "Trend is constructive but rates and recent volatility argue for smaller size."
}
```
