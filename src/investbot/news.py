from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import quote_plus

import feedparser
import pandas as pd

from .config import DB_PATH


DEFAULT_NEWS_QUERIES = (
    "Samsung Electronics stock",
    "SK hynix stock",
    "Federal Reserve interest rates",
    "US Treasury yields stock market",
    "Korea semiconductor exports",
)

POSITIVE_WORDS = {
    "beat",
    "growth",
    "surge",
    "gain",
    "record",
    "upgrade",
    "strong",
    "rebound",
    "profit",
    "optimistic",
}
NEGATIVE_WORDS = {
    "miss",
    "fall",
    "drop",
    "risk",
    "cut",
    "weak",
    "loss",
    "warning",
    "probe",
    "tariff",
    "inflation",
}


@dataclass(frozen=True)
class NewsItem:
    source: str
    title: str
    link: str
    published_at: str
    summary: str
    query: str
    sentiment_score: int


def ensure_news_db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS news_items (
            link TEXT PRIMARY KEY,
            source TEXT NOT NULL,
            title TEXT NOT NULL,
            published_at TEXT NOT NULL,
            summary TEXT NOT NULL,
            query TEXT NOT NULL,
            sentiment_score INTEGER NOT NULL,
            collected_at TEXT NOT NULL
        )
        """
    )
    return conn


def score_text(text: str) -> int:
    words = {part.strip(".,:;!?()[]{}\"'").lower() for part in text.split()}
    return len(words & POSITIVE_WORDS) - len(words & NEGATIVE_WORDS)


def google_news_rss_url(query: str) -> str:
    return f"https://news.google.com/rss/search?q={quote_plus(query)}&hl=en-US&gl=US&ceid=US:en"


def parse_feed(query: str, limit: int = 20) -> list[NewsItem]:
    feed = feedparser.parse(google_news_rss_url(query))
    rows: list[NewsItem] = []
    for entry in feed.entries[:limit]:
        title = getattr(entry, "title", "")
        summary = getattr(entry, "summary", "")
        link = getattr(entry, "link", "")
        published_at = getattr(entry, "published", "") or getattr(entry, "updated", "")
        source = getattr(getattr(entry, "source", None), "title", "Google News")
        rows.append(
            NewsItem(
                source=source,
                title=title,
                link=link,
                published_at=published_at,
                summary=summary,
                query=query,
                sentiment_score=score_text(f"{title} {summary}"),
            )
        )
    return rows


def collect_news(queries: tuple[str, ...] = DEFAULT_NEWS_QUERIES) -> dict[str, int]:
    conn = ensure_news_db()
    collected_at = datetime.now(timezone.utc).isoformat()
    counts: dict[str, int] = {}
    for query in queries:
        items = parse_feed(query)
        counts[query] = len(items)
        conn.executemany(
            """
            INSERT OR REPLACE INTO news_items(
                link, source, title, published_at, summary, query, sentiment_score, collected_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    item.link,
                    item.source,
                    item.title,
                    item.published_at,
                    item.summary,
                    item.query,
                    item.sentiment_score,
                    collected_at,
                )
                for item in items
                if item.link
            ],
        )
    conn.commit()
    conn.close()
    return counts


def latest_news(limit: int = 50) -> pd.DataFrame:
    conn = ensure_news_db()
    frame = pd.read_sql_query(
        """
        SELECT query, source, title, published_at, sentiment_score, link
        FROM news_items
        ORDER BY collected_at DESC, published_at DESC
        LIMIT ?
        """,
        conn,
        params=(limit,),
    )
    conn.close()
    return frame


def news_sentiment_summary() -> pd.DataFrame:
    conn = ensure_news_db()
    frame = pd.read_sql_query(
        """
        SELECT query, COUNT(*) AS items, AVG(sentiment_score) AS avg_sentiment,
               SUM(CASE WHEN sentiment_score > 0 THEN 1 ELSE 0 END) AS positive_items,
               SUM(CASE WHEN sentiment_score < 0 THEN 1 ELSE 0 END) AS negative_items
        FROM news_items
        GROUP BY query
        ORDER BY query
        """,
        conn,
    )
    conn.close()
    return frame
