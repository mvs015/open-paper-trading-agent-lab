from __future__ import annotations

from .kis import domestic_balance, parse_account


def main() -> None:
    account = parse_account()
    result = domestic_balance()
    print(
        {
            "account": f"{account.cano[:2]}******",
            "product_code": account.product_code,
            "rt_cd": result.get("rt_cd"),
            "msg_cd": result.get("msg_cd"),
            "msg1": result.get("msg1"),
            "positions": len(result.get("output1", []) or []),
            "summary_rows": len(result.get("output2", []) or []),
        }
    )


if __name__ == "__main__":
    main()

