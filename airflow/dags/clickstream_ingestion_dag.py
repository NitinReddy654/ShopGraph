"""ShopGraph Clickstream Ingestion DAG - Daily batch validation and staging load."""

import logging
import os
import sys
from datetime import datetime, timedelta

from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator
from airflow.providers.postgres.hooks.postgres import PostgresHook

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


def validate_clickstream(**kwargs):
    from data_quality.clickstream_validation import validate_clickstream_events

    pg_hook = PostgresHook(postgres_conn_id="postgres_default")
    df = pg_hook.get_pandas_df("SELECT * FROM stg_interactions WHERE ingested_at >= NOW() - INTERVAL '1 day'")
    if df.empty:
        logger.warning("No recent clickstream events to validate.")
        return 0
    validate_clickstream_events(df)
    return len(df)


def archive_to_minio(**kwargs):
    import boto3

    pg_hook = PostgresHook(postgres_conn_id="postgres_default")
    df = pg_hook.get_pandas_df("SELECT * FROM stg_interactions")
    if df.empty:
        return

    df.to_csv("/tmp/clickstream_archive.csv", index=False)
    s3 = boto3.client(
        "s3",
        endpoint_url=os.getenv("MINIO_ENDPOINT", "http://minio:9000"),
        aws_access_key_id=os.getenv("MINIO_ROOT_USER", "shopgraph"),
        aws_secret_access_key=os.getenv("MINIO_ROOT_PASSWORD", ""),
        region_name="us-east-1",
    )
    bucket = os.getenv("MINIO_BUCKET_RAW", "clickstream-raw")
    try:
        s3.head_bucket(Bucket=bucket)
    except Exception:
        s3.create_bucket(Bucket=bucket)
    s3.upload_file("/tmp/clickstream_archive.csv", bucket, f"archive/clickstream_{datetime.utcnow():%Y%m%d}.csv")
    logger.info("Archived clickstream to MinIO.")


with DAG(
    dag_id="clickstream_ingestion_dag",
    default_args=default_args,
    description="Validate and archive clickstream events",
    schedule="@daily",
    catchup=False,
    tags=["clickstream", "ingestion"],
) as dag:
    validate_task = PythonOperator(
        task_id="validate_clickstream",
        python_callable=validate_clickstream,
        execution_timeout=timedelta(minutes=10),
    )
    spark_task = BashOperator(
        task_id="build_interaction_matrix",
        bash_command="spark-submit --master local[2] /opt/spark_jobs/spark_build_interactions.py",
        execution_timeout=timedelta(minutes=30),
    )
    archive_task = PythonOperator(
        task_id="archive_to_minio",
        python_callable=archive_to_minio,
        execution_timeout=timedelta(minutes=10),
    )
    validate_task >> spark_task >> archive_task
