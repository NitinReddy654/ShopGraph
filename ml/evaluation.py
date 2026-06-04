"""
ShopGraph Recommendation Quality Evaluation
Author: Nitin Reddy Bommidi
"""

import logging
from typing import Dict, List, Set

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


def recall_at_k(recommended: List[int], relevant: Set[int], k: int) -> float:
    if not relevant:
        return 0.0
    hits = len(set(recommended[:k]) & relevant)
    return hits / len(relevant)


def precision_at_k(recommended: List[int], relevant: Set[int], k: int) -> float:
    if k == 0:
        return 0.0
    hits = len(set(recommended[:k]) & relevant)
    return hits / k


def average_precision(recommended: List[int], relevant: Set[int]) -> float:
    if not relevant:
        return 0.0
    score = 0.0
    hits = 0
    for i, item in enumerate(recommended):
        if item in relevant:
            hits += 1
            score += hits / (i + 1)
    return score / len(relevant)


def ndcg_at_k(recommended: List[int], relevant: Set[int], k: int) -> float:
    dcg = sum(1.0 / np.log2(i + 2) for i, item in enumerate(recommended[:k]) if item in relevant)
    ideal_hits = min(len(relevant), k)
    idcg = sum(1.0 / np.log2(i + 2) for i in range(ideal_hits))
    return dcg / idcg if idcg > 0 else 0.0


def coverage(all_recommended: List[List[int]], catalog_size: int) -> float:
    if catalog_size == 0:
        return 0.0
    unique = set(item for recs in all_recommended for item in recs)
    return len(unique) / catalog_size


def diversity(recommendations: pd.DataFrame, product_categories: dict) -> float:
    if recommendations.empty:
        return 0.0
    categories = recommendations["product_id"].map(product_categories).dropna().unique()
    total_categories = len(set(product_categories.values()))
    return len(categories) / total_categories if total_categories > 0 else 0.0


def evaluate_recommendations(
    recommendations: pd.DataFrame,
    test_interactions: pd.DataFrame,
    k_values: List[int] = None,
    catalog_size: int = 15,
    product_categories: dict = None,
) -> Dict[str, float]:
    """Evaluate recommendation quality with temporal leave-last-out split."""
    if k_values is None:
        k_values = [5, 10]

    logger.info("Evaluating recommendations for %d users", recommendations["customer_id"].nunique())

    test_purchases = test_interactions[test_interactions["event_type"] == "purchase"]
    user_relevant = test_purchases.groupby("customer_id")["product_id"].apply(set).to_dict()

    metrics = {}
    all_recs = []

    for customer_id, recs_df in recommendations.groupby("customer_id"):
        recs = recs_df.sort_values("recommendation_rank")["product_id"].tolist()
        all_recs.append(recs)
        relevant = user_relevant.get(customer_id, set())

        for k in k_values:
            key_r = f"recall_at_{k}"
            key_p = f"precision_at_{k}"
            metrics.setdefault(key_r, []).append(recall_at_k(recs, relevant, k))
            metrics.setdefault(key_p, []).append(precision_at_k(recs, relevant, k))

        metrics.setdefault("map", []).append(average_precision(recs, relevant))
        metrics.setdefault("ndcg_at_10", []).append(ndcg_at_k(recs, relevant, 10))

    result = {key: round(float(np.mean(values)), 6) for key, values in metrics.items()}
    result["coverage"] = round(coverage(all_recs, catalog_size), 6)

    if product_categories:
        result["diversity"] = round(diversity(recommendations, product_categories), 6)
    else:
        result["diversity"] = 0.0

    logger.info("Evaluation complete: %s", result)
    return result
