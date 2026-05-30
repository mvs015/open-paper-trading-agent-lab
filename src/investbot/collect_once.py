from .data import MarketRequest, collect_market_data
from .watchlist import seed_default_watchlist, watchlist_symbols


if __name__ == "__main__":
    seed_default_watchlist()
    counts = collect_market_data(
        MarketRequest(
            us_symbols=watchlist_symbols("us"),
            kr_symbols=watchlist_symbols("kr"),
        )
    )
    print(counts)
