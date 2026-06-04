"""
ShopGraph Redis Recommendation Serving Layer
Author: Nitin Reddy Bommidi
"""

import json
import logging
import os
from typing import List, Optional

import redis

logger = logging.getLogger(__name__)

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_TTL = int(os.getenv("REDIS_RECOMMENDATION_TTL", "3600"))


def get_redis_client() -> redis.Redis:
    return redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)


def cache_recommendations(customer_id: int, recommendations: List[dict], ttl: int = REDIS_TTL):
    client = get_redis_client()
    key = f"recs:user:{customer_id}"
    client.setex(key, ttl, json.dumps(recommendations))
    logger.info("Cached %d recommendations for customer %d", len(recommendations), customer_id)


def get_recommendations(customer_id: int) -> Optional[List[dict]]:
    client = get_redis_client()
    data = client.get(f"recs:user:{customer_id}")
    return json.loads(data) if data else None


def cache_similar_products(product_id: int, similar: List[dict], ttl: int = REDIS_TTL):
    client = get_redis_client()
    key = f"recs:similar:{product_id}"
    client.setex(key, ttl, json.dumps(similar))


def get_similar_products(product_id: int) -> Optional[List[dict]]:
    client = get_redis_client()
    data = client.get(f"recs:similar:{product_id}")
    return json.loads(data) if data else None


def cache_rankings(category: str, rankings: List[dict], ttl: int = REDIS_TTL):
    client = get_redis_client()
    key = f"recs:rankings:{category.lower()}"
    client.setex(key, ttl, json.dumps(rankings))


def get_rankings(category: str) -> Optional[List[dict]]:
    client = get_redis_client()
    data = client.get(f"recs:rankings:{category.lower()}")
    return json.loads(data) if data else None


def cache_customer_preferences(customer_id: int, preferences: dict, ttl: int = REDIS_TTL):
    client = get_redis_client()
    key = f"recs:prefs:{customer_id}"
    client.setex(key, ttl, json.dumps(preferences))


def get_customer_preferences(customer_id: int) -> Optional[dict]:
    client = get_redis_client()
    data = client.get(f"recs:prefs:{customer_id}")
    return json.loads(data) if data else None
