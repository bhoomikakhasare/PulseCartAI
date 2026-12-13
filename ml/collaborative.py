"""
Collaborative Filtering using SVD (Matrix Factorization)
Uses the surprise library to build a user-item recommendation model.
"""

import pandas as pd
import numpy as np
import joblib
import os
from surprise import SVD, Dataset, Reader
from collections import defaultdict

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")


def build_surprise_dataset(interactions_df: pd.DataFrame):
    """Convert interactions dataframe to surprise Dataset format."""
    reader = Reader(rating_scale=(1, 5))
    data = Dataset.load_from_df(
        interactions_df[["user_id", "product_id", "rating"]],
        reader,
    )
    return data


def train_svd_model(train_df: pd.DataFrame, n_factors: int = 50, n_epochs: int = 30):
    """
    Train SVD model on the training set.
    
    Args:
        train_df: Training interactions with user_id, product_id, rating columns
        n_factors: Number of latent factors (dimensionality of embeddings)
        n_epochs: Number of training epochs
    
    Returns:
        Trained SVD model
    """
    print("\n[INFO] Training SVD collaborative filtering model...")
    print(f"   Parameters: {n_factors} factors, {n_epochs} epochs")

    data = build_surprise_dataset(train_df)
    trainset = data.build_full_trainset()

    model = SVD(
        n_factors=n_factors,
        n_epochs=n_epochs,
        lr_all=0.005,
        reg_all=0.02,
        random_state=42,
    )
    model.fit(trainset)

    print(f"   [SUCCESS] Model trained on {trainset.n_users} users x {trainset.n_items} items")
    return model


def get_recommendations_for_user(
    model,
    user_id: int,
    all_product_ids: list,
    known_product_ids: set,
    n: int = 10,
) -> list:
    """
    Get top-N product recommendations for a user.
    Predicts ratings for all unseen products and returns top-N.
    
    Args:
        model: Trained SVD model
        user_id: The user to recommend for
        all_product_ids: List of all valid product IDs
        known_product_ids: Set of product IDs the user has already interacted with
        n: Number of recommendations to return
    
    Returns:
        List of (product_id, predicted_rating) tuples, sorted by predicted rating desc
    """
    predictions = []
    for pid in all_product_ids:
        if pid not in known_product_ids:
            pred = model.predict(user_id, pid)
            predictions.append((pid, pred.est))

    # Sort by predicted rating descending
    predictions.sort(key=lambda x: x[1], reverse=True)
    return predictions[:n]


def precompute_all_recommendations(
    model,
    train_df: pd.DataFrame,
    all_product_ids: list,
    n: int = 20,
) -> dict:
    """
    Precompute top-N recommendations for ALL users.
    Saves results as a dict: {user_id: [(product_id, score), ...]}
    
    We precompute top-20 so the API can serve any n <= 20 without recomputation.
    """
    print("\n[INFO] Precomputing recommendations for all users...")

    # Build known products per user
    user_known = train_df.groupby("user_id")["product_id"].apply(set).to_dict()
    all_users = train_df["user_id"].unique()

    recommendations = {}
    for i, user_id in enumerate(all_users):
        known = user_known.get(user_id, set())
        recs = get_recommendations_for_user(model, user_id, all_product_ids, known, n=n)
        recommendations[int(user_id)] = recs

        if (i + 1) % 100 == 0:
            print(f"   Processed {i + 1}/{len(all_users)} users...")

    print(f"   [SUCCESS] Precomputed recommendations for {len(recommendations)} users")
    return recommendations


def train_and_save(train_df: pd.DataFrame, products_df: pd.DataFrame):
    """Full collaborative filtering pipeline: train, precompute, save."""
    print("=" * 60)
    print("COLLABORATIVE FILTERING (SVD)")
    print("=" * 60)

    # Train model
    model = train_svd_model(train_df)

    # Precompute recommendations
    all_product_ids = products_df["product_id"].tolist()
    recommendations = precompute_all_recommendations(model, train_df, all_product_ids, n=20)

    # Save artifacts
    model_path = os.path.join(DATA_DIR, "svd_model.pkl")
    recs_path = os.path.join(DATA_DIR, "collab_recommendations.pkl")

    joblib.dump(model, model_path)
    joblib.dump(recommendations, recs_path)

    print(f"\n[INFO] Saved model artifacts:")
    print(f"   {model_path}")
    print(f"   {recs_path}")

    return model, recommendations


if __name__ == "__main__":
    # Quick standalone test
    train_df = pd.read_csv(os.path.join(DATA_DIR, "interactions_train.csv"))
    products_df = pd.read_csv(os.path.join(DATA_DIR, "products_clean.csv"))
    train_and_save(train_df, products_df)
