import sqlite3

import pandas as pd
import plotly.express as px
import streamlit as st

from investbot.agents import run_agent_panel
from investbot.backtest import backtest_table
from investbot.config import DB_PATH
from investbot.data import collect_market_data, collection_status, latest_summary
from investbot.decision import generate_decision_report, latest_decision_reports
from investbot.kis import KISConfigurationError, balance_frames, kis_order_history
from investbot.news import latest_news, news_sentiment_summary
from investbot.ops import latest_daily_reports, local_artifact_status, pending_decisions
from investbot.portfolio import portfolio_summary
from investbot.quality import data_quality_report
from investbot.risk import risk_table
from investbot.strategy import strategy_signal_history
from investbot.watchlist import seed_default_watchlist, watchlist

st.set_page_config(page_title="AI Invest Terminal", layout="wide")

st.markdown(
    """
    <style>
    .stApp { background: #070b0f; color: #e6edf3; }
    [data-testid="stHeader"] { background: rgba(7, 11, 15, 0.9); }
    div[data-testid="stMetric"] {
        background: #0d141b;
        border: 1px solid #1f2a36;
        border-radius: 8px;
        padding: 12px;
    }
    .fincept-title {
        font-size: 32px;
        font-weight: 800;
        letter-spacing: 0;
        color: #e6fff5;
    }
    .fincept-subtitle { color: #8fb3a5; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="fincept-title">AI Invest Terminal</div>', unsafe_allow_html=True)
st.markdown('<div class="fincept-subtitle">Data + Agents + Portfolio + Paper Trading</div>', unsafe_allow_html=True)

col1, _ = st.columns([1, 3])
with col1:
    if st.button("Collect latest data", use_container_width=True):
        with st.spinner("Collecting market data..."):
            st.write(collect_market_data())

prices, indicators = latest_summary()
positions, orders = portfolio_summary()
seed_default_watchlist()

market_count = len(prices)
indicator_count = len(indicators)
position_count = len(positions)
m1, m2, m3, m4 = st.columns(4)
m1.metric("Market Snapshots", market_count)
m2.metric("Macro Indicators", indicator_count)
m3.metric("Paper Positions", position_count)
m4.metric("Mode", "PAPER")

tabs = st.tabs(["Overview", "Decision", "Agent Council", "Markets", "News", "Risk", "Backtest", "Portfolio", "Data Ops"])

with tabs[0]:
    st.subheader("Latest Market Snapshot")
    st.dataframe(prices, use_container_width=True)
    st.subheader("Latest Macro Indicators")
    st.dataframe(indicators, use_container_width=True)

with tabs[1]:
    st.subheader("Daily Decision Report")
    if st.button("Generate decision report", use_container_width=True):
        from investbot.decision import save_markdown_report

        report = generate_decision_report()
        path = save_markdown_report(report)
        st.success(f"{report['summary']} Saved: {path}")
    st.dataframe(latest_decision_reports(), use_container_width=True)

with tabs[2]:
    st.subheader("Investor Agent Council")
    views = run_agent_panel(prices, indicators)
    for view in views:
        with st.container(border=True):
            c1, c2, c3 = st.columns([1, 1, 4])
            c1.metric(view.agent, view.stance)
            c2.metric("Confidence", f"{view.confidence:.0%}")
            c3.write(view.rationale)

with tabs[3]:
    conn = sqlite3.connect(DB_PATH)
    symbols = pd.read_sql_query("SELECT DISTINCT source || ':' || symbol AS item FROM prices ORDER BY item", conn)["item"].tolist()
    selected = st.selectbox("Chart", symbols) if symbols else None
    if selected:
        source, symbol = selected.split(":", 1)
        frame = pd.read_sql_query(
            "SELECT date, close FROM prices WHERE source=? AND symbol=? ORDER BY date",
            conn,
            params=(source, symbol),
        )
        st.plotly_chart(px.line(frame, x="date", y="close", title=selected), use_container_width=True)
    conn.close()

with tabs[4]:
    st.subheader("News Sentiment")
    st.dataframe(news_sentiment_summary(), use_container_width=True)
    st.subheader("Latest News")
    st.dataframe(latest_news(), use_container_width=True)

with tabs[5]:
    st.subheader("Risk Monitor")
    risk = risk_table()
    st.dataframe(risk, use_container_width=True)

with tabs[6]:
    st.subheader("Moving Average Baseline")
    st.dataframe(backtest_table(), use_container_width=True)

with tabs[7]:
    st.subheader("Paper Portfolio")
    st.dataframe(positions, use_container_width=True)
    st.subheader("Recent Paper Orders")
    st.dataframe(orders, use_container_width=True)
    st.subheader("Strategy Signals")
    st.dataframe(strategy_signal_history(), use_container_width=True)
    st.subheader("KIS Mock Account")
    try:
        kis_positions, kis_summary, kis_meta = balance_frames()
        st.caption(f"{kis_meta.get('msg1')} ({kis_meta.get('msg_cd')})")
        c1, c2 = st.columns(2)
        with c1:
            st.write("Positions")
            st.dataframe(kis_positions, use_container_width=True)
        with c2:
            st.write("Summary")
            st.dataframe(kis_summary, use_container_width=True)
        st.write("Mock Order Log")
        st.dataframe(kis_order_history(), use_container_width=True)
    except KISConfigurationError as exc:
        st.info(f"KIS mock account is not configured: {exc}")
    except Exception as exc:
        st.warning(f"KIS mock account check failed: {exc}")

with tabs[8]:
    st.subheader("Watchlist")
    st.dataframe(watchlist(active_only=False), use_container_width=True)
    st.subheader("Connector Status")
    st.dataframe(
        pd.DataFrame(
            [
                {"connector": "kr_equities", "status": "active", "detail": "pykrx"},
                {"connector": "fred", "status": "active", "detail": "pandas-datareader"},
                {
                    "connector": "us_equities",
                    "status": "needs_key_or_cooldown",
                    "detail": "Yahoo first, then STOOQ_API_KEY, then ALPHA_VANTAGE_API_KEY",
                },
                {"connector": "broker", "status": "paper_only", "detail": "live trading disabled"},
            ]
        ),
        use_container_width=True,
    )
    st.subheader("Pending Decisions")
    st.dataframe(pending_decisions(), use_container_width=True)
    st.subheader("Generated Reports")
    st.dataframe(latest_daily_reports(), use_container_width=True)
    st.subheader("Artifacts")
    st.dataframe(local_artifact_status(), use_container_width=True)
    st.subheader("Collection Runs")
    st.dataframe(collection_status(), use_container_width=True)
    st.subheader("Data Quality")
    st.dataframe(data_quality_report(), use_container_width=True)
