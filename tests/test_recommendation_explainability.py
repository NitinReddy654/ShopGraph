"""ShopGraph recommendation explainability tests."""

import os
import sys

import pandas as pd

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "ml"))

from collaborative_filtering import CollaborativeFilteringEngine
from recommendation_explainability import (
    CATEGORY_NAMES,
    SIGNAL_PRIORITY,
    _build_category_affinity,
    _build_product_popularity,
    _build_user_features,
    attach_explanations_to_recommendations,
    build_user_context,
    explain_recommendation,
)


def _sample_interactions():
    rows = [
        {
            "event_id": "e1",
            "customer_id": 1001,
            "product_id": 101,
            "event_type": "view",
            "event_timestamp": "2025-06-01 10:00:00",
            "session_id": "s1",
            "search_query": None,
        },
        {
            "event_id": "e2",
            "customer_id": 1001,
            "product_id": 106,
            "event_type": "click",
            "event_timestamp": "2025-06-02 11:00:00",
            "session_id": "s1",
            "search_query": None,
        },
        {
            "event_id": "e3",
            "customer_id": 1001,
            "product_id": 102,
            "event_type": "purchase",
            "event_timestamp": "2025-06-03 12:00:00",
            "session_id": "s2",
            "search_query": None,
        },
        {
            "event_id": "e4",
            "customer_id": 1002,
            "product_id": 104,
            "event_type": "view",
            "event_timestamp": "2025-06-01 09:00:00",
            "session_id": "s3",
            "search_query": None,
        },
        {
            "event_id": "e5",
            "customer_id": 1002,
            "product_id": 107,
            "event_type": "purchase",
            "event_timestamp": "2025-06-02 10:00:00",
            "session_id": "s3",
            "search_query": None,
        },
    ]
    return pd.DataFrame(rows)


def _fit_engine(interactions):
    matrix = (
        interactions.assign(weight=1)
        .groupby(["customer_id", "product_id"])["weight"]
        .sum()
        .reset_index()
        .rename(columns={"weight": "interaction_score"})
    )
    engine = CollaborativeFilteringEngine(n_components=2, top_n=3)
    engine.fit(matrix)
    return engine


def test_explain_recommendation_returns_why_and_factors():
    interactions = _sample_interactions()
    engine = _fit_engine(interactions)
    category_affinity = _build_category_affinity(interactions)
    user_features = _build_user_features(interactions)
    popularity = _build_product_popularity(interactions)

    context = build_user_context(1001, interactions, category_affinity, user_features, engine, popularity)
    result = explain_recommendation(1001, 108, 0.85, 1, context)

    assert "why_recommended" in result
    assert len(result["why_recommended"]) > 10
    assert "Recommended because" in result["why_recommended"]
    assert isinstance(result["explanation_factors"], list)
    assert len(result["explanation_factors"]) >= 1


def test_explanation_factors_are_deterministic():
    interactions = _sample_interactions()
    engine = _fit_engine(interactions)
    category_affinity = _build_category_affinity(interactions)
    user_features = _build_user_features(interactions)
    popularity = _build_product_popularity(interactions)
    context = build_user_context(1001, interactions, category_affinity, user_features, engine, popularity)

    r1 = explain_recommendation(1001, 108, 0.72, 2, context)
    r2 = explain_recommendation(1001, 108, 0.72, 2, context)

    assert r1["why_recommended"] == r2["why_recommended"]
    assert r1["explanation_factors"] == r2["explanation_factors"]


def test_explanation_factor_signals_are_valid():
    interactions = _sample_interactions()
    engine = _fit_engine(interactions)
    category_affinity = _build_category_affinity(interactions)
    user_features = _build_user_features(interactions)
    popularity = _build_product_popularity(interactions)
    context = build_user_context(1001, interactions, category_affinity, user_features, engine, popularity)

    result = explain_recommendation(1001, 101, 0.9, 1, context)
    allowed_signals = set(SIGNAL_PRIORITY.keys())

    for factor in result["explanation_factors"]:
        assert factor["signal"] in allowed_signals
        assert "reason" in factor
        assert 0 <= factor["weight"] <= 1.0


def test_attach_explanations_payload_shape_for_redis():
    interactions = _sample_interactions()
    engine = _fit_engine(interactions)
    recommendations = engine.generate_all_recommendations()

    by_customer = attach_explanations_to_recommendations(recommendations, interactions, engine)

    assert len(by_customer) > 0
    first_customer = next(iter(by_customer.keys()))
    payload = by_customer[first_customer][0]

    assert "ProductId" in payload
    assert "WhyRecommended" in payload
    assert "ExplanationFactors" in payload
    assert isinstance(payload["WhyRecommended"], str)
    assert len(payload["ExplanationFactors"]) >= 1


def test_ranking_score_factor_always_present_for_positive_score():
    interactions = _sample_interactions()
    engine = _fit_engine(interactions)
    category_affinity = _build_category_affinity(interactions)
    user_features = _build_user_features(interactions)
    popularity = _build_product_popularity(interactions)
    context = build_user_context(1001, interactions, category_affinity, user_features, engine, popularity)

    result = explain_recommendation(1001, 111, 0.55, 3, context)
    signals = [f["signal"] for f in result["explanation_factors"]]
    assert "ranking_score" in signals


def test_category_affinity_uses_category_names():
    interactions = _sample_interactions()
    engine = _fit_engine(interactions)
    category_affinity = pd.DataFrame(
        [
            {"customer_id": 1001, "category_id": 1, "affinity_score": 0.9},
        ]
    )
    user_features = _build_user_features(interactions)
    popularity = _build_product_popularity(interactions)
    context = build_user_context(1001, interactions, category_affinity, user_features, engine, popularity)

    result = explain_recommendation(1001, 101, 0.8, 1, context)
    cat_factors = [f for f in result["explanation_factors"] if f["signal"] == "category_affinity"]

    assert len(cat_factors) >= 1
    assert CATEGORY_NAMES[1] in cat_factors[0]["reason"]
