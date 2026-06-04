"""
ShopGraph Recommendation Opportunity Engine
Prescriptive analytics: identify cross-sell and upsell opportunities.
Author: Nitin Reddy Bommidi
"""

import logging
from datetime import datetime

import pandas as pd

logger = logging.getLogger(__name__)

CATEGORY_NAMES = {1: "Electronics", 2: "Accessories", 3: "Home & Kitchen", 4: "Fashion", 5: "Sports"}

OPPORTUNITY_RULES = [
    {
        "segment": "Premium",
        "source_category": 1,
        "target_category": 2,
        "type": "cross_sell",
        "category_label": "Cross-Sell Accessories",
        "explanation": "Premium electronics buyers show high affinity for complementary accessories",
        "priority": "high",
        "revenue_multiplier": 1.5,
    },
    {
        "segment": "VIP",
        "source_category": 5,
        "target_category": 1,
        "type": "cross_sell",
        "category_label": "Cross-Sell Fitness Tech",
        "explanation": "VIP sports buyers frequently purchase fitness tracking devices",
        "priority": "high",
        "revenue_multiplier": 2.0,
    },
    {
        "segment": "Standard",
        "source_category": 3,
        "target_category": 4,
        "type": "upsell",
        "category_label": "Upsell Home Decor",
        "explanation": "Home & Kitchen buyers respond well to fashion cross-promotions",
        "priority": "medium",
        "revenue_multiplier": 1.2,
    },
]


def generate_opportunities(
    customer_preferences: pd.DataFrame,
    product_features: pd.DataFrame,
    category_affinity: pd.DataFrame,
) -> pd.DataFrame:
    """Generate business recommendation opportunities from preference data."""
    opportunities = []

    for rule in OPPORTUNITY_RULES:
        segment_customers = (
            customer_preferences[customer_preferences.get("customer_segment", "Standard") == rule["segment"]]
            if "customer_segment" in customer_preferences.columns
            else customer_preferences
        )

        if segment_customers.empty:
            continue

        avg_aov = segment_customers.get("avg_order_value", pd.Series([50.0])).mean()
        target_count = len(segment_customers)
        estimated_impact = round(avg_aov * rule["revenue_multiplier"] * target_count * 0.1, 2)

        opportunities.append(
            {
                "customer_segment": rule["segment"],
                "opportunity_category": rule["category_label"],
                "opportunity_type": rule["type"],
                "priority": rule["priority"],
                "explanation": rule["explanation"],
                "estimated_revenue_impact": estimated_impact,
                "target_product_count": target_count,
                "generated_at": datetime.utcnow(),
            }
        )

    df = pd.DataFrame(opportunities)
    logger.info("Generated %d recommendation opportunities", len(df))
    return df
