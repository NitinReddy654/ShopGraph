"""
ShopGraph MLflow Utilities
Author: Nitin Reddy Bommidi
"""

import logging
import os
from datetime import datetime

logger = logging.getLogger(__name__)

MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://mlflow:5000")
MLFLOW_EXPERIMENT = os.getenv("MLFLOW_EXPERIMENT_NAME", "shopgraph_recommendations")


def get_experiment_name() -> str:
    return MLFLOW_EXPERIMENT


def start_training_run(model_type: str, params: dict):
    import mlflow

    mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
    mlflow.set_experiment(MLFLOW_EXPERIMENT)
    run = mlflow.start_run(run_name=f"{model_type}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}")
    mlflow.log_param("model_type", model_type)
    for key, value in params.items():
        mlflow.log_param(key, value)
    return run


def log_metrics(metrics: dict):
    import mlflow

    for key, value in metrics.items():
        mlflow.log_metric(key, value)


def log_model(model, artifact_path: str, model_type: str = "sklearn"):
    import mlflow

    if model_type == "sklearn":
        import mlflow.sklearn

        mlflow.sklearn.log_model(model, artifact_path)
    logger.info("Model logged to MLflow: %s", artifact_path)


def end_run():
    import mlflow

    mlflow.end_run()
