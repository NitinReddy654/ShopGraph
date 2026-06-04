"""ShopGraph recommendation ML tests."""

import os
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "ml"))

from collaborative_filtering import CollaborativeFilteringEngine
from evaluation import average_precision, ndcg_at_k, precision_at_k, recall_at_k


def _sample_interactions():
    rows = []
    for customer_id in range(1001, 1006):
        for product_id in range(101, 106):
            rows.append(
                {"customer_id": customer_id, "product_id": product_id, "interaction_score": np.random.randint(1, 6)}
            )
    return pd.DataFrame(rows)


def test_cf_engine_fit():
    engine = CollaborativeFilteringEngine(n_components=3, top_n=5)
    engine.fit(_sample_interactions())
    assert engine.user_item_matrix is not None
    assert len(engine.user_ids) == 5


def test_cf_recommendations():
    engine = CollaborativeFilteringEngine(n_components=3, top_n=5)
    engine.fit(_sample_interactions())
    recs = engine.recommend_for_user(1001)
    assert len(recs) <= 5
    for product_id, score in recs:
        assert isinstance(product_id, (int, np.integer))
        assert score >= 0


def test_cf_similar_products():
    engine = CollaborativeFilteringEngine(n_components=3)
    engine.fit(_sample_interactions())
    similar = engine.similar_products(101, top_n=3)
    assert len(similar) <= 3


def test_recall_at_k():
    assert recall_at_k([1, 2, 3], {1, 4}, 3) == pytest.approx(1 / 2)


def test_precision_at_k():
    assert precision_at_k([1, 2, 3], {1, 3}, 3) == pytest.approx(2 / 3)


def test_ndcg_at_k():
    score = ndcg_at_k([1, 2, 3], {1, 2}, 3)
    assert 0 <= score <= 1.0


def test_average_precision():
    ap = average_precision([1, 2, 3, 4], {1, 3})
    assert ap > 0
