"""
Financial Market Intelligence dashboard.

Run from the project root:
    streamlit run dashboard/app.py

All numbers on this page come from the PostgreSQL `market_prices` table
(loaded from Kafka by database/load_market_prices.py). The dashboard only
reads from the database; it never writes to it.
"""

import base64
import sys
from datetime import timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Let this file import the project's own packages (config, dashboard)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dashboard import queries  # noqa: E402

DASHBOARD_DIR = Path(__file__).resolve().parent

# Purple-led colours for the stock lines, plus a warm orange taken from the banner
PURPLE = "#6D28D9"
STOCK_COLOURS = ["#6D28D9", "#EC4899", "#F59E0B", "#0EA5E9", "#14B8A6", "#A855F7", "#64748B"]
UP_COLOUR = "#059669"
DOWN_COLOUR = "#DC2626"

st.set_page_config(
    page_title="Financial Market Intelligence",
    page_icon="📈",
    layout="wide",
)


# ---------- Loading data (cached for 5 minutes so the page stays fast) ----------

@st.cache_data(ttl=300)
def load_symbols():
    return queries.get_symbols()


@st.cache_data(ttl=300)
def load_date_range():
    return queries.get_date_range()


@st.cache_data(ttl=300)
def load_latest():
    return queries.get_latest_prices()


@st.cache_data(ttl=300)
def load_history(symbols, start_date, end_date):
    return queries.get_price_history(list(symbols), start_date, end_date)


# ---------- Helpers ----------

