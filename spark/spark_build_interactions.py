"""
ShopGraph Spark Batch Job - Build Customer-Product Interaction Matrix
Reads staging interactions and produces weighted interaction graph datasets.
Author: Nitin Reddy Bommidi
"""

import logging
import os
import sys

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, count
from pyspark.sql.functions import max as spark_max
from pyspark.sql.functions import sum as spark_sum
from pyspark.sql.functions import when

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

POSTGRES_HOST = os.getenv("POSTGRES_HOST", "postgres")
POSTGRES_PORT = os.getenv("POSTGRES_PORT", "5432")
POSTGRES_DB = os.getenv("POSTGRES_DB", "shopgraph_warehouse")
POSTGRES_USER = os.getenv("POSTGRES_USER", "shopgraph_user")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "")
MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT", "http://minio:9000")
MINIO_ACCESS_KEY = os.getenv("MINIO_ROOT_USER", "shopgraph")
MINIO_SECRET_KEY = os.getenv("MINIO_ROOT_PASSWORD", "")
OUTPUT_PATH = "s3a://clickstream-processed/interaction_matrix/"

WEIGHT_MAP = {
    "view": int(os.getenv("INTERACTION_WEIGHT_VIEW", "1")),
    "search": int(os.getenv("INTERACTION_WEIGHT_CLICK", "2")),
    "click": int(os.getenv("INTERACTION_WEIGHT_CLICK", "2")),
    "add_to_cart": int(os.getenv("INTERACTION_WEIGHT_CART", "3")),
    "wishlist": int(os.getenv("INTERACTION_WEIGHT_WISHLIST", "3")),
    "purchase": int(os.getenv("INTERACTION_WEIGHT_PURCHASE", "5")),
}


def main():
    try:
        spark = (
            SparkSession.builder.appName("ShopGraphInteractionMatrix")
            .config("spark.hadoop.fs.s3a.endpoint", MINIO_ENDPOINT)
            .config("spark.hadoop.fs.s3a.access.key", MINIO_ACCESS_KEY)
            .config("spark.hadoop.fs.s3a.secret.key", MINIO_SECRET_KEY)
            .config("spark.hadoop.fs.s3a.path.style.access", "true")
            .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem")
            .getOrCreate()
        )

        jdbc_url = f"jdbc:postgresql://{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"
        jdbc_props = {"user": POSTGRES_USER, "password": POSTGRES_PASSWORD, "driver": "org.postgresql.Driver"}

        logger.info("Reading staging interactions from PostgreSQL...")
        interactions = spark.read.jdbc(jdbc_url, "stg_interactions", properties=jdbc_props)

        weight_expr = when(col("event_type") == "view", WEIGHT_MAP["view"])
        for event_type, weight in WEIGHT_MAP.items():
            weight_expr = weight_expr.when(col("event_type") == event_type, weight)
        weight_expr = weight_expr.otherwise(1)

        interaction_matrix = (
            interactions.withColumn("interaction_weight", weight_expr)
            .groupBy("customer_id", "product_id")
            .agg(
                spark_sum("interaction_weight").alias("total_weight"),
                count("*").alias("event_count"),
                spark_max("event_timestamp").alias("last_interaction"),
            )
        )

        row_count = interaction_matrix.count()
        logger.info("Built interaction matrix with %d user-product pairs", row_count)

        interaction_matrix.write.mode("overwrite").parquet(OUTPUT_PATH)
        logger.info("Interaction matrix written to %s", OUTPUT_PATH)

        spark.stop()

    except Exception as e:
        logger.error("Interaction matrix build failed: %s", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
