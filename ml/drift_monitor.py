"""
ShopGraph Recommendation Drift Monitor
Author: Nitin Reddy Bommidi
"""

import logging
import os
from datetime import datetime, timedelta

import pandas as pd
import psycopg2

logger = logging.getLogger(__name__)

POSTGRES_HOST = os.getenv("POSTGRES_HOST", "postgres")
POSTGRES_PORT = os.getenv("POSTGRES_PORT", "5432")
POSTGRES_DB = os.getenv("POSTGRES_DB", "shopgraph_warehouse")
POSTGRES_USER = os.getenv("POSTGRES_USER", "shopgraph_user")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "")

DRIFT_THRESHOLD = float(os.getenv("DRIFT_THRESHOLD", "0.15"))


def get_connection():
    return psycopg2.connect(
        host=POSTGRES_HOST,
        port=POSTGRES_PORT,
        dbname=POSTGRES_DB,
        user=POSTGRES_USER,
        password=POSTGRES_PASSWORD,
    )


def detect_quality_drift(current_metrics: dict, baseline_metrics: dict) -> dict:
    """Compare current vs baseline recommendation quality metrics."""
    drift_report = {"drift_detected": False, "drifts": [], "checked_at": datetime.utcnow().isoformat()}

    for metric, baseline_value in baseline_metrics.items():
        current_value = current_metrics.get(metric, 0)
        if baseline_value > 0:
            change = abs(current_value - baseline_value) / baseline_value
            if change > DRIFT_THRESHOLD:
                drift_report["drift_detected"] = True
                drift_report["drifts"].append(
                    {
                        "metric": metric,
                        "baseline": baseline_value,
                        "current": current_value,
                        "change_pct": round(change * 100, 2),
                    }
                )

    return drift_report


def detect_popularity_drift(interactions: pd.DataFrame, window_days: int = 7) -> dict:
    """Detect shifts in product popularity distribution."""
    interactions = interactions.copy()
    interactions["event_timestamp"] = pd.to_datetime(interactions["event_timestamp"])
    cutoff = datetime.utcnow() - timedelta(days=window_days)

    recent = interactions[interactions["event_timestamp"] >= cutoff]
    historical = interactions[interactions["event_timestamp"] < cutoff]

    recent_pop = recent.groupby("product_id").size()
    historical_pop = historical.groupby("product_id").size()

    all_products = set(recent_pop.index) | set(historical_pop.index)
    shifts = []

    for product_id in all_products:
        r = recent_pop.get(product_id, 0)
        h = historical_pop.get(product_id, 0)
        if h > 0:
            change = abs(r - h) / h
            if change > DRIFT_THRESHOLD:
                shifts.append({"product_id": int(product_id), "change_pct": round(change * 100, 2)})

    return {
        "popularity_drift_detected": len(shifts) > 0,
        "shifted_products": shifts[:10],
        "checked_at": datetime.utcnow().isoformat(),
    }


def load_baseline_metrics() -> dict:
    conn = get_connection()
    try:
        df = pd.read_sql("SELECT * FROM mart_recommendation_quality ORDER BY evaluated_at DESC LIMIT 1", conn)
        if df.empty:
            return {"recall_at_10": 0.3, "ndcg_at_10": 0.25, "coverage": 0.5}
        row = df.iloc[0]
        return {
            "recall_at_10": float(row.get("recall_at_10", 0.3)),
            "ndcg_at_10": float(row.get("ndcg_at_10", 0.25)),
            "coverage": float(row.get("coverage", 0.5)),
        }
    finally:
        conn.close()
