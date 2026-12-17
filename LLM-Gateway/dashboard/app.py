
import sqlite3
from pathlib import Path
from datetime import date, timedelta

import pandas as pd
import plotly.express as px
import requests
import streamlit as st


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]
DB_PATH = BASE_DIR / "logs" / "gateway.db"
API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="LLM Gateway | Command Center",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Dashboard styling
st.markdown("""
<style>
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }
    div[data-testid="stMetric"] {
        background: #202735;
        border: 1px solid #344054;
        padding: 16px;
        border-radius: 12px;
    }
    .section-caption {
        color: #98A2B3;
        font-size: 13px;
    }
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# DATA FUNCTIONS
# --------------------------------------------------

@st.cache_data(ttl=5)
def load_data():
    if not DB_PATH.exists():
        return pd.DataFrame()

    with sqlite3.connect(DB_PATH) as conn:
        df = pd.read_sql_query("""
            SELECT
                id,
                model,
                success,
                fallback_used,
                latency_ms,
                error,
                created_at
            FROM request_logs
            ORDER BY id DESC
        """, conn)

    if not df.empty:
        df["created_at"] = pd.to_datetime(
            df["created_at"], errors="coerce", utc=True
        )
        df["success"] = pd.to_numeric(
            df["success"], errors="coerce"
        ).fillna(0).astype(int)
        df["fallback_used"] = pd.to_numeric(
            df["fallback_used"], errors="coerce"
        ).fillna(0).astype(int)
        df["latency_ms"] = pd.to_numeric(
            df["latency_ms"], errors="coerce"
        )

    return df


def load_model_health():
    try:
        response = requests.get(
            f"{API_URL}/v1/models/health",
            timeout=3
        )
        response.raise_for_status()
        return response.json().get("models", {}), True
    except requests.RequestException:
        return {}, False


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

@st.fragment(run_every="10s")
def render_dashboard():

    st.title("🤖 LLM Gateway Command Center")
    st.caption(
        "Real-time monitoring | FastAPI | Ollama | SQLite | Streamlit"
    )

    df = load_data()
    model_health, api_online = load_model_health()

    # Sidebar
    st.sidebar.title("⚙️ Dashboard Controls")
    st.sidebar.caption("Automatic refresh: Every 10 seconds")

    if st.sidebar.button("🔄 Refresh now", use_container_width=True):
        load_data.clear()
        st.rerun()

    st.sidebar.divider()
    st.sidebar.subheader("Date Filter")

    if df.empty:
        selected_dates = st.sidebar.date_input(
            "Select date range",
            value=(date.today() - timedelta(days=7), date.today())
        )
    else:
        valid_dates = df["created_at"].dropna()

        min_date = (
            valid_dates.min().date()
            if not valid_dates.empty else date.today()
        )
        max_date = (
            valid_dates.max().date()
            if not valid_dates.empty else date.today()
        )

        selected_dates = st.sidebar.date_input(
            "Select date range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date
        )

    st.sidebar.divider()
    st.sidebar.subheader("Model Filter")

    available_models = (
        sorted(df["model"].dropna().unique().tolist())
        if not df.empty else []
    )

    selected_models = st.sidebar.multiselect(
        "Choose models",
        options=available_models,
        default=available_models
    )

    # API status
    st.subheader("System Status")

    col1, col2 = st.columns(2)

    col1.metric(
        "FastAPI Gateway",
        "ONLINE" if api_online else "OFFLINE"
    )

    col2.metric(
        "SQLite Database",
        "CONNECTED" if DB_PATH.exists() else "NOT FOUND"
    )

    if not api_online:
        st.warning(
            "FastAPI is unavailable. Start the gateway to view live "
            "circuit-breaker health."
        )

    # Empty database
    if df.empty:
        st.info("No request records found. Send a chat request first.")
        return

    # Apply filters
    if len(selected_dates) == 2:
        start_date, end_date = selected_dates

        df = df[
            (df["created_at"].dt.date >= start_date) &
            (df["created_at"].dt.date <= end_date)
        ]

    if selected_models:
        df = df[df["model"].isin(selected_models)]
    elif available_models:
        df = df.iloc[0:0]

    if df.empty:
        st.warning("No requests match the selected filters.")
        return

    # KPI calculations
    total = len(df)
    successful = int(df["success"].sum())
    failed = total - successful
    fallbacks = int(df["fallback_used"].sum())

    success_rate = successful / total * 100
    fallback_rate = fallbacks / total * 100
    average_latency = df["latency_ms"].mean()

    # KPI cards
    st.divider()
    st.subheader("📊 Gateway Performance")

    c1, c2, c3, c4, c5 = st.columns(5)

    c1.metric("Total Requests", total)
    c2.metric("Successful", successful)
    c3.metric("Failed", failed)
    c4.metric("Success Rate", f"{success_rate:.1f}%")
    c5.metric(
        "Average Latency",
        f"{average_latency:,.2f} ms"
        if pd.notna(average_latency) else "N/A"
    )

    st.divider()

    # Circuit breaker
    st.subheader("🛡️ Circuit Breaker Status")

    if model_health:
        health_columns = st.columns(min(len(model_health), 3))

        for index, (model, details) in enumerate(model_health.items()):
            with health_columns[index % len(health_columns)]:
                state = details.get("state", "UNKNOWN")
                failures = details.get("failures", 0)

                if state == "CLOSED":
                    st.success(f"🟢 {model}")
                elif state == "OPEN":
                    st.error(f"🔴 {model}")
                elif state == "HALF_OPEN":
                    st.warning(f"🟡 {model}")
                else:
                    st.info(f"⚪ {model}")

                st.caption(
                    f"State: {state} | Failures: {failures}"
                )
    else:
        st.info("Circuit-breaker status unavailable.")

    st.divider()

    # Model usage
    st.subheader("📈 Model Analytics")

    model_stats = (
        df.groupby("model")
        .agg(
            total_requests=("id", "count"),
            successful_requests=("success", "sum"),
            average_latency_ms=("latency_ms", "mean")
        )
        .reset_index()
    )

    left, right = st.columns(2)

    with left:
        fig = px.bar(
            model_stats,
            x="model",
            y="total_requests",
            color="model",
            text="total_requests",
            title="Requests by Model"
        )
        st.plotly_chart(fig, use_container_width=True)

    with right:
        fig = px.pie(
            names=["Successful", "Failed"],
            values=[successful, failed],
            hole=0.5,
            title="Request Success Distribution"
        )
        st.plotly_chart(fig, use_container_width=True)

    # Fallback analytics
    st.subheader("🔀 Fallback Analytics")

    left, right = st.columns(2)

    left.metric("Fallback Requests", fallbacks)
    right.metric("Fallback Percentage", f"{fallback_rate:.1f}%")

    routing_data = pd.DataFrame({
        "Routing Type": ["Primary / Direct", "Fallback"],
        "Requests": [total - fallbacks, fallbacks]
    })

    fig = px.bar(
        routing_data,
        x="Routing Type",
        y="Requests",
        color="Routing Type",
        text="Requests",
        title="Primary vs Fallback Requests"
    )
    st.plotly_chart(fig, use_container_width=True)

    st.divider()

    # Latency comparison
    st.subheader("⚡ Model Latency Comparison")

    latency_stats = (
        df.groupby("model")["latency_ms"]
        .agg(["mean", "median", "min", "max"])
        .reset_index()
        .rename(columns={
            "mean": "Average",
            "median": "Median",
            "min": "Minimum",
            "max": "Maximum"
        })
    )

    fig = px.bar(
        latency_stats,
        x="model",
        y="Average",
        color="model",
        title="Average Response Latency by Model",
        labels={"Average": "Latency (ms)"}
    )
    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        latency_stats,
        use_container_width=True,
        hide_index=True
    )

    # Latency history
    latency_df = df.dropna(subset=["latency_ms"]).sort_values("id")

    fig = px.line(
        latency_df,
        x="id",
        y="latency_ms",
        color="model",
        markers=True,
        title="Request Latency History",
        labels={
            "id": "Request ID",
            "latency_ms": "Latency (ms)"
        }
    )
    st.plotly_chart(fig, use_container_width=True)

    st.divider()

    # Errors
    st.subheader("🚨 Error Monitoring")

    error_df = df[
        (df["success"] == 0) | (df["error"].notna())
    ].copy()

    if error_df.empty:
        st.success("No recorded request errors in the selected period.")
    else:
        st.dataframe(
            error_df[
                ["id", "model", "error", "created_at"]
            ],
            use_container_width=True,
            hide_index=True
        )

    # Recent request logs
    st.subheader("📋 Request History")

    display_df = df.copy()
    display_df["status"] = display_df["success"].map({
        1: "Success",
        0: "Failed"
    })

    display_df["routing"] = display_df["fallback_used"].map({
        1: "Fallback",
        0: "Primary / Direct"
    })

    st.dataframe(
        display_df[
            [
                "id",
                "model",
                "status",
                "routing",
                "latency_ms",
                "error",
                "created_at"
            ]
        ],
        use_container_width=True,
        hide_index=True
    )

    st.divider()
    st.caption(
        f"Database: {DB_PATH} | "
        f"Filtered records: {total} | "
        "Auto-refresh: 10 seconds"
    )


render_dashboard()
