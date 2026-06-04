"""
ShopGraph Recommendation Explainability
Rule-based, deterministic "why recommended" explanations from existing signals.
Author: Nitin Reddy Bommidi
"""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import pandas as pd

logger = logging.getLogger(__name__)

PRODUCT_CATEGORIES = {
    101: 1,
    102: 2,
    103: 3,
    104: 5,
    105: 4,
    106: 1,
    107: 5,
    108: 1,
    109: 3,
    110: 4,
    111: 1,
    112: 2,
    113: 5,
    114: 3,
    115: 4,
}

CATEGORY_NAMES = {
    1: "Electronics",
    2: "Accessories",
    3: "Home & Kitchen",
    4: "Fashion",
    5: "Sports",
}

WEIGHT_MAP = {
    "view": 1,
    "search": 2,
    "click": 2,
    "add_to_cart": 3,
    "wishlist": 3,
    "purchase": 5,
}


def _build_category_affinity(interactions: pd.DataFrame) -> pd.DataFrame:
    df = interactions.copy()
    df["category_id"] = df["product_id"].map(PRODUCT_CATEGORIES)
    df["weight"] = df["event_type"].map(WEIGHT_MAP).fillna(1)
    affinity = (
        df.groupby(["customer_id", "category_id"])["weight"]
        .sum()
        .reset_index()
        .rename(columns={"weight": "affinity_score"})
    )
    affinity["affinity_score"] = affinity.groupby("customer_id")["affinity_score"].transform(
        lambda x: x / x.max() if x.max() > 0 else 0
    )
    return affinity


def _build_user_features(interactions: pd.DataFrame) -> pd.DataFrame:
    df = interactions.copy()
    df["weight"] = df["event_type"].map(WEIGHT_MAP).fillna(1)
    df["event_timestamp"] = pd.to_datetime(df["event_timestamp"])
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    user_features = (
        df.groupby("customer_id")
        .agg(
            total_events=("event_id", "count"),
            last_activity=("event_timestamp", "max"),
        )
        .reset_index()
    )
    user_features["recency_days"] = (now - user_features["last_activity"]).dt.days
    return user_features


def _build_product_popularity(interactions: pd.DataFrame) -> pd.Series:
    df = interactions.copy()
    df["weight"] = df["event_type"].map(WEIGHT_MAP).fillna(1)
    pop = df.groupby("product_id")["weight"].sum().astype(float)
    max_pop = pop.max() if len(pop) > 0 else 1
    return pop / max_pop


# Fixed priority for deterministic tie-breaking (higher = more important in sort)
SIGNAL_PRIORITY = {
    "category_affinity": 7,
    "recent_interactions": 6,
    "similar_user_behavior": 5,
    "item_similarity": 4,
    "product_popularity": 3,
    "ranking_score": 2,
    "purchase_likelihood": 1,
}


def _round_score(value: float) -> float:
    return round(float(value), 4)


