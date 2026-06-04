"""ShopGraph data validation tests."""

import os
import sys

import pandas as pd
import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)

from data_quality.clickstream_validation import (
    validate_clickstream_events,
    validate_ranking_scores,
    validate_recommendation_scores,
)


def test_valid_clickstream_passes():
    df = pd.DataFrame(
        {
            "event_id": ["e1", "e2"],
            "customer_id": [1001, 1002],
            "product_id": [101, 102],
            "event_type": ["view", "purchase"],
        }
    )
    assert validate_clickstream_events(df) is True


def test_invalid_event_type_fails():
    df = pd.DataFrame(
        {
            "event_id": ["e1"],
            "customer_id": [1001],
            "product_id": [101],
            "event_type": ["invalid_type"],
        }
    )
    with pytest.raises(ValueError, match="Invalid event types"):
        validate_clickstream_events(df)


def test_duplicate_event_id_fails():
    df = pd.DataFrame(
        {
            "event_id": ["e1", "e1"],
            "customer_id": [1001, 1002],
            "product_id": [101, 102],
            "event_type": ["view", "click"],
        }
    )
    with pytest.raises(ValueError, match="Duplicate"):
        validate_clickstream_events(df)


def test_recommendation_scores_valid():
    df = pd.DataFrame({"recommendation_score": [0.5, 0.8], "recommendation_rank": [1, 2]})
    assert validate_recommendation_scores(df) is True


def test_ranking_scores_valid():
    df = pd.DataFrame({"ranking_score": [0.9, 0.7]})
    assert validate_ranking_scores(df) is True
