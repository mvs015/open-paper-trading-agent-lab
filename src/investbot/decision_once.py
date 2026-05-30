from __future__ import annotations

from .decision import generate_decision_report, save_markdown_report


def main() -> None:
    report = generate_decision_report()
    path = save_markdown_report(report)
    print(
        {
            "id": report["id"],
            "regime": report["regime"],
            "action": report["action"],
            "confidence": report["confidence"],
            "summary": report["summary"],
            "markdown_report": str(path),
        }
    )


if __name__ == "__main__":
    main()
