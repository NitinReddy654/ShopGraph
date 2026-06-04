"""
ShopGraph Product Ranking Engine
Author: Nitin Reddy Bommidi
"""

import logging
import os

import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier

logger = logging.getLogger(__name__)

TOP_N = int(os.getenv("RANKING_TOP_N", "20"))


class ProductRankingEngine:
    """Blended ranking: CF affinity + popularity + recency + purchase likelihood."""

    def __init__(self, top_n: int = TOP_N):
        self.top_n = top_n
        self.purchase_model = None
        self.product_popularity = None

    def fit(self, interactions: pd.DataFrame, recommendations: pd.DataFrame):
        logger.info("Training ranking engine...")
        interactions = interactions.copy()
        interactions["event_timestamp"] = pd.to_datetime(interactions["event_timestamp"])

        # Popularity scores
        self.product_popularity = interactions.groupby("product_id").size().astype(float)
        max_pop = self.product_popularity.max() if len(self.product_popularity) > 0 else 1
        self.product_popularity = self.product_popularity / max_pop

        # Purchase likelihood model
        interactions["is_purchase"] = (interactions["event_type"] == "purchase").astype(int)
        feature_cols = ["customer_id", "product_id"]
        X = interactions[feature_cols]
        y = interactions["is_purchase"]

        if y.sum() > 0:
            self.purchase_model = GradientBoostingClassifier(n_estimators=50, max_depth=3, random_state=42)
            self.purchase_model.fit(X, y)

        self.recommendations = recommendations
        logger.info("Ranking engine trained.")

    def rank_by_category(self, category_products: dict, category_id: int) -> pd.DataFrame:
        """Generate ranked product list for a category."""
        product_ids = category_products.get(category_id, [])
        if not product_ids:
            return pd.DataFrame()

        rows = []
        for product_id in product_ids:
            popularity = float(self.product_popularity.get(product_id, 0))

            # CF affinity from recommendations
            rec_scores = self.recommendations[self.recommendations["product_id"] == product_id]
            affinity = float(rec_scores["recommendation_score"].mean()) if len(rec_scores) > 0 else 0.0

            # Purchase likelihood
            purchase_prob = 0.0
            if self.purchase_model is not None:
                try:
                    sample = pd.DataFrame({"customer_id": [1001], "product_id": [product_id]})
                    purchase_prob = float(self.purchase_model.predict_proba(sample)[0][1])
                except Exception:
                    pass

            recency = 0.5  # default recency score

            ranking_score = 0.3 * affinity + 0.25 * popularity + 0.25 * purchase_prob + 0.2 * recency

            rows.append(
                {
                    "product_id": product_id,
                    "category_id": category_id,
                    "ranking_score": round(ranking_score, 6),
                    "popularity_score": round(popularity, 6),
                    "affinity_score": round(affinity, 6),
                    "recency_score": round(recency, 6),
                }
            )

        df = pd.DataFrame(rows).sort_values("ranking_score", ascending=False).reset_index(drop=True)
        df["ranking_position"] = range(1, len(df) + 1)
        return df.head(self.top_n)

    def rank_all_categories(self, category_products: dict) -> pd.DataFrame:
        all_rankings = []
        for category_id in category_products:
            ranked = self.rank_by_category(category_products, category_id)
            if not ranked.empty:
                all_rankings.append(ranked)
        return pd.concat(all_rankings, ignore_index=True) if all_rankings else pd.DataFrame()
