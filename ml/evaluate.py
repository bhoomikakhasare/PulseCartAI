"""
Model Evaluation & Sanity Checks
Precision@K for collaborative filtering, and qualitative checks for content-based.
"""

import pandas as pd
import numpy as np
import joblib
import os
import sys
from sklearn.metrics import explained_variance_score

# Ensure UTF-8 stdout for Windows consoles
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")


def precision_at_k(recommendations: dict, test_df: pd.DataFrame, k: int = 10) -> float:
    """
    Compute Precision@K for collaborative filtering recommendations.
    
    For each user, checks how many of the top-K recommended products
    actually appear in the user's test set interactions.
    
    Note: This is a basic evaluation metric. In production, you'd also want
    NDCG, MAP, recall, and possibly novelty/diversity metrics.
    """
    print(f"\n[EVAL] Computing Precision@{k}...")

    # Build test set ground truth: user_id -> set of product_ids
    test_items = test_df.groupby("user_id")["product_id"].apply(set).to_dict()

    precisions = []
    for user_id, recs in recommendations.items():
        if user_id not in test_items:
            continue
        true_items = test_items[user_id]
        rec_items = [pid for pid, _ in recs[:k]]
        hits = len(set(rec_items) & true_items)
        precisions.append(hits / k)

    avg_precision = np.mean(precisions) if precisions else 0.0
    print(f"   Precision@{k}: {avg_precision:.4f}")
    print(f"   Evaluated on {len(precisions)} users with test data")

    return avg_precision


def svd_explained_variance(test_df: pd.DataFrame, model) -> float:
    """Measure variance explained by SVD predictions on held-out ratings."""
    if test_df.empty:
        print("   SVD explained variance: unavailable (empty test set)")
        return 0.0
    actual = []
    predicted = []
    for row in test_df.itertuples():
        actual.append(float(row.rating))
        predicted.append(float(model.predict(row.user_id, row.product_id).est))
    score = float(explained_variance_score(actual, predicted))
    print(f"   SVD explained variance: {score:.4f}")
    return score


def sanity_check_similar_products(similar_products: dict, products_df: pd.DataFrame, sample_ids: list = None):
    """
    Qualitative sanity check: for sample products, print their similar items
    and verify they're in the same/related categories.
    """
    print("\n[CHECK] Sanity Check: Similar Products")
    print("-" * 60)

    if sample_ids is None:
        sample_ids = list(similar_products.keys())[:5]

    # Build product_id -> info lookup
    product_info = products_df.set_index("product_id")[["product_name", "category"]].to_dict("index")

    for pid in sample_ids:
        if pid not in product_info:
            continue
        info = product_info[pid]
        print(f"\n  Product [{pid}] {info['product_name']} ({info['category']})")
        print(f"     Top 5 similar products:")

        similar = similar_products.get(pid, [])[:5]
        for sim_pid, score in similar:
            if sim_pid in product_info:
                sim_info = product_info[sim_pid]
                same_cat = "[SAME CATEGORY]" if sim_info["category"] == info["category"] else "[DIFF CATEGORY]"
                print(f"       {same_cat} [{sim_pid}] {sim_info['product_name']} "
                      f"({sim_info['category']}) - score: {score:.3f}")


def sanity_check_recommendations(
    recommendations: dict,
    products_df: pd.DataFrame,
    train_df: pd.DataFrame,
    sample_user_ids: list = None,
):
    """
    Verify that different users get different recommendations.
    """
    print("\n[CHECK] Sanity Check: User Recommendations Diversity")
    print("-" * 60)

    if sample_user_ids is None:
        all_users = list(recommendations.keys())
        sample_user_ids = all_users[:3] if len(all_users) >= 3 else all_users

    product_info = products_df.set_index("product_id")[["product_name", "category"]].to_dict("index")

    rec_sets = []
    for user_id in sample_user_ids:
        history = train_df[train_df["user_id"] == user_id]["product_id"].head(5).tolist()
        print(f"\n  User {user_id} recent history: {history}")
        recs = recommendations.get(user_id, [])[:5]
        rec_pids = [pid for pid, _ in recs]
        rec_sets.append(set(rec_pids))

        print(f"\n  User {user_id} top-5 recommendations:")
        for pid, score in recs:
            if pid in product_info:
                info = product_info[pid]
                print(f"     [{pid}] {info['product_name']} ({info['category']}) - score: {score:.3f}")

    # Check diversity between users
    if len(rec_sets) >= 2:
        overlap_01 = len(rec_sets[0] & rec_sets[1])
        print(f"\n  Overlap between User {sample_user_ids[0]} and User {sample_user_ids[1]}: "
              f"{overlap_01}/5 items")
        if overlap_01 < 5:
            print("     [SUCCESS] Recommendations are personalized (different users get different recs)")
        else:
            print("     [WARNING] Recommendations are identical - may need tuning")


def sanity_check_trending(trending: list, products_df: pd.DataFrame):
    """Print top trending products and verify they look reasonable."""
    print("\n[CHECK] Sanity Check: Trending Products")
    print("-" * 60)

    product_info = products_df.set_index("product_id")[["product_name", "category"]].to_dict("index")

    print("  Top 10 trending products:")
    for pid, score in trending[:10]:
        if pid in product_info:
            info = product_info[pid]
            print(f"     [TRENDING] [{pid}] {info['product_name']} ({info['category']}) - score: {score:.3f}")


def run_all_evaluations():
    """Load artifacts and run all evaluation checks."""
    print("=" * 60)
    print("MODEL EVALUATION & SANITY CHECKS")
    print("=" * 60)

    # Load data and artifacts
    products_df = pd.read_csv(os.path.join(DATA_DIR, "products_clean.csv"))
    train_df = pd.read_csv(os.path.join(DATA_DIR, "interactions_train.csv"))
    test_df = pd.read_csv(os.path.join(DATA_DIR, "interactions_test.csv"))

    svd_model = joblib.load(os.path.join(DATA_DIR, "svd_model.pkl"))
    collab_recs = joblib.load(os.path.join(DATA_DIR, "collab_recommendations.pkl"))
    similar_products = joblib.load(os.path.join(DATA_DIR, "similar_products.pkl"))
    trending = joblib.load(os.path.join(DATA_DIR, "trending_products.pkl"))

    # 1. Precision@K for collaborative filtering
    svd_explained_variance(test_df, svd_model)
    precision_at_k(collab_recs, test_df, k=10)

    # 2. Similar products sanity check
    # Pick one product from each of 5 different categories
    sample_categories = products_df["category"].unique()[:5]
    sample_pids = []
    for cat in sample_categories:
        pid = products_df[products_df["category"] == cat]["product_id"].iloc[0]
        sample_pids.append(pid)
    sanity_check_similar_products(similar_products, products_df, sample_pids)

    # 3. Recommendations diversity check
    sanity_check_recommendations(collab_recs, products_df, train_df, sample_user_ids=[0, 1, 2])

    # 4. Trending products check
    sanity_check_trending(trending, products_df)

    print("\n" + "=" * 60)
    print("EVALUATION COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    run_all_evaluations()
