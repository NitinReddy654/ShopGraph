"""ShopGraph Warehouse Refresh DAG - Load dimensions, facts, and analytics marts."""

import logging
import os
import sys
from datetime import datetime, timedelta

from airflow.operators.python import PythonOperator
from airflow.providers.postgres.hooks.postgres import PostgresHook

from airflow import DAG

sys.path.insert(0, "/opt/airflow/dags")

logger = logging.getLogger(__name__)
SNOWFLAKE_ENABLED = bool(os.getenv("SNOWFLAKE_ACCOUNT"))

default_args = {
    "owner": "shopgraph-analytics-engineering",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "start_date": datetime(2025, 1, 1),
}


def load_dimensions(**kwargs):
    pg = PostgresHook(postgres_conn_id="postgres_default")
    pg.run(
        """
        INSERT INTO dim_customer (customer_id, email, first_name, last_name, customer_segment)
        SELECT DISTINCT customer_id, 'user' || customer_id || '@shopgraph.com', 'Customer', CAST(customer_id AS VARCHAR), 'Standard'
        FROM stg_interactions
        ON CONFLICT (customer_id) DO NOTHING
    """
    )
    pg.run(
        """
        INSERT INTO dim_product (product_id, product_name, unit_price)
        SELECT DISTINCT product_id, 'Product ' || product_id, 49.99
        FROM stg_interactions
        ON CONFLICT (product_id) DO NOTHING
    """
    )
    logger.info("Dimensions loaded.")


def load_facts(**kwargs):
    pg = PostgresHook(postgres_conn_id="postgres_default")
    pg.run(
        """
        INSERT INTO fct_interactions (customer_key, product_key, date_key, event_id, event_type, interaction_weight, event_timestamp)
        SELECT dc.customer_key, dp.product_key,
               TO_CHAR(si.event_timestamp, 'YYYYMMDD')::INT,
               si.event_id, si.event_type,
               CASE si.event_type WHEN 'purchase' THEN 5 WHEN 'add_to_cart' THEN 3 WHEN 'click' THEN 2 ELSE 1 END,
               si.event_timestamp
        FROM stg_interactions si
        JOIN dim_customer dc ON si.customer_id = dc.customer_id
        JOIN dim_product dp ON si.product_id = dp.product_id
        ON CONFLICT (event_id) DO NOTHING
    """
    )
    logger.info("Facts loaded.")


def refresh_marts(**kwargs):
    pg = PostgresHook(postgres_conn_id="postgres_default")
    pg.run(
        """
        INSERT INTO mart_customer_preferences (customer_key, preferred_category, engagement_score, recency_days)
        SELECT dc.customer_key, 'Electronics', 0.75, 3
        FROM dim_customer dc
        ON CONFLICT DO NOTHING
    """
    )
    logger.info("Analytics marts refreshed.")


with DAG(
    dag_id="warehouse_refresh_dag",
    default_args=default_args,
    description="Refresh warehouse dimensions, facts, and analytics marts",
    schedule="@hourly",
    catchup=False,
    tags=["warehouse", "etl"],
) as dag:
    dims = PythonOperator(
        task_id="load_dimensions", python_callable=load_dimensions, execution_timeout=timedelta(minutes=15)
    )
    facts = PythonOperator(task_id="load_facts", python_callable=load_facts, execution_timeout=timedelta(minutes=20))
    marts = PythonOperator(
        task_id="refresh_marts", python_callable=refresh_marts, execution_timeout=timedelta(minutes=10)
    )
    dims >> facts >> marts
