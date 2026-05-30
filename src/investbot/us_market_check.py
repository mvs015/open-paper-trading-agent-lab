from __future__ import annotations

import argparse
import json
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from .kis import overseas_option_quote, overseas_quote, overseas_stock_order
from .portfolio import PaperOrder, submit_paper_order


@dataclass(frozen=True)
class USQuote:
    symbol: str
    exchange: str
    price: float
    raw: dict[str, Any]


def _extract_price(payload: dict[str, Any]) -> float:
    output = payload.get("output", {}) or {}
    for key in ("last", "tvol", "base", "pvol", "stck_prpr", "ovrs_nmix_prpr"):
        value = output.get(key)
        if value not in (None, ""):
            try:
                parsed = float(str(value).replace(",", ""))
                if parsed > 0:
                    return parsed
            except ValueError:
                continue
    numeric = []
    for value in output.values():
        try:
            parsed = float(str(value).replace(",", ""))
            if parsed > 0:
                numeric.append(parsed)
        except (TypeError, ValueError):
            pass
    return numeric[0] if numeric else 0.0


def quote_us_symbols(symbols: list[str]) -> list[USQuote]:
    quotes = []
    exchange_map = {"SPY": "AMS"}
    for symbol in symbols:
        symbol = symbol.upper()
        exchange = exchange_map.get(symbol, "NAS")
        try:
            payload = overseas_quote(symbol, exchange)
        except Exception as exc:
            payload = {"rt_cd": "error", "msg1": str(exc), "output": {}}
        quotes.append(USQuote(symbol=symbol, exchange=exchange, price=_extract_price(payload), raw=payload))
        time.sleep(1.2)
    return quotes


def try_mock_order(symbol: str, price: float) -> dict[str, Any]:
    if price <= 0:
        return {
            "mode": "skipped",
            "ok": False,
            "reason": "quote price was unavailable, so no mock or paper order was created",
            "symbol": symbol.upper(),
        }
    limit_price = round(price * 0.995, 2)
    fallback_order = PaperOrder(
        market="us",
        symbol=symbol.upper(),
        side="buy",
        quantity=1,
        price=limit_price,
        memo="us-market-check fallback because KIS mock overseas order is unavailable",
    )
    try:
        result = overseas_stock_order(symbol, "buy", 1, limit_price, "NASD", "00")
        if result.get("rt_cd") == "0":
            return {"mode": "kis_mock", "ok": True, "response": result}
        fallback = submit_paper_order(fallback_order)
        return {"mode": "internal_paper_fallback", "ok": False, "response": result, "paper_order": fallback}
    except Exception as exc:
        fallback = submit_paper_order(fallback_order)
        return {"mode": "internal_paper_fallback", "ok": False, "error": str(exc), "paper_order": fallback}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--symbols", default="NVDA,AAPL,MSFT,QQQ,SPY")
    parser.add_argument("--order-symbol", default="NVDA")
    parser.add_argument("--option-series", default="")
    args = parser.parse_args()

    symbols = [item.strip().upper() for item in args.symbols.split(",") if item.strip()]
    quotes = quote_us_symbols(symbols)
    selected = next((quote for quote in quotes if quote.symbol == args.order_symbol.upper()), quotes[0])
    order_result = try_mock_order(selected.symbol, selected.price)
    option_result = None
    if args.option_series:
        try:
            option_result = overseas_option_quote(args.option_series)
        except Exception as exc:
            option_result = {"ok": False, "error": str(exc), "note": "KIS option quote needs a valid overseas option series code."}

    print(
        json.dumps(
            {
                "checked_at": datetime.now(timezone.utc).isoformat(),
                "quotes": [{"symbol": q.symbol, "exchange": q.exchange, "price": q.price, "rt_cd": q.raw.get("rt_cd"), "msg1": q.raw.get("msg1")} for q in quotes],
                "mock_order_test": order_result,
                "option_quote_test": option_result,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
