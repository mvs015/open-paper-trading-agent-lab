from __future__ import annotations

import pandas as pd

from .data import ensure_db


def data_quality_report() -> pd.DataFrame:
    conn = ensure_db()
    prices = pd.read_sql_query(
        """
        SELECT source, symbol, COUNT(*) AS rows, MIN(date) AS first_date, MAX(date) AS last_date,
               SUM(CASE WHEN close IS NULL OR close <= 0 THEN 1 ELSE 0 END) AS bad_close_rows
        FROM prices
        GROUP BY source, symbol
        ORDER BY source, symbol
        """,
        conn,
    )
    indicators = pd.read_sql_query(
        """
        SELECT source, symbol, COUNT(*) AS rows, MIN(date) AS first_date, MAX(date) AS last_date,
               SUM(CASE WHEN value IS NULL THEN 1 ELSE 0 END) AS bad_value_rows
        FROM indicators
        GROUP BY source, symbol
        ORDER BY source, symbol
        """,
        conn,
    )
    conn.close()
    prices["table"] = "prices"
    indicators["table"] = "indicators"
    prices = prices.rename(columns={"bad_close_rows": "bad_rows"})
    indicators = indicators.rename(columns={"bad_value_rows": "bad_rows"})
    return pd.concat([prices, indicators], ignore_index=True, sort=False).fillna(0)