def load_css():
    css = (DASHBOARD_DIR / "style.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def banner(last_date):
    image = base64.b64encode((DASHBOARD_DIR / "assets" / "banner.png").read_bytes()).decode()
    st.markdown(
        f"""
        <div class="fmi-banner" style="background-image: url('data:image/png;base64,{image}');">
            <h1>Financial Market Intelligence</h1>
            <p>Prices and trading volume for US-listed stocks, loaded through
            Python ingestion, Kafka and PostgreSQL.</p>
            <span class="fmi-pill">Latest data: {last_date:%d %b %Y}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def section(title, caption=None):
    st.markdown(f'<div class="fmi-section">{title}</div>', unsafe_allow_html=True)
    if caption:
        st.markdown(f'<div class="fmi-caption">{caption}</div>', unsafe_allow_html=True)


def style_chart(fig, height=380):
    fig.update_layout(
        height=height,
        template="plotly_white",
        margin=dict(l=10, r=10, t=10, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=None),
        hovermode="x unified",
        font=dict(color="#1E1B2E"),
    )
    fig.update_xaxes(showgrid=False, title=None)
    fig.update_yaxes(gridcolor="#EEEAF7", title=None)
    return fig


def colour_map(symbols):
    return {s: STOCK_COLOURS[i % len(STOCK_COLOURS)] for i, s in enumerate(symbols)}


def format_volume(value):
    if value >= 1e9:
        return f"{value / 1e9:.2f}B"
    if value >= 1e6:
        return f"{value / 1e6:.1f}M"
    if value >= 1e3:
        return f"{value / 1e3:.0f}K"
    return str(int(value))


# ---------- Page ----------

load_css()

try:
    all_symbols = load_symbols()
    first_date, last_date = load_date_range()
    latest = load_latest()
except Exception as error:  # e.g. the database container is not running
    st.error(
        "Could not connect to PostgreSQL. Make sure the database container is running "
        "(`docker compose up -d`) and that your `.env` file has the database settings."
    )
    st.exception(error)
    st.stop()

if not all_symbols:
    st.warning("The `market_prices` table is empty. Load data with `database/load_market_prices.py` first.")
    st.stop()

colours = colour_map(all_symbols)

# Sidebar filters
with st.sidebar:
    st.markdown("### Filters")
    chosen = st.multiselect("Stocks", all_symbols, default=all_symbols)
    period = st.radio(
        "Time period",
        ["1M", "3M", "6M", "1Y", "3Y", "All"],
        index=3,
        horizontal=True,
    )
    st.caption(f"Data available from {first_date:%d %b %Y} to {last_date:%d %b %Y}.")

period_days = {"1M": 30, "3M": 91, "6M": 182, "1Y": 365, "3Y": 3 * 365}
start_date = first_date if period == "All" else max(first_date, last_date - timedelta(days=period_days[period]))

banner(last_date)

if not chosen:
    st.info("Pick at least one stock in the sidebar.")
    st.stop()

history = load_history(tuple(chosen), start_date, last_date)

# ---- Market overview: one KPI card per stock ----
section(
    "Market overview",
    f"Closing price on {last_date:%d %b %Y} and change from the previous trading day's close.",
)
latest_chosen = latest[latest["symbol"].isin(chosen)].reset_index(drop=True)
cards = st.columns(len(latest_chosen))
for col, row in zip(cards, latest_chosen.itertuples()):
    col.metric(
        label=row.symbol,
        value=f"${row.close:,.2f}",
        delta=f"{row.day_change:+.2f} ({row.day_change_pct:+.2f}%)",
    )

gainers = int((latest_chosen["day_change"] > 0).sum())
losers = int((latest_chosen["day_change"] < 0).sum())
st.caption(
    f"{gainers} of {len(latest_chosen)} selected stocks closed higher than the previous day, "
    f"{losers} closed lower."
)

# ---- Price movement + latest prices table ----
left, right = st.columns([2, 1], gap="large")

with left:
    section("Stock price movement", f"Daily closing prices from {start_date:%d %b %Y}.")
    view = st.radio(
        "Show",
        ["Price ($)", "Growth since start (%)"],
        horizontal=True,
        label_visibility="collapsed",
    )
    chart_data = history.copy()
    if view == "Price ($)":
        y_col = "close"
    else:
        first_close = chart_data.groupby("symbol")["close"].transform("first")
        chart_data["growth"] = (chart_data["close"] / first_close - 1) * 100
        y_col = "growth"
    fig = px.line(chart_data, x="date", y=y_col, color="symbol", color_discrete_map=colours)
    fig.update_traces(line=dict(width=2))
    if y_col == "growth":
        fig.update_yaxes(ticksuffix="%")
        fig.add_hline(y=0, line_color="#C4B5FD", line_dash="dot")
    else:
        fig.update_yaxes(tickprefix="$")
    st.plotly_chart(style_chart(fig), use_container_width=True)

with right:
    section("Latest stock prices", f"Trading day {last_date:%d %b %Y}.")
    table = latest_chosen[["symbol", "close", "day_change_pct", "volume"]].copy()
    table["volume"] = table["volume"].apply(format_volume)
    st.dataframe(
        table,
        hide_index=True,
        use_container_width=True,
        column_config={
            "symbol": "Stock",
            "close": st.column_config.NumberColumn("Close", format="$%.2f"),
            "day_change_pct": st.column_config.NumberColumn("Change", format="%+.2f%%"),
            "volume": "Volume",
        },
    )
    with st.expander("Open, high, low and VWAP"):
        st.dataframe(
            latest_chosen[["symbol", "open", "high", "low", "vwap"]],
            hide_index=True,
            use_container_width=True,
            column_config={
                "symbol": "Stock",
                "open": st.column_config.NumberColumn("Open", format="$%.2f"),
                "high": st.column_config.NumberColumn("High", format="$%.2f"),
                "low": st.column_config.NumberColumn("Low", format="$%.2f"),
                "vwap": st.column_config.NumberColumn("VWAP", format="$%.2f"),
            },
        )

# ---- Trading volume ----
section("Trading volume", "Number of shares traded, added up per week so the trend is easier to see.")
v1, v2 = st.columns([2, 1], gap="large")
with v1:
    weekly = (
        history.set_index("date")
        .groupby("symbol")["volume"]
        .resample("W-FRI")
        .sum()
        .reset_index()
    )
    vol_fig = px.line(weekly, x="date", y="volume", color="symbol", color_discrete_map=colours)
    vol_fig.update_traces(line=dict(width=2))
    st.markdown("**Weekly volume**")
    st.plotly_chart(style_chart(vol_fig, height=320), use_container_width=True)
with v2:
    avg_vol = history.groupby("symbol")["volume"].mean().sort_values(ascending=True)
    avg_fig = go.Figure(go.Bar(
        x=avg_vol.values,
        y=avg_vol.index,
        orientation="h",
        marker_color=[colours[s] for s in avg_vol.index],
        text=[format_volume(v) for v in avg_vol.values],
        textposition="outside",
        hovertemplate="%{y}: %{x:,.0f} shares<extra></extra>",
    ))
    st.markdown("**Average daily volume**")
    style_chart(avg_fig, height=320).update_layout(hovermode="closest")
    avg_fig.update_xaxes(showticklabels=False, range=[0, avg_vol.max() * 1.25])
    st.plotly_chart(avg_fig, use_container_width=True)

# ---- Market trends: period return and volatility per stock ----
section(
    "Market trends",
    f"How each stock did from {start_date:%d %b %Y} to {last_date:%d %b %Y}. "
    "Volatility is how much the price swings day to day (annualised standard deviation of daily returns).",
)
trend_rows = []
for symbol, group in history.groupby("symbol"):
    closes = group["close"]
    daily_returns = closes.pct_change().dropna()
    trend_rows.append({
        "symbol": symbol,
        "return_pct": (closes.iloc[-1] / closes.iloc[0] - 1) * 100,
        "volatility_pct": daily_returns.std() * (252 ** 0.5) * 100,
        "avg_volume": group["volume"].mean(),
    })
trends = pd.DataFrame(trend_rows).sort_values("return_pct", ascending=False)

t1, t2 = st.columns(2, gap="large")
with t1:
    ret_fig = go.Figure(go.Bar(
        x=trends["symbol"],
        y=trends["return_pct"],
        marker_color=[UP_COLOUR if v >= 0 else DOWN_COLOUR for v in trends["return_pct"]],
        text=[f"{v:+.1f}%" for v in trends["return_pct"]],
        textposition="outside",
        hovertemplate="%{x}: %{y:+.2f}%<extra></extra>",
    ))
    ret_fig.update_yaxes(ticksuffix="%")
    st.markdown("**Return over the period**")
    st.plotly_chart(style_chart(ret_fig, height=300), use_container_width=True)
with t2:
    vol_sorted = trends.sort_values("volatility_pct", ascending=False)
    volat_fig = go.Figure(go.Bar(
        x=vol_sorted["symbol"],
        y=vol_sorted["volatility_pct"],
        marker_color=[colours[s] for s in vol_sorted["symbol"]],
        text=[f"{v:.0f}%" for v in vol_sorted["volatility_pct"]],
        textposition="outside",
        hovertemplate="%{x}: %{y:.1f}%<extra></extra>",
    ))
    volat_fig.update_yaxes(ticksuffix="%")
    st.markdown("**Volatility (annualised)**")
    st.plotly_chart(style_chart(volat_fig, height=300), use_container_width=True)

# ---- Individual stock performance ----
section("Individual stock performance", "Daily candles with 20-day and 50-day moving averages.")
focus = st.selectbox("Stock", chosen, label_visibility="collapsed")
one = history[history["symbol"] == focus].sort_values("date").copy()
one["ma20"] = one["close"].rolling(20).mean()
one["ma50"] = one["close"].rolling(50).mean()

focus_trend = trends.set_index("symbol").loc[focus]
s1, s2, s3, s4 = st.columns(4)
s1.metric("Period return", f"{focus_trend.return_pct:+.2f}%")
s2.metric("Period high", f"${one['high'].max():,.2f}")
s3.metric("Period low", f"${one['low'].min():,.2f}")
s4.metric("Avg daily volume", format_volume(focus_trend.avg_volume))

candle = go.Figure()
candle.add_trace(go.Candlestick(
    x=one["date"], open=one["open"], high=one["high"], low=one["low"], close=one["close"],
    name=focus, increasing_line_color=UP_COLOUR, decreasing_line_color=DOWN_COLOUR,
))
candle.add_trace(go.Scatter(x=one["date"], y=one["ma20"], name="20-day average",
                            line=dict(color=PURPLE, width=1.6)))
candle.add_trace(go.Scatter(x=one["date"], y=one["ma50"], name="50-day average",
                            line=dict(color="#F59E0B", width=1.6)))
candle.update_layout(xaxis_rangeslider_visible=False)
candle.update_yaxes(tickprefix="$")
st.plotly_chart(style_chart(candle, height=420), use_container_width=True)

# ---- Financial news ----
section("Financial news")
st.markdown(
    """
    <div class="fmi-empty">
        <strong>News source not connected yet</strong>
        The project does not have a news pipeline yet (<code>ingestion/news_data/fetch_news.py</code>
        is empty and there is no news table in PostgreSQL), so no headlines are shown here.
        This panel will show real headlines once news ingestion is built.
    </div>
    """,
    unsafe_allow_html=True,
)

st.caption("Source: PostgreSQL table `market_prices`. Daily data; not real-time.")
