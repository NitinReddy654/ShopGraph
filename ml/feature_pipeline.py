"""
ShopGraph Feature Engineering Pipeline
Author: Nitin Reddy Bommidi
"""

import logging
import os
from datetime import datetime

import pandas as pd
import psycopg2

logger = logging.getLogger(__name__)

POSTGRES_HOST = os.getenv("POSTGRES_HOST", "postgres")
POSTGRES_PORT = os.getenv("POSTGRES_PORT", "5432")
POSTGRES_DB = os.getenv("POSTGRES_DB", "shopgraph_warehouse")
POSTGRES_USER = os.getenv("POSTGRES_USER", "shopgraph_user")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "")

WEIGHT_MAP = {
    "view": 1,
    "search": 2,
    "click": 2,
    "add_to_cart": 3,
    "wishlist": 3,
    "purchase": 5,
}


def get_connection():
    return psycopg2.connect(
        host=POSTGRES_HOST,
        port=POSTGRES_PORT,
        dbname=POSTGRES_DB,
        user=POSTGRES_USER,
        password=POSTGRES_PASSWORD,
    )


def load_interactions() -> pd.DataFrame:
    conn = get_connection()
    try:
        df = pd.read_sql("SELECT * FROM stg_interactions ORDER BY event_timestamp", conn)
        logger.info("Loaded %d interactions", len(df))
        return df
    finally:
        conn.close()


def build_user_features(interactions: pd.DataFrame) -> pd.DataFrame:
    """Build per-user activity metrics."""
    interactions = interactions.copy()
    interactions["weight"] = interactions["event_type"].map(WEIGHT_MAP).fillna(1)
    interactions["event_timestamp"] = pd.to_datetime(interactions["event_timestamp"])

    now = datetime.utcnow()
    user_features = (
        interactions.groupby("customer_id")
        .agg(
            total_events=("event_id", "count"),
            total_weight=("weight", "sum"),
            unique_products=("product_id", "nunique"),
            purchase_count=("event_type", lambda x: (x == "purchase").sum()),
            last_activity=("event_timestamp", "max"),
        )
        .reset_index()
    )

    user_features["recency_days"] = (now - user_features["last_activity"]).dt.days
    user_features["purchase_frequency"] = user_features["purchase_count"] / user_features["total_events"].clip(lower=1)
    user_features["engagement_score"] = (user_features["total_weight"] / user_features["total_events"]).clip(0, 5) / 5.0

    return user_features


def build_product_features(interactions: pd.DataFrame) -> pd.DataFrame:
    """Build per-product engagement metrics."""
    interactions = interactions.copy()
    interactions["weight"] = interactions["event_type"].map(WEIGHT_MAP).fillna(1)

    product_features = (
        interactions.groupby("product_id")
        .agg(
            total_views=("event_type", lambda x: (x == "view").sum()),
            total_clicks=("event_type", lambda x: (x == "click").sum()),
            total_purchases=("event_type", lambda x: (x == "purchase").sum()),
            total_weight=("weight", "sum"),
            unique_customers=("customer_id", "nunique"),
        )
        .reset_index()
    )

    product_features["popularity_score"] = (
        product_features["total_weight"] / product_features["total_weight"].max()
    ).fillna(0)
    product_features["conversion_rate"] = (
        product_features["total_purchases"] / product_features["total_views"].clip(lower=1)
    ).clip(0, 1)

    return product_features


def build_interaction_matrix(interactions: pd.DataFrame) -> pd.DataFrame:
    """Build weighted user-product interaction matrix."""
    interactions = interactions.copy()
    interactions["weight"] = interactions["event_type"].map(WEIGHT_MAP).fillna(1)

    matrix = (
        interactions.groupby(["customer_id", "product_id"])["weight"]
        .sum()
        .reset_index()
        .rename(columns={"weight": "interaction_score"})
    )
    return matrix


def build_category_affinity(interactions: pd.DataFrame, product_categories: dict) -> pd.DataFrame:
    """Build customer category affinity scores."""
    interactions = interactions.copy()
    interactions["category_id"] = interactions["product_id"].map(product_categories)
    interactions["weight"] = interactions["event_type"].map(WEIGHT_MAP).fillna(1)

    affinity = (
        interactions.groupby(["customer_id", "category_id"])["weight"]
        .sum()
        .reset_index()
        .rename(columns={"weight": "affinity_score"})
    )
    affinity["affinity_score"] = affinity.groupby("customer_id")["affinity_score"].transform(
        lambda x: x / x.max() if x.max() > 0 else 0
    )
    return affinity


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    interactions_df = load_interactions()
    if not interactions_df.empty:
        user_feats = build_user_features(interactions_df)
        product_feats = build_product_features(interactions_df)
        matrix = build_interaction_matrix(interactions_df)
        logger.info(
            "User features: %d rows, Product features: %d rows, Matrix: %d pairs",
            len(user_feats),
            len(product_feats),
            len(matrix),
        )
