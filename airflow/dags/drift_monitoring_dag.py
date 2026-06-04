"""ShopGraph Drift Monitoring DAG - Monitor recommendation quality degradation."""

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
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
    "start_date": datetime(2025, 1, 1),
}


def monitor_drift(**kwargs):
    from ml.drift_monitor import detect_popularity_drift, detect_quality_drift, load_baseline_metrics
    from ml.feature_pipeline import load_interactions
    from storage.influx_metrics import write_quality_metrics

    baseline = load_baseline_metrics()
    current_metrics = baseline  # In production, compute from latest evaluation

    quality_report = detect_quality_drift(current_metrics, baseline)
    interactions = load_interactions()
    popularity_report = detect_popularity_drift(interactions)

    if quality_report["drift_detected"]:
        logger.warning("Quality drift detected: %s", quality_report["drifts"])
    if popularity_report["popularity_drift_detected"]:
        logger.warning("Popularity drift detected: %s", popularity_report["shifted_products"])

    write_quality_metrics(current_metrics)
    logger.info("Drift monitoring complete.")


with DAG(
    dag_id="drift_monitoring_dag",
    default_args=default_args,
    description="Monitor recommendation quality and popularity drift",
    schedule="@daily",
    catchup=False,
    tags=["drift", "monitoring", "ml"],
) as dag:
    drift_task = PythonOperator(
        task_id="monitor_drift",
        python_callable=monitor_drift,
        execution_timeout=timedelta(minutes=15),
    )