def build_user_context(
    customer_id: int,
    interactions: pd.DataFrame,
    category_affinity: pd.DataFrame,
    user_features: pd.DataFrame,
    engine: Any,
    product_popularity: pd.Series,
    purchase_likelihood_fn: Optional[Any] = None,
) -> Dict[str, Any]:
    """Build per-user context for explanation generation."""
    user_events = interactions[interactions["customer_id"] == customer_id].copy()
    if not user_events.empty:
        user_events["event_timestamp"] = pd.to_datetime(user_events["event_timestamp"])

    interacted_products = user_events["product_id"].unique().tolist() if not user_events.empty else []

    top_category_id = None
    top_category_score = 0.0
    user_affinity = category_affinity[category_affinity["customer_id"] == customer_id]
    if not user_affinity.empty:
        top_row = user_affinity.loc[user_affinity["affinity_score"].idxmax()]
        top_category_id = int(top_row["category_id"])
        top_category_score = float(top_row["affinity_score"])

    recency_days = 999
    if not user_features.empty:
        uf = user_features[user_features["customer_id"] == customer_id]
        if not uf.empty:
            recency_days = int(uf.iloc[0].get("recency_days", 999))

    similar_users = []
    if engine is not None and hasattr(engine, "similar_users"):
        similar_users = engine.similar_users(customer_id, top_n=3)

    similar_user_product_scores: Dict[int, float] = {}
    if similar_users and not interactions.empty:
        sim_ids = [uid for uid, _ in similar_users]
        sim_weight = {uid: score for uid, score in similar_users}
        sim_events = interactions[interactions["customer_id"].isin(sim_ids)]
        for pid, grp in sim_events.groupby("product_id"):
            weighted = sum(sim_weight.get(int(cid), 0) for cid in grp["customer_id"].unique())
            similar_user_product_scores[int(pid)] = weighted

    popularity_rank = {}
    if product_popularity is not None and len(product_popularity) > 0:
        sorted_pop = product_popularity.sort_values(ascending=False)
        for rank, pid in enumerate(sorted_pop.index, 1):
            popularity_rank[int(pid)] = rank

    return {
        "customer_id": customer_id,
        "user_events": user_events,
        "interacted_products": interacted_products,
        "top_category_id": top_category_id,
        "top_category_score": top_category_score,
        "recency_days": recency_days,
        "similar_user_product_scores": similar_user_product_scores,
        "popularity_rank": popularity_rank,
        "product_popularity": product_popularity,
        "engine": engine,
        "purchase_likelihood_fn": purchase_likelihood_fn,
    }


def explain_recommendation(
    customer_id: int,
    product_id: int,
    recommendation_score: float,
    recommendation_rank: int,
    context: Dict[str, Any],
) -> Dict[str, Any]:
    """Generate deterministic explanation for a single recommendation."""
    factors: List[Dict[str, Any]] = []
    product_category_id = PRODUCT_CATEGORIES.get(product_id)
    product_category_name = CATEGORY_NAMES.get(product_category_id, "General")

    # 1. User category affinity
    if context.get("top_category_id") == product_category_id and context.get("top_category_score", 0) > 0.3:
        factors.append(
            {
                "signal": "category_affinity",
                "weight": _round_score(context["top_category_score"]),
                "reason": f"Strong affinity for {product_category_name} based on your browsing history",
            }
        )

    # 2. Recent interactions
    user_events = context.get("user_events", pd.DataFrame())
    if not user_events.empty:
        recent = user_events[user_events["product_id"] != product_id]
        same_cat_recent = recent[
            recent["product_id"].map(lambda p: PRODUCT_CATEGORIES.get(int(p)) == product_category_id)
        ]
        if len(same_cat_recent) > 0:
            weight = min(1.0, len(same_cat_recent) / 5.0)
            factors.append(
                {
                    "signal": "recent_interactions",
                    "weight": _round_score(weight),
                    "reason": f"Recent activity in {product_category_name} ({len(same_cat_recent)} events)",
                }
            )

    # 3. Similar-user behavior
    sim_score = context.get("similar_user_product_scores", {}).get(product_id, 0)
    if sim_score > 0.2:
        factors.append(
            {
                "signal": "similar_user_behavior",
                "weight": _round_score(min(1.0, sim_score)),
                "reason": "Customers with similar purchase patterns also engaged with this product",
            }
        )

    # 4. Item-item similarity
    engine = context.get("engine")
    interacted = context.get("interacted_products", [])
    max_sim = 0.0
    anchor_product = None
    if engine is not None and interacted:
        for pid in interacted:
            if pid == product_id:
                continue
            for sim_pid, sim_score in engine.similar_products(int(pid), top_n=5):
                if sim_pid == product_id and sim_score > max_sim:
                    max_sim = sim_score
                    anchor_product = pid
    if max_sim > 0.3 and anchor_product is not None:
        factors.append(
            {
                "signal": "item_similarity",
                "weight": _round_score(max_sim),
                "reason": f"Similar to product {anchor_product} you previously viewed",
            }
        )

    # 5. Product popularity
    pop_rank = context.get("popularity_rank", {}).get(product_id)
    pop_series = context.get("product_popularity")
    if pop_rank is not None and pop_rank <= 5:
        pop_val = float(pop_series.get(product_id, 0)) if pop_series is not None else 0.5
        factors.append(
            {
                "signal": "product_popularity",
                "weight": _round_score(pop_val),
                "reason": f"Top-{pop_rank} popular product across the catalog",
            }
        )

    # 6. Ranking / recommendation score (always include when score is meaningful)
    if recommendation_score > 0:
        norm_score = _round_score(min(1.0, max(0.0, recommendation_score)))
        factors.append(
            {
                "signal": "ranking_score",
                "weight": norm_score,
                "reason": f"High collaborative-filtering match (score {norm_score}, rank #{recommendation_rank})",
            }
        )

    # 7. Purchase likelihood
    purchase_fn = context.get("purchase_likelihood_fn")
    if purchase_fn is not None:
        purchase_prob = purchase_fn(customer_id, product_id)
        if purchase_prob > 0.15:
            factors.append(
                {
                    "signal": "purchase_likelihood",
                    "weight": _round_score(purchase_prob),
                    "reason": f"Elevated purchase likelihood ({_round_score(purchase_prob)}) from ranking model",
                }
            )

    # Cold-start / popularity fallback
    if not factors and pop_rank is not None:
        factors.append(
            {
                "signal": "product_popularity",
                "weight": 0.5,
                "reason": "Trending product recommended for new or low-history customers",
            }
        )

    # Deterministic sort: weight desc, then signal priority desc
    factors.sort(
        key=lambda f: (-f["weight"], -SIGNAL_PRIORITY.get(f["signal"], 0), f["signal"]),
    )

    top_factors = factors[:3]
    if top_factors:
        why = "Recommended because " + "; ".join(f["reason"] for f in top_factors)
    else:
        why = "Recommended based on catalog popularity and platform defaults"

    return {
        "why_recommended": why,
        "explanation_factors": factors,
    }


