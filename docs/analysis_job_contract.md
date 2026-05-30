# Analysis Job Contract

This contract defines how the system should request heavy analysis from
external AI/API services while keeping Tencent as the orchestrator.

## Job Table Concept

`analysis_jobs`

- `id`: job id
- `created_at`: job creation time
- `engine`: requested engine type
- `symbol`: target symbol if applicable
- `market`: market or asset class
- `task`: forecast, chart_pattern, news_summary, macro_review, agent_debate
- `status`: pending, running, completed, failed
- `request_payload`: structured JSON request
- `error`: failure detail

## Result Table Concept

`analysis_results`

- `id`: result id
- `job_id`: linked job id
- `created_at`: result time
- `engine`: engine type
- `symbol`: target symbol if applicable
- `direction`: bullish, bearish, neutral, mixed
- `confidence`: numeric confidence
- `whipsaw_risk`: low, medium, high, unknown
- `time_horizon`: intraday, swing, position, macro
- `summary`: short owner-facing summary
- `result_payload`: structured JSON result

## Engine Types

- `kronos_like`: time-series price/volatility forecast
- `chart_pattern`: visual or numeric chart pattern analysis
- `technical_signal`: RSI/MACD/ATR/trend/volume analysis
- `macro_review`: macro/rates/FX/commodities/policy analysis
- `news_event`: news summarization and event risk extraction
- `agent_debate`: multi-agent synthesis

## Required Output Fields

Every analysis result should include:

- Direction
- Confidence
- Whipsaw risk
- Key evidence
- Conflicting evidence
- Invalidation condition
- Rationale

## Safety

- External analysis results are evidence, not orders.
- No external engine may place live trades directly.
- The Final Decision Agent and owner approval gate remain above all engines.

