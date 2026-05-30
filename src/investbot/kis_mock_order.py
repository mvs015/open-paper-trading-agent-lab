from __future__ import annotations

import argparse

from .kis import domestic_order, domestic_quote


def main() -> None:
    parser = argparse.ArgumentParser(description="Submit a KIS mock domestic stock order.")
    parser.add_argument("--symbol", default="005930")
    parser.add_argument("--side", choices=["buy", "sell"], default="buy")
    parser.add_argument("--quantity", type=int, default=1)
    parser.add_argument("--price", type=int, default=0)
    parser.add_argument("--order-type", default="00", help="00=limit, 01=market")
    args = parser.parse_args()

    price = args.price
    if price <= 0 and args.order_type == "00":
        quote = domestic_quote(args.symbol)
        output = quote.get("output", {}) or {}
        current = int(str(output.get("stck_prpr", "0")).replace(",", "") or "0")
        if current <= 0:
            raise RuntimeError(f"Could not resolve current price from quote: {quote}")
        price = current

    result = domestic_order(args.symbol, args.side, args.quantity, price, args.order_type)
    print(
        {
            "symbol": args.symbol,
            "side": args.side,
            "quantity": args.quantity,
            "price": price,
            "order_type": args.order_type,
            "rt_cd": result.get("rt_cd"),
            "msg_cd": result.get("msg_cd"),
            "msg1": result.get("msg1"),
        }
    )


if __name__ == "__main__":
    main()
