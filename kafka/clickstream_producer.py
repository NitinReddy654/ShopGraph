#!/usr/bin/env python3
"""
ShopGraph Clickstream Event Producer
Simulates realistic e-commerce clickstream events to Kafka.
Author: Nitin Reddy Bommidi
"""

import json
import logging
import os
import random
import sys
import time
import uuid

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

KAFKA_BROKER = os.getenv("KAFKA_BROKER", "kafka:29092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "shopgraph.clickstream")
MESSAGE_FREQUENCY = float(os.getenv("MESSAGE_FREQUENCY", "0.5"))
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "5"))
ACKS_MODE = os.getenv("KAFKA_ACKS_MODE", "all")
MAX_RETRIES = int(os.getenv("KAFKA_PRODUCER_RETRIES", "5"))
RETRY_BACKOFF = int(os.getenv("KAFKA_PRODUCER_RETRY_BACKOFF", "5"))

CUSTOMER_IDS = list(range(1001, 1011))
PRODUCT_IDS = list(range(101, 116))
EVENT_TYPES = ["view", "search", "click", "add_to_cart", "purchase", "wishlist"]
SEARCH_QUERIES = ["wireless earbuds", "running shoes", "coffee maker", "yoga mat", "leather bag", "webcam", "cookware"]

EVENT_WEIGHTS = {
    "view": 40,
    "search": 15,
    "click": 20,
    "add_to_cart": 10,
    "wishlist": 8,
    "purchase": 7,
}


def create_producer():
    from kafka import KafkaProducer
    from kafka.errors import NoBrokersAvailable

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            producer = KafkaProducer(
                bootstrap_servers=[KAFKA_BROKER],
                value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                key_serializer=lambda k: str(k).encode("utf-8"),
                acks=ACKS_MODE,
                retries=3,
                linger_ms=10,
            )
            logger.info("Connected to Kafka broker: %s", KAFKA_BROKER)
            return producer
        except NoBrokersAvailable:
            logger.warning("Kafka unavailable (attempt %d/%d). Retrying...", attempt, MAX_RETRIES)
            time.sleep(RETRY_BACKOFF)

    logger.error("Failed to connect to Kafka after %d attempts.", MAX_RETRIES)
    sys.exit(1)


def create_topic(topic_name: str):
    from kafka import KafkaAdminClient
    from kafka.admin import NewTopic
    from kafka.errors import TopicAlreadyExistsError

    try:
        admin = KafkaAdminClient(bootstrap_servers=KAFKA_BROKER)
        if topic_name not in admin.list_topics():
            admin.create_topics([NewTopic(name=topic_name, num_partitions=3, replication_factor=1)])
            logger.info("Created topic: %s", topic_name)
        admin.close()
    except TopicAlreadyExistsError:
        pass


def generate_event() -> dict:
    customer_id = random.choice(CUSTOMER_IDS)
    product_id = random.choice(PRODUCT_IDS)
    event_type = random.choices(list(EVENT_WEIGHTS.keys()), weights=list(EVENT_WEIGHTS.values()), k=1)[0]

    event = {
        "event_id": str(uuid.uuid4()),
        "customer_id": customer_id,
        "product_id": product_id,
        "session_id": str(uuid.uuid4())[:8],
        "event_type": event_type,
        "event_timestamp": int(time.time()),
    }

    if event_type == "search":
        event["search_query"] = random.choice(SEARCH_QUERIES)

    return event


def produce_messages():
    producer = create_producer()
    create_topic(KAFKA_TOPIC)
    logger.info("Producing clickstream events to topic: %s", KAFKA_TOPIC)

    batch = []
    total = 0

    try:
        while True:
            event = generate_event()
            batch.append(event)

            if len(batch) >= BATCH_SIZE:
                for msg in batch:
                    producer.send(KAFKA_TOPIC, key=msg["customer_id"], value=msg)
                producer.flush()
                total += len(batch)
                logger.info("Sent batch of %d events (total: %d)", len(batch), total)
                batch.clear()

            time.sleep(MESSAGE_FREQUENCY)

    except KeyboardInterrupt:
        logger.info("Producer stopped.")
    finally:
        if batch:
            for msg in batch:
                producer.send(KAFKA_TOPIC, key=msg["customer_id"], value=msg)
            producer.flush()
            total += len(batch)
        producer.close()
        logger.info("Total events sent: %d", total)


if __name__ == "__main__":
    produce_messages()
