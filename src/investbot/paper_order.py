import argparse

from .portfolio import PaperOrder, submit_paper_order


def main() -> None:
    parser = argparse.ArgumentParser(description="Submit a paper trading order.")
    parser.add_argument("--market", required=True)
    parser.add_argument("--symbol", required=True)
    parser.add_argument("--side", required=True, choices=["buy", "sell"])
    parser.add_argument("--quantity", required=True, type=float)
    parser.add_argument("--price", required=True, type=float)
    parser.add_argument("--memo", default="")
    args = parser.parse_args()
    print(submit_paper_order(PaperOrder(**vars(args))))


if __name__ == "__main__":
    main()
