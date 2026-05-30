from __future__ import annotations

from .strategy import run_strategy_once


def main() -> None:
    for row in run_strategy_once():
        print(row)


if __name__ == "__main__":
    main()

