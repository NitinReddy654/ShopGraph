"""ShopGraph Recommendation Training DAG - Train CF model and log to MLflow."""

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
    "retry_delay": timedelta(minutes=10),
    "start_date": datetime(2025, 1, 1),
}


def train_recommendation_model(**kwargs):
    from ml.collaborative_filtering import CollaborativeFilteringEngine
    from ml.evaluation import evaluate_recommendations
    from ml.feature_pipeline import build_interaction_matrix, load_interactions
    from ml.mlflow_utils import end_run, log_metrics, log_model, start_training_run

    interactions = load_interactions()
    if interactions.empty:
        logger.warning("No interactions for training.")
        return

    matrix = build_interaction_matrix(interactions)
    engine = CollaborativeFilteringEngine()
    engine.fit(matrix)

    start_training_run("collaborative_filtering", {"n_components": 10, "top_n": 10})
    recommendations = engine.generate_all_recommendations()

    test_interactions = interactions.sample(frac=0.2, random_state=42)
    metrics = evaluate_recommendations(recommendations, test_interactions, catalog_size=15)
    log_metrics(metrics)

    import joblib

    joblib.dump(engine, "/tmp/cf_model.pkl")
    log_model(engine, "collaborative_filtering_model")
    end_run()

    recommendations.to_csv("/tmp/recommendations.csv", index=False)
    logger.info("Training complete. Metrics: %s", metrics)


with DAG(
    dag_id="recommendation_training_dag",
    default_args=default_args,
    description="Train collaborative filtering recommendation model",
    schedule="@daily",
    catchup=False,
    tags=["recommendations", "training", "mlflow"],
) as dag:
    train_task = PythonOperator(
        task_id="train_cf_model",
        python_callable=train_recommendation_model,
        execution_timeout=timedelta(minutes=45),
    )
