from __future__ import annotations

from .llm import deepseek_health_check


def main() -> None:
    print(deepseek_health_check())


if __name__ == "__main__":
    main()

