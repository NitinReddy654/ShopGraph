"""ShopGraph Ranking Generation DAG - Generate category product rankings."""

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

CATEGORY_PRODUCTS = {
    1: [101, 106, 108, 111],
    2: [102, 112],
    3: [103, 109, 114],
    4: [105, 110, 115],
    5: [104, 107, 113],
}


def generate_rankings(**kwargs):
    import pandas as pd

    from data_quality.clickstream_validation import validate_ranking_scores
    from ml.feature_pipeline import load_interactions
    from ml.ranking_model import ProductRankingEngine
    from storage.redis_serving import cache_rankings

    interactions = load_interactions()
    recs_path = "/tmp/recommendations.csv"
    try:
        recommendations = pd.read_csv(recs_path)
    except Exception:
        recommendations = pd.DataFrame()

    engine = ProductRankingEngine()
    engine.fit(interactions, recommendations)
    rankings = engine.rank_all_categories(CATEGORY_PRODUCTS)

    if not rankings.empty:
        validate_ranking_scores(rankings)
        rankings.to_csv("/tmp/rankings.csv", index=False)

        category_names = {1: "Electronics", 2: "Accessories", 3: "Home & Kitchen", 4: "Fashion", 5: "Sports"}
        for cat_id, cat_name in category_names.items():
            cat_rankings = rankings[rankings["category_id"] == cat_id]
            if not cat_rankings.empty:
                cache_rankings(cat_name, cat_rankings.to_dict("records"))

    logger.info("Generated rankings for %d categories", len(CATEGORY_PRODUCTS))


with DAG(
    dag_id="ranking_generation_dag",
    default_args=default_args,
    description="Generate category product rankings",
    schedule="0 */6 * * *",
    catchup=False,
    tags=["rankings", "ml"],
) as dag:
    ranking_task = PythonOperator(
        task_id="generate_rankings",
        python_callable=generate_rankings,
        execution_timeout=timedelta(minutes=20),
    )
