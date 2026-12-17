
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

# Project root: D:\LLM-Gateway
BASE_DIR = Path(__file__).resolve().parents[2]
LOG_DIR = BASE_DIR / "logs"
DB_PATH = LOG_DIR / "gateway.db"


def init_db():
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS request_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                model TEXT NOT NULL,
                success INTEGER NOT NULL,
                fallback_used INTEGER NOT NULL,
                latency_ms REAL,
                error TEXT,
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()


def record_request(
    model,
    success,
    fallback_used=False,
    latency_ms=0,
    error=None
):
    init_db()

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            INSERT INTO request_logs (
                model,
                success,
                fallback_used,
                latency_ms,
                error,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            model,
            int(success),
            int(fallback_used),
            latency_ms,
            error,
            datetime.now(timezone.utc).isoformat()
        ))
        conn.commit()


def get_analytics():
    init_db()

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        summary = conn.execute("""
            SELECT
                COUNT(*) AS total_requests,
                SUM(success) AS successful_requests,
                SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END)
                    AS failed_requests,
                SUM(fallback_used) AS fallback_requests,
                AVG(latency_ms) AS average_latency_ms
            FROM request_logs
        """).fetchone()

        model_stats = conn.execute("""
            SELECT
                model,
                COUNT(*) AS total_requests,
                SUM(success) AS successful_requests,
                SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END)
                    AS failed_requests,
                AVG(latency_ms) AS average_latency_ms
            FROM request_logs
            GROUP BY model
            ORDER BY total_requests DESC
        """).fetchall()

    return {
        "summary": dict(summary),
        "models": [dict(row) for row in model_stats]
    }
