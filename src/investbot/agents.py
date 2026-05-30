from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class MarketView:
    agent: str
    stance: str
    confidence: float
    rationale: str


class InvestorAgent:
    name = "Base"
    style = "General"

    def evaluate(self, prices: pd.DataFrame, indicators: pd.DataFrame) -> MarketView:
        raise NotImplementedError


def _latest_indicator(indicators: pd.DataFrame, symbol: str) -> float | None:
    if indicators.empty:
        return None
    row = indicators[indicators["symbol"] == symbol]
    if row.empty:
        return None
    return float(row.iloc[-1]["value"])


class MacroRiskAgent(InvestorAgent):
    name = "Macro"
    style = "Rates and regime"

    def evaluate(self, prices: pd.DataFrame, indicators: pd.DataFrame) -> MarketView:
        dgs10 = _latest_indicator(indicators, "DGS10")
        if dgs10 is None:
            return MarketView(self.name, "neutral", 0.45, "No 10Y yield data is available yet.")
        if dgs10 >= 4.5:
            return MarketView(self.name, "risk_off", 0.70, f"US 10Y yield is elevated at {dgs10:.2f}%.")
        if dgs10 <= 3.5:
            return MarketView(self.name, "risk_on", 0.62, f"US 10Y yield is supportive at {dgs10:.2f}%.")
        return MarketView(self.name, "neutral", 0.55, f"US 10Y yield is mid-range at {dgs10:.2f}%.")


class BuffettAgent(InvestorAgent):
    name = "Buffett"
    style = "Quality and patience"

    def evaluate(self, prices: pd.DataFrame, indicators: pd.DataFrame) -> MarketView:
        if prices.empty:
            return MarketView(self.name, "neutral", 0.40, "No price data yet; preserve capital and wait.")
        return MarketView(
            self.name,
            "neutral",
            0.58,
            "Prefer durable businesses and avoid leverage until fundamentals are modeled.",
        )


class GrahamAgent(InvestorAgent):
    name = "Graham"
    style = "Margin of safety"

    def evaluate(self, prices: pd.DataFrame, indicators: pd.DataFrame) -> MarketView:
        return MarketView(
            self.name,
            "neutral",
            0.56,
            "Require valuation data before buying; paper mode only until margin-of-safety checks exist.",
        )


class LynchAgent(InvestorAgent):
    name = "Lynch"
    style = "Growth at reasonable price"

    def evaluate(self, prices: pd.DataFrame, indicators: pd.DataFrame) -> MarketView:
        kr_rows = prices[prices["source"] == "kr"] if not prices.empty else pd.DataFrame()
        if not kr_rows.empty:
            symbols = ", ".join(kr_rows["symbol"].astype(str).tolist())
            return MarketView(self.name, "watchlist", 0.60, f"Start with understandable local names: {symbols}.")
        return MarketView(self.name, "neutral", 0.45, "No local equity snapshot yet.")


def run_agent_panel(prices: pd.DataFrame, indicators: pd.DataFrame) -> list[MarketView]:
    agents: list[InvestorAgent] = [MacroRiskAgent(), BuffettAgent(), GrahamAgent(), LynchAgent()]
    return [agent.evaluate(prices, indicators) for agent in agents]


class RuleBasedAnalyst:
    def evaluate(self, risk_on_score: float) -> MarketView:
        if risk_on_score > 0.65:
            return MarketView("Rules", "risk_on", risk_on_score, "Risk assets have positive momentum in the current rule set.")
        if risk_on_score < 0.35:
            return MarketView("Rules", "risk_off", 1 - risk_on_score, "Defensive posture is preferred by the current rule set.")
        return MarketView("Rules", "neutral", 0.5, "Signals are mixed; keep position sizes conservative.")