def attach_explanations_to_recommendations(
    recommendations: pd.DataFrame,
    interactions: pd.DataFrame,
    engine: Any,
    category_affinity: Optional[pd.DataFrame] = None,
    user_features: Optional[pd.DataFrame] = None,
    product_popularity: Optional[pd.Series] = None,
    purchase_likelihood_fn: Optional[Any] = None,
) -> Dict[int, List[Dict[str, Any]]]:
    """
    Enrich recommendation rows with explainability fields for Redis/API.
    Returns {customer_id: [payloads]} with PascalCase keys for .NET deserialization.
    """
    if category_affinity is None or (hasattr(category_affinity, "empty") and category_affinity.empty):
        category_affinity = _build_category_affinity(interactions)
    if user_features is None or (hasattr(user_features, "empty") and user_features.empty):
        user_features = _build_user_features(interactions)
    if product_popularity is None or (hasattr(product_popularity, "empty") and len(product_popularity) == 0):
        product_popularity = _build_product_popularity(interactions)

    by_customer: Dict[int, List[Dict[str, Any]]] = {}
    contexts: Dict[int, Dict[str, Any]] = {}

    for _, row in recommendations.iterrows():
        customer_id = int(row["customer_id"])
        product_id = int(row["product_id"])
        score = float(row["recommendation_score"])
        rank = int(row["recommendation_rank"])

        if customer_id not in contexts:
            contexts[customer_id] = build_user_context(
                customer_id,
                interactions,
                category_affinity,
                user_features,
                engine,
                product_popularity,
                purchase_likelihood_fn,
            )

        explanation = explain_recommendation(customer_id, product_id, score, rank, contexts[customer_id])

        payload = {
            "ProductId": product_id,
            "Score": score,
            "Rank": rank,
            "ModelType": row.get("model_type", "collaborative_filtering"),
            "WhyRecommended": explanation["why_recommended"],
            "ExplanationFactors": explanation["explanation_factors"],
        }
        by_customer.setdefault(customer_id, []).append(payload)

    total = sum(len(v) for v in by_customer.values())
    logger.info("Attached explanations to %d recommendations for %d customers", total, len(by_customer))
    return by_customer
