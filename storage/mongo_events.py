"""
ShopGraph MongoDB Event Store
Author: Nitin Reddy Bommidi
"""

import logging
import os
from datetime import datetime

from pymongo import MongoClient

logger = logging.getLogger(__name__)

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://mongodb:27017/")
MONGODB_DB = os.getenv("MONGODB_DB", "shopgraph_events")
COLLECTION = "clickstream_events"


def get_collection():
    client = MongoClient(MONGODB_URI)
    return client[MONGODB_DB][COLLECTION]


def store_event(event: dict):
    collection = get_collection()
    event["stored_at"] = datetime.utcnow()
    collection.insert_one(event)
    logger.debug("Stored event %s in MongoDB", event.get("event_id"))


def store_events_batch(events: list):
    collection = get_collection()
    for event in events:
        event["stored_at"] = datetime.utcnow()
    if events:
        collection.insert_many(events)
        logger.info("Stored %d events in MongoDB", len(events))


def get_recent_events(customer_id: int = None, limit: int = 100) -> list:
    collection = get_collection()
    query = {"customer_id": customer_id} if customer_id else {}
    return list(collection.find(query, {"_id": 0}).sort("stored_at", -1).limit(limit))


def get_event_count() -> int:
    return get_collection().count_documents({})
