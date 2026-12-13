"""
Content-Based Filtering using TF-IDF + Cosine Similarity
Also includes popularity-based trending products for cold-start fallback.
"""

import pandas as pd
import numpy as np
import joblib
import os
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")


def build_content_features(products_df: pd.DataFrame) -> pd.Series:
    """
    Combine category and description into a single text feature per product.
    This gives TF-IDF a richer signal — category words ensure same-category
    products cluster together, while descriptions add granularity.
    """
    return (
        products_df["category"].fillna("")
        + " "
        + products_df["category"].fillna("")  # Double-weight category
        + " "
        + products_df["product_name"].fillna("")
        + " "
        + products_df["description"].fillna("")
    )


def train_tfidf_model(products_df: pd.DataFrame):
    """
    Fit TF-IDF vectorizer and compute pairwise cosine similarity matrix.
    
    Returns:
        tfidf_matrix: The TF-IDF feature matrix (n_products x n_features)
        similarity_matrix: Pairwise cosine similarity (n_products x n_products)
        vectorizer: The fitted TfidfVectorizer
    """
    print("\n[INFO] Building TF-IDF content-based model...")

    content_features = build_content_features(products_df)

    vectorizer = TfidfVectorizer(
        max_features=5000,
        stop_words="english",
        ngram_range=(1, 2),  # Unigrams + bigrams for better phrase matching
    )
    tfidf_matrix = vectorizer.fit_transform(content_features)

    print(f"   TF-IDF matrix shape: {tfidf_matrix.shape}")
    print(f"   Vocabulary size: {len(vectorizer.vocabulary_)}")

    # Compute cosine similarity matrix
    similarity_matrix = cosine_similarity(tfidf_matrix)
    print(f"   Similarity matrix shape: {similarity_matrix.shape}")

    return tfidf_matrix, similarity_matrix, vectorizer


def get_similar_products(
    product_id: int,
    similarity_matrix: np.ndarray,
    products_df: pd.DataFrame,
    n: int = 10,
) -> list:
    """
    Get top-N similar products for a given product using cosine similarity.
    
    Args:
        product_id: The product to find similar items for
        similarity_matrix: Precomputed cosine similarity matrix
        products_df: Products dataframe (must be indexed by row position matching similarity_matrix)
        n: Number of similar products to return
    
    Returns:
        List of (product_id, similarity_score) tuples
    """
    # Find the row index for this product_id
    product_rows = products_df[products_df["product_id"] == product_id]
    if product_rows.empty:
        return []

    row_idx = product_rows.index[0]

    # Get similarity scores for this product
    sim_scores = list(enumerate(similarity_matrix[row_idx]))

    # Sort by similarity (descending), exclude self
    sim_scores.sort(key=lambda x: x[1], reverse=True)
    sim_scores = [(idx, score) for idx, score in sim_scores if idx != row_idx]

    # Map row indices back to product_ids
    results = []
    for idx, score in sim_scores[:n]:
        pid = int(products_df.iloc[idx]["product_id"])
        results.append((pid, float(score)))

    return results


def compute_trending_products(
    interactions_df: pd.DataFrame,
    products_df: pd.DataFrame,
    n: int = 20,
) -> list:
    """
    Compute trending/popular products based on interaction volume and average rating.
    Uses a weighted score: 0.6 * normalized_count + 0.4 * normalized_avg_rating
    
    This serves as a cold-start fallback for users with no interaction history.
    """
    print("\n[INFO] Computing trending products...")

    # Aggregate per product
    product_stats = interactions_df.groupby("product_id").agg(
        interaction_count=("rating", "count"),
        avg_rating=("rating", "mean"),
    ).reset_index()

    # Normalize both scores to [0, 1]
    count_min, count_max = product_stats["interaction_count"].min(), product_stats["interaction_count"].max()
    if count_max > count_min:
        product_stats["norm_count"] = (
            (product_stats["interaction_count"] - count_min) / (count_max - count_min)
        )
    else:
        product_stats["norm_count"] = 0.5

    rating_min, rating_max = product_stats["avg_rating"].min(), product_stats["avg_rating"].max()
    if rating_max > rating_min:
        product_stats["norm_rating"] = (
            (product_stats["avg_rating"] - rating_min) / (rating_max - rating_min)
        )
    else:
        product_stats["norm_rating"] = 0.5

    # Weighted trending score
    product_stats["trending_score"] = (
        0.6 * product_stats["norm_count"] + 0.4 * product_stats["norm_rating"]
    )

    # Sort and take top-N
    product_stats = product_stats.sort_values("trending_score", ascending=False)
    trending = [
        (int(row["product_id"]), float(row["trending_score"]))
        for _, row in product_stats.head(n).iterrows()
    ]

    print(f"   [SUCCESS] Top {len(trending)} trending products computed")
    return trending


def precompute_similar_products(
    similarity_matrix: np.ndarray,
    products_df: pd.DataFrame,
    n: int = 20,
) -> dict:
    """Precompute top-N similar products for every product."""
    print("\n[INFO] Precomputing similar products for all items...")

    similar_products = {}
    for _, row in products_df.iterrows():
        pid = int(row["product_id"])
        similar = get_similar_products(pid, similarity_matrix, products_df, n=n)
        similar_products[pid] = similar

    print(f"   [SUCCESS] Precomputed similar products for {len(similar_products)} items")
    return similar_products


def train_and_save(products_df: pd.DataFrame, interactions_df: pd.DataFrame):
    """Full content-based pipeline: TF-IDF, similarity, trending, save."""
    print("=" * 60)
    print("CONTENT-BASED FILTERING (TF-IDF)")
    print("=" * 60)

    # Train TF-IDF model
    tfidf_matrix, similarity_matrix, vectorizer = train_tfidf_model(products_df)

    # Precompute similar products
    similar_products = precompute_similar_products(similarity_matrix, products_df)

    # Compute trending products
    trending = compute_trending_products(interactions_df, products_df, n=20)

    # Save artifacts
    sim_path = os.path.join(DATA_DIR, "similar_products.pkl")
    trending_path = os.path.join(DATA_DIR, "trending_products.pkl")
    vectorizer_path = os.path.join(DATA_DIR, "tfidf_vectorizer.pkl")

    joblib.dump(similar_products, sim_path)
    joblib.dump(trending, trending_path)
    joblib.dump(vectorizer, vectorizer_path)

    print(f"\n[INFO] Saved content-based artifacts:")
    print(f"   {sim_path}")
    print(f"   {trending_path}")
    print(f"   {vectorizer_path}")

    return similar_products, trending


if __name__ == "__main__":
    products_df = pd.read_csv(os.path.join(DATA_DIR, "products_clean.csv"))
    interactions_df = pd.read_csv(os.path.join(DATA_DIR, "interactions_train.csv"))
    train_and_save(products_df, interactions_df)
