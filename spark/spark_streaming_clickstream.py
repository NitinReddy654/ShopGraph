"""
ShopGraph Spark Structured Streaming - Clickstream Ingestion
Kafka -> Parse -> Validate -> MinIO (Parquet) -> PostgreSQL staging
Author: Nitin Reddy Bommidi
"""

import logging
import os
import sys

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, current_timestamp, from_json, to_date
from pyspark.sql.types import IntegerType, LongType, StringType, StructField, StructType

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

KAFKA_BROKER = os.getenv("KAFKA_BROKER", "kafka:29092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "shopgraph.clickstream")
MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT", "http://minio:9000")
MINIO_ACCESS_KEY = os.getenv("MINIO_ROOT_USER", "shopgraph")
MINIO_SECRET_KEY = os.getenv("MINIO_ROOT_PASSWORD", "")
RAW_PATH = "s3a://clickstream-raw/events/"
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "postgres")
POSTGRES_PORT = os.getenv("POSTGRES_PORT", "5432")
POSTGRES_DB = os.getenv("POSTGRES_DB", "shopgraph_warehouse")
POSTGRES_USER = os.getenv("POSTGRES_USER", "shopgraph_user")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "")

EVENT_SCHEMA = StructType(
    [
        StructField("event_id", StringType(), False),
        StructField("customer_id", IntegerType(), False),
        StructField("product_id", IntegerType(), False),
        StructField("session_id", StringType(), True),
        StructField("event_type", StringType(), False),
        StructField("search_query", StringType(), True),
        StructField("event_timestamp", LongType(), False),
    ]
)

VALID_EVENT_TYPES = {"view", "search", "click", "add_to_cart", "purchase", "wishlist"}


def save_to_postgres(batch_df, batch_id):
    try:
        if batch_df.rdd.isEmpty():
            return
        row_count = batch_df.count()
        logger.info("Writing batch %d to PostgreSQL (%d rows)", batch_id, row_count)
        (
            batch_df.write.format("jdbc")
            .option("url", f"jdbc:postgresql://{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}")
            .option("dbtable", "stg_interactions")
            .option("user", POSTGRES_USER)
            .option("password", POSTGRES_PASSWORD)
            .option("driver", "org.postgresql.Driver")
            .mode("append")
            .save()
        )
    except Exception as e:
        logger.error("Failed to write batch %d: %s", batch_id, e)


def main():
    try:
        spark = (
            SparkSession.builder.appName("ShopGraphClickstreamStreaming")
            .config("spark.hadoop.fs.s3a.endpoint", MINIO_ENDPOINT)
            .config("spark.hadoop.fs.s3a.access.key", MINIO_ACCESS_KEY)
            .config("spark.hadoop.fs.s3a.secret.key", MINIO_SECRET_KEY)
            .config("spark.hadoop.fs.s3a.path.style.access", "true")
            .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem")
            .getOrCreate()
        )

        logger.info("Starting clickstream streaming from topic: %s", KAFKA_TOPIC)

        raw = (
            spark.readStream.format("kafka")
            .option("kafka.bootstrap.servers", KAFKA_BROKER)
            .option("subscribe", KAFKA_TOPIC)
            .option("startingOffsets", "latest")
            .option("failOnDataLoss", "false")
            .load()
        )

        parsed = raw.select(from_json(col("value").cast("string"), EVENT_SCHEMA).alias("data")).select("data.*")

        cleaned = (
            parsed.filter(
                col("event_id").isNotNull()
                & col("customer_id").isNotNull()
                & col("product_id").isNotNull()
                & col("event_type").isNotNull()
            )
            .withColumn("ingested_at", current_timestamp())
            .withColumn("event_date", to_date((col("event_timestamp")).cast("timestamp")))
        )

        # Write raw events to MinIO as Parquet
        (
            cleaned.writeStream.format("parquet")
            .option("checkpointLocation", "/opt/spark_checkpoints/clickstream_raw")
            .option("path", RAW_PATH)
            .partitionBy("event_type", "event_date")
            .outputMode("append")
            .queryName("clickstream_to_minio")
            .start()
        )

        # Write to PostgreSQL staging
        staging_df = cleaned.select(
            col("event_id"),
            col("customer_id"),
            col("product_id"),
            col("session_id"),
            col("event_type"),
            col("search_query"),
            col("event_timestamp").cast("timestamp").alias("event_timestamp"),
        )

        (
            staging_df.writeStream.foreachBatch(save_to_postgres)
            .outputMode("append")
            .option("checkpointLocation", "/opt/spark_checkpoints/clickstream_pg")
            .queryName("clickstream_to_postgres")
            .start()
        )

        logger.info("Clickstream streaming job started.")
        spark.streams.awaitAnyTermination()

    except Exception as e:
        logger.error("Streaming failed: %s", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
