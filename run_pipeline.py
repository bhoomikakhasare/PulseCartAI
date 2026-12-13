"""
ML Pipeline Runner
One-click script: generate data → clean → train both models → evaluate → save artifacts.
Run from the project root: python run_pipeline.py
"""

import sys
import os
import time

import sys
import os
import time

# Ensure proper encoding on Windows console
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

# Add project root to path so imports work
sys.path.insert(0, os.path.dirname(__file__))

from ml.generate_dataset import generate_dataset
from ml.load_real_data import load_hm_data
from ml.load_flipkart_data import load_flipkart_data
from ml.prepare_data import prepare_data
from ml.collaborative import train_and_save as train_collaborative
from ml.content_based import train_and_save as train_content_based
from ml.evaluate import run_all_evaluations


def run_pipeline():
    """Execute the full ML pipeline end-to-end."""
    start_time = time.time()

    print("\n" + "=" * 60)
    print("  AI E-COMMERCE RECOMMENDATION SYSTEM - ML PIPELINE")
    print("=" * 60 + "\n")

    # Step 1: Select the source without changing downstream CSV contracts.
    data_source = os.getenv("DATA_SOURCE", "flipkart").lower()
    if data_source == "flipkart":
        products_df, interactions_df = load_flipkart_data()
        print("[INFO] Using the available Flipkart catalog with product-linked image URLs")
    elif data_source == "hm":
        products_df, interactions_df = load_hm_data()
        print("[INFO] Using official H&M Personalized Fashion Recommendations data")
    else:
        products_df, interactions_df = generate_dataset()

    # Step 2: Clean and prepare data
    products_df, train_df, test_df, mappings = prepare_data()

    # Step 3: Train collaborative filtering (SVD)
    model, collab_recs = train_collaborative(train_df, products_df)

    # Step 4: Train content-based filtering (TF-IDF)
    similar_products, trending = train_content_based(products_df, train_df)

    # Step 5: Evaluate and sanity-check
    run_all_evaluations()

    elapsed = time.time() - start_time
    print(f"\n[INFO] Total pipeline time: {elapsed:.1f} seconds")
    print("\n[SUCCESS] Pipeline complete! All model artifacts saved to data/")
    print("   You can now start the API server with:")
    print("   uvicorn backend.main:app --reload")


if __name__ == "__main__":
    run_pipeline()
