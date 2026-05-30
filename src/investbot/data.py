from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta
from io import StringIO
from pathlib import Path

import pandas as pd
import requests
import yfinance as yf
from pandas_datareader import data as pdr
from pykrx import stock

from .config import DB_PATH, settings


@dataclass(frozen=True)
class MarketRequest:
    us_symbols: tuple[str, ...] = ("SPY", "QQQ", "GLD", "TLT")
    kr_symbols: tuple[str, ...] = ("005930", "000660")
    fred_symbols: tuple[str, ...] = ("DGS10", "DFF", "VIXCLS")
    days: int = 180


def ensure_db(path: Path = DB_PATH) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS prices (
            source TEXT NOT NULL,
            symbol TEXT NOT NULL,
            date TEXT NOT NULL,
            open REAL,
            high REAL,
            low REAL,
            close REAL,
            volume REAL,
            PRIMARY KEY (source, symbol, date)
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS indicators (
            source TEXT NOT NULL,
            symbol TEXT NOT NULL,
            date TEXT NOT NULL,
            value REAL,
            PRIMARY KEY (source, symbol, date)
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS collection_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            started_at TEXT NOT NULL,
            finished_at TEXT NOT NULL,
            status TEXT NOT NULL,
            details TEXT NOT NULL
        )
        """
    )
    return conn


def upsert_prices(conn: sqlite3.Connection, source: str, symbol: str, frame: pd.DataFrame) -> int:
    if frame.empty:
        return 0
    frame = frame.rename(columns=str.lower).reset_index()
    date_col = "date" if "date" in frame.columns else frame.columns[0]
    rows = []
    for _, row in frame.iterrows():
        rows.append(
            (
                source,
                symbol,
                pd.to_datetime(row[date_col]).date().isoformat(),
                float(row.get("open", 0) or 0),
                float(row.get("high", 0) or 0),
                float(row.get("low", 0) or 0),
                float(row.get("close", 0) or 0),
                float(row.get("volume", 0) or 0),
            )
        )
    conn.executemany(
        """
        INSERT OR REPLACE INTO prices(source, symbol, date, open, high, low, close, volume)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        rows,
    )
    return len(rows)


def upsert_indicator(conn: sqlite3.Connection, symbol: str, frame: pd.DataFrame) -> int:
    if frame.empty:
        return 0
    series = frame[symbol].dropna() if symbol in frame else frame.iloc[:, 0].dropna()
    rows = [("fred", symbol, pd.to_datetime(idx).date().isoformat(), float(value)) for idx, value in series.items()]
    conn.executemany(
        """
        INSERT OR REPLACE INTO indicators(source, symbol, date, value)
        VALUES (?, ?, ?, ?)
        """,
        rows,
    )
    return len(rows)


def read_stooq(symbol: str, start: date, end: date) -> pd.DataFrame:
    if not settings.stooq_api_key:
        return pd.DataFrame()
    params = {
        "s": f"{symbol.lower()}.us",
        "i": "d",
        "d1": start.strftime("%Y%m%d"),
        "d2": end.strftime("%Y%m%d"),
        "apikey": settings.stooq_api_key,
    }
    response = requests.get("https://stooq.com/q/d/l/", params=params, timeout=20)
    response.raise_for_status()
    if not response.text.lstrip().startswith("Date,"):
        return pd.DataFrame()
    frame = pd.read_csv(StringIO(response.text), parse_dates=["Date"])
    return frame.set_index("Date")


def read_alpha_vantage(symbol: str, start: date, end: date) -> pd.DataFrame:
    if not settings.alpha_vantage_api_key:
        return pd.DataFrame()
    params = {
        "function": "TIME_SERIES_DAILY",
        "symbol": symbol,
        "outputsize": "compact",
        "apikey": settings.alpha_vantage_api_key,
        "datatype": "csv",
    }
    response = requests.get("https://www.alphavantage.co/query", params=params, timeout=20)
    response.raise_for_status()
    if not response.text.lstrip().startswith("timestamp,"):
        return pd.DataFrame()
    frame = pd.read_csv(StringIO(response.text), parse_dates=["timestamp"])
    frame = frame.rename(
        columns={
            "timestamp": "Date",
            "open": "Open",
            "high": "High",
            "low": "Low",
            "close": "Close",
            "volume": "Volume",
        }
    )
    frame = frame[(frame["Date"].dt.date >= start) & (frame["Date"].dt.date <= end)]
    return frame.set_index("Date").sort_index()


