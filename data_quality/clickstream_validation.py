"""
ShopGraph Data Quality Validation (Great Expectations-compatible)
Author: Nitin Reddy Bommidi
"""

import logging

import pandas as pd

logger = logging.getLogger(__name__)

VALID_EVENT_TYPES = {"view", "search", "click", "add_to_cart", "purchase", "wishlist"}


def _validate_with_ge(df: pd.DataFrame, checks: list) -> bool:
    """Attempt Great Expectations validation (v0.18 API used in Docker)."""
    try:
        import great_expectations as ge

        if not hasattr(ge, "from_pandas"):
            return False

        ge_df = ge.from_pandas(df)
        for name, column, kwargs in checks:
            method = kwargs.pop("_method", "expect_column_values_to_not_be_null")
            fn = getattr(ge_df, method)
            result = fn(column, **kwargs) if kwargs else fn(column)
            if not result["success"]:
                raise ValueError(f"Validation failed: {name}")
        return True
    except (ImportError, AttributeError, ValueError):
        raise
    except Exception:
        return False


def _pandas_validate_clickstream(df: pd.DataFrame) -> None:
    for col in ["event_id", "customer_id", "product_id", "event_type"]:
        if df[col].isnull().any():
            raise ValueError(f"Clickstream validation failed: null values in '{col}'")

    if not df["customer_id"].between(1001, 1010).all():
        raise ValueError("Clickstream validation failed: customer_id out of range")

    if not df["product_id"].between(101, 115).all():
        raise ValueError("Clickstream validation failed: product_id out of range")

    invalid_types = set(df["event_type"].unique()) - VALID_EVENT_TYPES
    if invalid_types:
        raise ValueError(f"Invalid event types found: {invalid_types}")

    if df["event_id"].duplicated().any():
        raise ValueError("Duplicate event_id values detected")


def validate_clickstream_events(df: pd.DataFrame) -> bool:
    """Validate clickstream events. Raises ValueError on failure."""
    logger.info("Validating %d clickstream events...", len(df))

    ge_checks = [
        ("event_id", "event_id", {"_method": "expect_column_values_to_not_be_null"}),
        ("customer_id", "customer_id", {"_method": "expect_column_values_to_not_be_null"}),
        ("product_id", "product_id", {"_method": "expect_column_values_to_not_be_null"}),
        ("event_type", "event_type", {"_method": "expect_column_values_to_not_be_null"}),
        (
            "customer_id range",
            "customer_id",
            {"_method": "expect_column_values_to_be_between", "min_value": 1001, "max_value": 1010},
        ),
        (
            "product_id range",
            "product_id",
            {"_method": "expect_column_values_to_be_between", "min_value": 101, "max_value": 115},
        ),
    ]

    try:
        if _validate_with_ge(df, ge_checks):
            logger.info("Clickstream validation passed (Great Expectations).")
            return True
    except ValueError:
        raise
    except Exception:
        pass

    _pandas_validate_clickstream(df)
    logger.info("Clickstream validation passed.")
    return True


def validate_recommendation_scores(df: pd.DataFrame) -> bool:
    """Validate recommendation score ranges."""
    if not df["recommendation_score"].between(0.0, 1.0).all():
        raise ValueError("Recommendation scores out of range [0, 1]")
    if not df["recommendation_rank"].between(1, 100).all():
        raise ValueError("Recommendation ranks out of valid range")
    logger.info("Recommendation score validation passed.")
    return True


def validate_ranking_scores(df: pd.DataFrame) -> bool:
    """Validate ranking score ranges."""
    if not df["ranking_score"].between(0.0, 1.0).all():
        raise ValueError("Ranking scores out of range [0, 1]")
    logger.info("Ranking score validation passed.")
    return True
