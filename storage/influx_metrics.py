"""
ShopGraph InfluxDB Recommendation Metrics
Author: Nitin Reddy Bommidi
"""

import logging
import os
from datetime import datetime

from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS

logger = logging.getLogger(__name__)

INFLUXDB_URL = os.getenv("INFLUXDB_URL", "http://influxdb:8086")
INFLUXDB_TOKEN = os.getenv("INFLUXDB_TOKEN", "")
INFLUXDB_ORG = os.getenv("INFLUXDB_ORG", "shopgraph-org")
INFLUXDB_BUCKET = os.getenv("INFLUXDB_BUCKET", "recommendation_metrics")


def get_write_api():
    client = InfluxDBClient(url=INFLUXDB_URL, token=INFLUXDB_TOKEN, org=INFLUXDB_ORG)
    return client.write_api(write_options=SYNCHRONOUS)


def write_recommendation_metric(customer_id: int, product_id: int, score: float, model_version: str = "v1"):
    write_api = get_write_api()
    point = (
        Point("recommendation_score")
        .tag("customer_id", str(customer_id))
        .tag("product_id", str(product_id))
        .tag("model_version", model_version)
        .field("score", score)
        .time(datetime.utcnow())
    )
    write_api.write(bucket=INFLUXDB_BUCKET, org=INFLUXDB_ORG, record=point)


def write_quality_metrics(metrics: dict, model_version: str = "v1"):
    write_api = get_write_api()
    for metric_name, value in metrics.items():
        point = (
            Point("recommendation_quality")
            .tag("model_version", model_version)
            .tag("metric", metric_name)
            .field("value", float(value))
            .time(datetime.utcnow())
        )
        write_api.write(bucket=INFLUXDB_BUCKET, org=INFLUXDB_ORG, record=point)
    logger.info("Wrote %d quality metrics to InfluxDB", len(metrics))
