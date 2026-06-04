"""
ShopGraph Collaborative Filtering Recommendation Engine
Author: Nitin Reddy Bommidi
"""

import logging
import os
from typing import List, Tuple

import numpy as np
import pandas as pd
from sklearn.decomposition import TruncatedSVD
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.neighbors import NearestNeighbors

logger = logging.getLogger(__name__)

TOP_N = int(os.getenv("RECOMMENDATION_TOP_N", "10"))
N_COMPONENTS = int(os.getenv("CF_N_COMPONENTS", "10"))


class CollaborativeFilteringEngine:
    """Item-based and user-based collaborative filtering with matrix factorization."""

    def __init__(self, n_components: int = N_COMPONENTS, top_n: int = TOP_N):
        self.n_components = n_components
        self.top_n = top_n
        self.user_item_matrix = None
        self.user_ids = None
        self.product_ids = None
        self.user_index = {}
        self.product_index = {}
        self.svd_model = None
        self.item_similarity = None
        self.user_knn = None
        self.popularity_ranking = None

    def fit(self, interaction_df: pd.DataFrame):
        """Fit CF models on interaction matrix."""
        logger.info("Training collaborative filtering on %d interactions", len(interaction_df))

        pivot = interaction_df.pivot_table(
            index="customer_id",
            columns="product_id",
            values="interaction_score",
            aggfunc="sum",
            fill_value=0,
        )

        self.user_ids = pivot.index.values
        self.product_ids = pivot.columns.values
        self.user_index = {uid: i for i, uid in enumerate(self.user_ids)}
        self.product_index = {pid: i for i, pid in enumerate(self.product_ids)}

        self.user_item_matrix = pivot.values.astype(float)

        # Item-item cosine similarity
        self.item_similarity = cosine_similarity(self.user_item_matrix.T)

        # User-user KNN
        self.user_knn = NearestNeighbors(n_neighbors=min(5, len(self.user_ids)), metric="cosine")
        self.user_knn.fit(self.user_item_matrix)

        # Matrix factorization via TruncatedSVD
        n_comp = min(self.n_components, min(self.user_item_matrix.shape) - 1)
        if n_comp >= 1:
            self.svd_model = TruncatedSVD(n_components=n_comp, random_state=42)
            self.svd_model.fit(self.user_item_matrix)

        # Popularity fallback
        self.popularity_ranking = (
            interaction_df.groupby("product_id")["interaction_score"].sum().sort_values(ascending=False).index.tolist()
        )

        logger.info("CF training complete. Users: %d, Products: %d", len(self.user_ids), len(self.product_ids))

    def recommend_for_user(self, customer_id: int) -> List[Tuple[int, float]]:
        """Generate top-N recommendations for a user."""
        if customer_id not in self.user_index:
            return [(pid, 0.5 - i * 0.01) for i, pid in enumerate(self.popularity_ranking[: self.top_n])]

        user_idx = self.user_index[customer_id]
        user_vector = self.user_item_matrix[user_idx]

        if self.svd_model is not None:
            user_latent = self.svd_model.transform(user_vector.reshape(1, -1))
            item_latent = self.svd_model.components_.T
            scores = (user_latent @ item_latent.T).flatten()
        else:
            scores = self.item_similarity @ user_vector

        # Zero out already-interacted products
        interacted = user_vector > 0
        scores[interacted] = -1

        top_indices = np.argsort(scores)[::-1][: self.top_n]
        recommendations = [(int(self.product_ids[i]), float(scores[i])) for i in top_indices if scores[i] > 0]
        return recommendations

    def similar_products(self, product_id: int, top_n: int = 5) -> List[Tuple[int, float]]:
        """Find similar products via item-item cosine similarity."""
        if product_id not in self.product_index or self.item_similarity is None:
            return []

        prod_idx = self.product_index[product_id]
        similarities = self.item_similarity[prod_idx]
        top_indices = np.argsort(similarities)[::-1][1 : top_n + 1]

        return [(int(self.product_ids[i]), float(similarities[i])) for i in top_indices]

    def similar_users(self, customer_id: int, top_n: int = 5) -> List[Tuple[int, float]]:
        """Find similar users via user-user KNN."""
        if customer_id not in self.user_index or self.user_knn is None:
            return []

        user_idx = self.user_index[customer_id]
        distances, indices = self.user_knn.kneighbors(
            self.user_item_matrix[user_idx].reshape(1, -1), n_neighbors=min(top_n + 1, len(self.user_ids))
        )

        results = []
        for dist, idx in zip(distances[0][1:], indices[0][1:]):
            results.append((int(self.user_ids[idx]), float(1 - dist)))
        return results

    def generate_all_recommendations(self) -> pd.DataFrame:
        """Generate recommendations for all users."""
        rows = []
        for customer_id in self.user_ids:
            for rank, (product_id, score) in enumerate(self.recommend_for_user(customer_id), 1):
                rows.append(
                    {
                        "customer_id": int(customer_id),
                        "product_id": int(product_id),
                        "recommendation_score": round(score, 6),
                        "recommendation_rank": rank,
                        "model_type": "collaborative_filtering",
                    }
                )
        return pd.DataFrame(rows)
