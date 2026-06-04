"""ShopGraph clickstream producer tests."""

import os
import sys

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "kafka"))

from clickstream_producer import EVENT_TYPES, EVENT_WEIGHTS, generate_event


def test_event_types_valid():
    assert "view" in EVENT_TYPES
    assert "purchase" in EVENT_TYPES
    assert "add_to_cart" in EVENT_TYPES
    assert "wishlist" in EVENT_TYPES


def test_event_weights_positive():
    for event_type, weight in EVENT_WEIGHTS.items():
        assert weight > 0


def test_generate_event_structure():
    event = generate_event()
    assert "event_id" in event
    assert "customer_id" in event
    assert "product_id" in event
    assert "event_type" in event
    assert "event_timestamp" in event
    assert event["event_type"] in EVENT_TYPES


def test_generate_event_customer_range():
    event = generate_event()
    assert 1001 <= event["customer_id"] <= 1010


def test_generate_event_product_range():
    event = generate_event()
    assert 101 <= event["product_id"] <= 115
