from .data import MarketRequest, collect_market_data, latest_summary


if __name__ == "__main__":
    counts = collect_market_data(
        MarketRequest(
            us_symbols=("SPY",),
            kr_symbols=("005930",),
            fred_symbols=("DGS10",),
            days=45,
        )
    )
    print("collection_counts=", counts)
    prices, indicators = latest_summary()
    print("latest_prices")
    print(prices.to_string(index=False))
    print("latest_indicators")
    print(indicators.to_string(index=False))
