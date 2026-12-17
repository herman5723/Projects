
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


# Project paths
BASE_DIR = Path(__file__).resolve().parents[1]
DB_PATH = BASE_DIR / "logs" / "gateway.db"

st.set_page_config(
    page_title="LLM Gateway Dashboard",
    page_icon="🤖",
    layout="wide"
)


# Database connection
def load_data():
    if not DB_PATH.exists():
        return pd.DataFrame()

    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query(
            """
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
            """,
            conn
        )


# Dashboard header
st.title("🤖 LLM Gateway Monitoring")
st.caption("Local monitoring dashboard | Ollama | FastAPI | SQLite")

if st.button("🔄 Refresh dashboard"):
    st.rerun()

df = load_data()

if df.empty:
    st.info("No request records found. Send requests to your LLM Gateway first.")
    st.stop()


# Data preparation
df["success"] = pd.to_numeric(df["success"], errors="coerce").fillna(0)
df["fallback_used"] = pd.to_numeric(
    df["fallback_used"], errors="coerce"
).fillna(0)
df["latency_ms"] = pd.to_numeric(df["latency_ms"], errors="coerce")
df["created_at"] = pd.to_datetime(df["created_at"], errors="coerce")

total_requests = len(df)
successful_requests = int(df["success"].sum())
failed_requests = total_requests - successful_requests
fallback_requests = int(df["fallback_used"].sum())

success_rate = (
    successful_requests / total_requests * 100
    if total_requests else 0
)

average_latency = df["latency_ms"].mean()


# KPI metrics
st.subheader("Gateway Performance")

col1, col2, col3, col4, col5 = st.columns(5)

col1.metric("Total Requests", total_requests)
col2.metric("Successful", successful_requests)
col3.metric("Failed", failed_requests)
col4.metric("Success Rate", f"{success_rate:.1f}%")
col5.metric(
    "Average Latency",
    f"{average_latency:.2f} ms" if pd.notna(average_latency) else "N/A"
)

st.divider()


# Model analytics
st.subheader("Model Usage")

model_stats = (
    df.groupby("model", dropna=False)
    .agg(
        total_requests=("id", "count"),
        successful_requests=("success", "sum"),
        average_latency_ms=("latency_ms", "mean")
    )
    .reset_index()
)

col1, col2 = st.columns(2)

with col1:
    fig = px.bar(
        model_stats,
        x="model",
        y="total_requests",
        title="Requests by Model",
        text="total_requests"
    )
    st.plotly_chart(fig, use_container_width=True)

with col2:
    fig = px.pie(
        names=["Successful", "Failed"],
        values=[successful_requests, failed_requests],
        title="Request Success Distribution",
        hole=0.45
    )
    st.plotly_chart(fig, use_container_width=True)


# Fallback analytics
st.subheader("Fallback Analytics")

col1, col2 = st.columns(2)

col1.metric("Fallback Requests", fallback_requests)

fallback_percentage = (
    fallback_requests / total_requests * 100
    if total_requests else 0
)

col2.metric("Fallback Percentage", f"{fallback_percentage:.1f}%")

fallback_stats = pd.DataFrame({
    "Routing Type": ["Primary / Direct", "Fallback"],
    "Requests": [
        total_requests - fallback_requests,
        fallback_requests
    ]
})

fig = px.bar(
    fallback_stats,
    x="Routing Type",
    y="Requests",
    color="Routing Type",
    title="Primary vs Fallback Requests"
)
st.plotly_chart(fig, use_container_width=True)


# Latency analytics
st.subheader("Response Latency")

latency_df = df.dropna(subset=["latency_ms"])

if not latency_df.empty:
    fig = px.bar(
        latency_df,
        x="id",
        y="latency_ms",
        color="model",
        title="Request Latency (milliseconds)",
        labels={"id": "Request ID", "latency_ms": "Latency (ms)"}
    )
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("No latency measurements available.")


# Model summary
st.subheader("Model Performance Summary")

st.dataframe(
    model_stats,
    use_container_width=True,
    hide_index=True
)


# Request history
st.subheader("Recent Request Logs")

display_df = df[
    [
        "id",
        "model",
        "success",
        "fallback_used",
        "latency_ms",
        "error",
        "created_at"
    ]
].copy()

display_df["status"] = display_df["success"].map({
    1: "Success",
    0: "Failed"
})

st.dataframe(
    display_df.drop(columns=["success"]),
    use_container_width=True,
    hide_index=True
)


# Footer
st.divider()
st.caption(
    f"Database: {DB_PATH} | "
    f"Records displayed: {total_requests}"
)
