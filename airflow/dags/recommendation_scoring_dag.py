"""ShopGraph Recommendation Scoring DAG - Score all users, explain, and cache in Redis."""

import logging
import sys
from datetime import datetime, timedelta

from airflow.operators.python import PythonOperator

from airflow import DAG

sys.path.insert(0, "/opt/airflow/dags")

logger = logging.getLogger(__name__)

default_args = {
    "owner": "shopgraph-ml-engineering",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "start_date": datetime(2025, 1, 1),
}


def score_and_cache(**kwargs):
    import joblib
    import pandas as pd

    from data_quality.clickstream_validation import validate_recommendation_scores
    from ml.collaborative_filtering import CollaborativeFilteringEngine
    from ml.feature_pipeline import build_interaction_matrix, load_interactions
    from ml.ranking_model import ProductRankingEngine
    from ml.recommendation_explainability import attach_explanations_to_recommendations
    from storage.redis_serving import cache_recommendations, cache_similar_products

    interactions = load_interactions()

    try:
        engine = joblib.load("/tmp/cf_model.pkl")
    except Exception:
        matrix = build_interaction_matrix(interactions)
        engine = CollaborativeFilteringEngine()
        engine.fit(matrix)

    recommendations = engine.generate_all_recommendations()
    validate_recommendation_scores(recommendations)

    ranking_engine = ProductRankingEngine()
    ranking_engine.fit(interactions, recommendations)

    def purchase_likelihood_fn(customer_id: int, product_id: int) -> float:
        if ranking_engine.purchase_model is None:
            return 0.0
        try:
            sample = pd.DataFrame({"customer_id": [customer_id], "product_id": [product_id]})
            return float(ranking_engine.purchase_model.predict_proba(sample)[0][1])
        except Exception:
            return 0.0

    by_customer = attach_explanations_to_recommendations(
        recommendations,
        interactions,
        engine,
        purchase_likelihood_fn=purchase_likelihood_fn,
    )

    for customer_id, rec_list in by_customer.items():
        cache_recommendations(int(customer_id), rec_list)

    for product_id in engine.product_ids[:5]:
        similar = engine.similar_products(int(product_id))
        cache_similar_products(int(product_id), [{"product_id": p, "score": s} for p, s in similar])

    logger.info(
        "Scored, explained, and cached recommendations for %d users",
        len(by_customer),
    )


with DAG(
    dag_id="recommendation_scoring_dag",
    default_args=default_args,
    description="Score recommendations with explainability and cache in Redis",
    schedule="0 */4 * * *",
    catchup=False,
    tags=["recommendations", "scoring", "redis", "explainability"],
) as dag:
    score_task = PythonOperator(
        task_id="score_and_cache",
        python_callable=score_and_cache,
        execution_timeout=timedelta(minutes=30),
    )
