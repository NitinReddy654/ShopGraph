"""
Snowflake Data Warehouse Connector for ShopGraph.
Author: Nitin Reddy Bommidi
"""

import logging
import os

import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

SNOWFLAKE_ACCOUNT = os.getenv("SNOWFLAKE_ACCOUNT", "")
SNOWFLAKE_USER = os.getenv("SNOWFLAKE_USER", "")
SNOWFLAKE_PASSWORD = os.getenv("SNOWFLAKE_PASSWORD", "")
SNOWFLAKE_WAREHOUSE = os.getenv("SNOWFLAKE_WAREHOUSE", "SHOPGRAPH_WH")
SNOWFLAKE_DATABASE = os.getenv("SNOWFLAKE_DATABASE", "SHOPGRAPH_DB")
SNOWFLAKE_SCHEMA = os.getenv("SNOWFLAKE_SCHEMA", "ANALYTICS")
SNOWFLAKE_ROLE = os.getenv("SNOWFLAKE_ROLE", "SHOPGRAPH_ROLE")


def is_configured() -> bool:
    return bool(SNOWFLAKE_ACCOUNT and SNOWFLAKE_USER)


def get_connection():
    import snowflake.connector

    if not is_configured():
        raise RuntimeError("Snowflake not configured. Set SNOWFLAKE_ACCOUNT, SNOWFLAKE_USER, SNOWFLAKE_PASSWORD.")

    conn = snowflake.connector.connect(
        account=SNOWFLAKE_ACCOUNT,
        user=SNOWFLAKE_USER,
        password=SNOWFLAKE_PASSWORD,
        warehouse=SNOWFLAKE_WAREHOUSE,
        database=SNOWFLAKE_DATABASE,
        schema=SNOWFLAKE_SCHEMA,
        role=SNOWFLAKE_ROLE,
        login_timeout=30,
    )
    logger.info("Connected to Snowflake: %s.%s", SNOWFLAKE_DATABASE, SNOWFLAKE_SCHEMA)
    return conn


def execute_sql(sql, params=None):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        return cursor
    finally:
        conn.close()


def query_to_dataframe(sql, params=None) -> pd.DataFrame:
    conn = get_connection()
    try:
        return pd.read_sql(sql, conn, params=params)
    finally:
        conn.close()


def load_dataframe(df: pd.DataFrame, table_name: str, overwrite: bool = False) -> int:
    from snowflake.connector.pandas_tools import write_pandas

    conn = get_connection()
    try:
        _, _, nrows, _ = write_pandas(
            conn=conn,
            df=df,
            table_name=table_name.upper(),
            database=SNOWFLAKE_DATABASE,
            schema=SNOWFLAKE_SCHEMA,
            overwrite=overwrite,
            auto_create_table=False,
        )
        logger.info("Loaded %d rows into %s", nrows, table_name)
        return nrows
    finally:
        conn.close()


def check_connection() -> bool:
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT CURRENT_VERSION()")
        version = cursor.fetchone()[0]
        conn.close()
        logger.info("Snowflake connected. Version: %s", version)
        return True
    except Exception as e:
        logger.error("Snowflake connection failed: %s", e)
        return False
