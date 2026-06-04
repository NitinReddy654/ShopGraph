"""
ShopGraph MinIO Data Lake Integration
Author: Nitin Reddy Bommidi
"""

import logging
import os

import boto3

logger = logging.getLogger(__name__)

MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT", "http://minio:9000")
MINIO_ACCESS_KEY = os.getenv("MINIO_ROOT_USER", "shopgraph")
MINIO_SECRET_KEY = os.getenv("MINIO_ROOT_PASSWORD", "")
BUCKET_RAW = os.getenv("MINIO_BUCKET_RAW", "clickstream-raw")
BUCKET_PROCESSED = os.getenv("MINIO_BUCKET_PROCESSED", "clickstream-processed")
BUCKET_MODELS = os.getenv("MINIO_BUCKET_MODELS", "recommendation-models")


def get_s3_client():
    return boto3.client(
        "s3",
        endpoint_url=MINIO_ENDPOINT,
        aws_access_key_id=MINIO_ACCESS_KEY,
        aws_secret_access_key=MINIO_SECRET_KEY,
        region_name="us-east-1",
    )


def ensure_buckets():
    client = get_s3_client()
    for bucket in [BUCKET_RAW, BUCKET_PROCESSED, BUCKET_MODELS]:
        try:
            client.head_bucket(Bucket=bucket)
        except Exception:
            client.create_bucket(Bucket=bucket)
            logger.info("Created bucket: %s", bucket)


def upload_file(local_path: str, bucket: str, key: str):
    client = get_s3_client()
    client.upload_file(local_path, bucket, key)
    logger.info("Uploaded %s to s3://%s/%s", local_path, bucket, key)


def list_objects(bucket: str, prefix: str = "") -> list:
    client = get_s3_client()
    response = client.list_objects_v2(Bucket=bucket, Prefix=prefix)
    return [obj["Key"] for obj in response.get("Contents", [])]
