"""
ShopGraph Elasticsearch Analytics
Author: Nitin Reddy Bommidi
"""

import logging
import os
from datetime import datetime

from elasticsearch import Elasticsearch

logger = logging.getLogger(__name__)

ELASTICSEARCH_URL = os.getenv("ELASTICSEARCH_URL", "http://elasticsearch:9200")
ELASTICSEARCH_INDEX = os.getenv("ELASTICSEARCH_INDEX", "shopgraph-analytics")


def get_client() -> Elasticsearch:
    return Elasticsearch(ELASTICSEARCH_URL)


def ensure_index():
    client = get_client()
    if not client.indices.exists(index=ELASTICSEARCH_INDEX):
        client.indices.create(
            index=ELASTICSEARCH_INDEX,
            body={
                "mappings": {
                    "properties": {
                        "event_type": {"type": "keyword"},
                        "customer_id": {"type": "integer"},
                        "product_id": {"type": "integer"},
                        "search_query": {"type": "text"},
                        "category": {"type": "keyword"},
                        "timestamp": {"type": "date"},
                        "recommendation_score": {"type": "float"},
                    }
                }
            },
        )
        logger.info("Created Elasticsearch index: %s", ELASTICSEARCH_INDEX)


def index_event(event: dict):
    client = get_client()
    ensure_index()
    event["timestamp"] = event.get("event_timestamp", datetime.utcnow().isoformat())
    client.index(index=ELASTICSEARCH_INDEX, document=event)


def search_trends(query: str, size: int = 20) -> list:
    client = get_client()
    ensure_index()
    result = client.search(
        index=ELASTICSEARCH_INDEX,
        body={"query": {"multi_match": {"query": query, "fields": ["search_query", "category"]}}, "size": size},
    )
    return [hit["_source"] for hit in result["hits"]["hits"]]


def get_popularity_stats() -> dict:
    client = get_client()
    ensure_index()
    result = client.search(
        index=ELASTICSEARCH_INDEX,
        body={
            "size": 0,
            "aggs": {
                "by_product": {"terms": {"field": "product_id", "size": 20}},
                "by_event_type": {"terms": {"field": "event_type", "size": 10}},
            },
        },
    )
    return result.get("aggregations", {})