def normalize_krx(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty:
        return frame
    normalized = frame.iloc[:, :5].copy()
    normalized.columns = ["open", "high", "low", "close", "volume"]
    return normalized


def collect_market_data(req: MarketRequest = MarketRequest()) -> dict[str, int]:
    started_at = pd.Timestamp.utcnow().isoformat()
    start = date.today() - timedelta(days=req.days)
    end = date.today()
    conn = ensure_db()
    counts: dict[str, int] = {}
    status = "success"

    try:
        for symbol in req.us_symbols:
            frame = pd.DataFrame()
            try:
                frame = yf.download(symbol, start=start.isoformat(), end=end.isoformat(), auto_adjust=False, progress=False)
                if isinstance(frame.columns, pd.MultiIndex):
                    frame.columns = frame.columns.get_level_values(0)
            except Exception as exc:
                counts[f"us:{symbol}:yfinance_error"] = 0
                status = "partial"
                print(f"warning: yfinance failed for {symbol}: {exc}")
            if frame.empty:
                try:
                    frame = read_stooq(symbol, start, end)
                except Exception as exc:
                    counts[f"us:{symbol}:stooq_error"] = 0
                    status = "partial"
                    print(f"warning: stooq failed for {symbol}: {exc}")
            if frame.empty:
                try:
                    frame = read_alpha_vantage(symbol, start, end)
                except Exception as exc:
                    counts[f"us:{symbol}:alpha_vantage_error"] = 0
                    status = "partial"
                    print(f"warning: alpha vantage failed for {symbol}: {exc}")
            counts[f"us:{symbol}"] = upsert_prices(conn, "us", symbol, frame)

        for symbol in req.kr_symbols:
            try:
                frame = stock.get_market_ohlcv_by_date(start.strftime("%Y%m%d"), end.strftime("%Y%m%d"), symbol)
                counts[f"kr:{symbol}"] = upsert_prices(conn, "kr", symbol, normalize_krx(frame))
            except Exception as exc:
                counts[f"kr:{symbol}:error"] = 0
                status = "partial"
                print(f"warning: pykrx failed for {symbol}: {exc}")

        for symbol in req.fred_symbols:
            try:
                frame = pdr.DataReader(symbol, "fred", start, end)
                counts[f"fred:{symbol}"] = upsert_indicator(conn, symbol, frame)
            except Exception as exc:
                counts[f"fred:{symbol}:error"] = 0
                status = "partial"
                print(f"warning: fred failed for {symbol}: {exc}")
    except Exception:
        status = "failed"
        raise
    finally:
        finished_at = pd.Timestamp.utcnow().isoformat()
        conn.execute(
            """
            INSERT INTO collection_runs(started_at, finished_at, status, details)
            VALUES (?, ?, ?, ?)
            """,
            (started_at, finished_at, status, str(counts)),
        )
        conn.commit()
        conn.close()
    return counts


def latest_summary(limit: int = 12) -> tuple[pd.DataFrame, pd.DataFrame]:
    conn = ensure_db()
    prices = pd.read_sql_query(
        """
        SELECT source, symbol, date, close, volume
        FROM prices
        WHERE date IN (SELECT MAX(date) FROM prices p2 WHERE p2.source = prices.source AND p2.symbol = prices.symbol)
        ORDER BY source, symbol
        LIMIT ?
        """,
        conn,
        params=(limit,),
    )
    indicators = pd.read_sql_query(
        """
        SELECT source, symbol, date, value
        FROM indicators
        WHERE date IN (
            SELECT MAX(date) FROM indicators i2
            WHERE i2.source = indicators.source AND i2.symbol = indicators.symbol
        )
        ORDER BY symbol
        LIMIT ?
        """,
        conn,
        params=(limit,),
    )
    conn.close()
    return prices, indicators


def collection_status(limit: int = 20) -> pd.DataFrame:
    conn = ensure_db()
    runs = pd.read_sql_query(
        "SELECT id, started_at, finished_at, status, details FROM collection_runs ORDER BY id DESC LIMIT ?",
        conn,
        params=(limit,),
    )
    conn.close()
    return runs


def price_history(source: str, symbol: str) -> pd.DataFrame:
    conn = ensure_db()
    frame = pd.read_sql_query(
        "SELECT date, open, high, low, close, volume FROM prices WHERE source=? AND symbol=? ORDER BY date",
        conn,
        params=(source, symbol),
        parse_dates=["date"],
    )
    conn.close()
    return frame
