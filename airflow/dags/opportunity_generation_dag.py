"""ShopGraph Opportunity Generation DAG - Generate prescriptive business recommendations."""

import logging
import sys
from datetime import datetime, timedelta

from airflow.operators.python import PythonOperator
from airflow.providers.postgres.hooks.postgres import PostgresHook

from airflow import DAG

sys.path.insert(0, "/opt/airflow/dags")

logger = logging.getLogger(__name__)

default_args = {
    "owner": "shopgraph-analytics-engineering",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
    "start_date": datetime(2025, 1, 1),
}


def generate_opportunities(**kwargs):
    import pandas as pd

    from ml.opportunity_engine import generate_opportunities as gen_opps

    pg = PostgresHook(postgres_conn_id="postgres_default")
    prefs = pg.get_pandas_df("SELECT * FROM mart_customer_preferences LIMIT 100")
    product_feats = pd.DataFrame({"product_id": range(101, 116), "popularity_score": [0.8] * 15})
    affinity = pd.DataFrame()

    opportunities = gen_opps(prefs, product_feats, affinity)

    if not opportunities.empty:
        for _, row in opportunities.iterrows():
            pg.run(
                """
                INSERT INTO mart_recommendation_opportunities
                (customer_segment, opportunity_category, opportunity_type, priority, explanation, estimated_revenue_impact, target_product_count)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
                parameters=(
                    row["customer_segment"],
                    row["opportunity_category"],
                    row["opportunity_type"],
                    row["priority"],
                    row["explanation"],
                    row["estimated_revenue_impact"],
                    row["target_product_count"],
                ),
            )

    logger.info("Generated %d opportunities", len(opportunities))


with DAG(
    dag_id="opportunity_generation_dag",
    default_args=default_args,
    description="Generate prescriptive recommendation opportunities",
    schedule="@daily",
    catchup=False,
    tags=["opportunities", "analytics"],
) as dag:
    opp_task = PythonOperator(
        task_id="generate_opportunities",
        python_callable=generate_opportunities,
        execution_timeout=timedelta(minutes=15),
    )
