"""ShopGraph Feature Generation DAG - Build user/product features and interaction matrix."""

import logging
import sys
from datetime import datetime, timedelta

from airflow.operators.python import PythonOperator

from airflow import DAG

sys.path.insert(0, "/opt/airflow/dags")

logger = logging.getLogger(__name__)

default_args = {
    "owner": "shopgraph-data-engineering",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "start_date": datetime(2025, 1, 1),
}


def generate_features(**kwargs):
    from ml.feature_pipeline import (
        build_category_affinity,
        build_interaction_matrix,
        build_product_features,
        build_user_features,
        load_interactions,
    )

    interactions = load_interactions()
    if interactions.empty:
        logger.warning("No interactions available for feature generation.")
        return

    user_feats = build_user_features(interactions)
    product_feats = build_product_features(interactions)
    matrix = build_interaction_matrix(interactions)

    product_categories = {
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
    affinity = build_category_affinity(interactions, product_categories)

    user_feats.to_csv("/tmp/user_features.csv", index=False)
    product_feats.to_csv("/tmp/product_features.csv", index=False)
    matrix.to_csv("/tmp/interaction_matrix.csv", index=False)
    affinity.to_csv("/tmp/category_affinity.csv", index=False)

    logger.info(
        "Features generated: users=%d, products=%d, matrix=%d", len(user_feats), len(product_feats), len(matrix)
    )


with DAG(
    dag_id="feature_generation_dag",
    default_args=default_args,
    description="Generate recommendation features from clickstream data",
    schedule="@daily",
    catchup=False,
    tags=["features", "ml"],
) as dag:
    feature_task = PythonOperator(
        task_id="generate_features",
        python_callable=generate_features,
        execution_timeout=timedelta(minutes=20),
    )
