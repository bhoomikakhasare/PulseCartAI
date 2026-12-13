"""
FastAPI Application — AI E-commerce Recommendation System
Main entry point backed by MongoDB.
Sets up CORS, loads ML model artifacts, seeds the MongoDB database, and mounts routers.
"""

import os
import pandas as pd
import joblib
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.database import init_db, close_db, db
from backend.routers import products, recommendations, interactions
from backend.routers import auth
from backend.catalog import enrich_product, expand_products

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
HM_IMAGES_DIR = os.path.join(DATA_DIR, "hm", "images")


def load_model_artifacts(app: FastAPI):
    """Load precomputed ML artifacts into app.state for fast serving."""
    print("[INFO] Loading model artifacts...")

    try:
        # Collaborative filtering recommendations
        collab_path = os.path.join(DATA_DIR, "collab_recommendations.pkl")
        app.state.collab_recommendations = joblib.load(collab_path)
        print(f"   [SUCCESS] Collaborative recs: {len(app.state.collab_recommendations)} users")

        # Content-based similar products
        similar_path = os.path.join(DATA_DIR, "similar_products.pkl")
        app.state.similar_products = joblib.load(similar_path)
        print(f"   [SUCCESS] Similar products: {len(app.state.similar_products)} items")

        # Trending products
        trending_path = os.path.join(DATA_DIR, "trending_products.pkl")
        app.state.trending_products = joblib.load(trending_path)
        print(f"   [SUCCESS] Trending products: {len(app.state.trending_products)} items")

        # Products lookup dict for enriching responses
        products_df = pd.read_csv(os.path.join(DATA_DIR, "products_clean.csv"))
        source_rows = products_df.to_dict("records")
        has_real_images = "image_url" in products_df and products_df["image_url"].fillna("").astype(str).str.strip().ne("").any()
        catalog_rows = source_rows if has_real_images else expand_products(source_rows)
        app.state.products_lookup = {
            int(row["product_id"]): {
                "product_name": row["product_name"],
                "category": row["category"],
                "description": row["description"],
                **enrich_product({
                    "product_id": int(row["product_id"]),
                    "product_name": row["product_name"],
                    "category": row["category"],
                    "description": row["description"],
                    "image_url": row.get("image_url", ""),
                    "price": float(row["price"]),
                }),
            }
            for row in catalog_rows
        }

        # Use the newly added personalized dataset as a second signal at serve time.
        # Its one-based P#### IDs are translated to this catalog's zero-based IDs.
        signals_path = os.path.join(DATA_DIR, "Ecommerce_Personalized_Recommendation_Dataset.csv")
        dataset_signals = {}
        if os.path.exists(signals_path):
            personalized_df = pd.read_csv(signals_path)
            required_columns = {
                "User_ID", "Product_ID", "Purchase_Probability", "Personalization_Factor",
                "Graph_Similarity_Score", "User_Rating", "Category", "Recommended",
            }
            if not required_columns.issubset(personalized_df.columns):
                personalized_df = pd.DataFrame()
            for _, row in personalized_df.iterrows():
                user_id = int(str(row["User_ID"])[1:])
                product_id = int(str(row["Product_ID"])[1:]) - 1
                dataset_signals.setdefault(user_id, {})[product_id] = {
                    "purchase_probability": float(row["Purchase_Probability"]),
                    "personalization_factor": float(row["Personalization_Factor"]),
                    "similarity": float(row["Graph_Similarity_Score"]),
                    "rating": float(row["User_Rating"]) / 5,
                    "category": str(row["Category"]),
                    "recommended": int(row["Recommended"]),
                }
        app.state.dataset_signals = dataset_signals
        print(f"   [SUCCESS] Dataset personalization signals: {len(dataset_signals)} users")
        print(f"   [SUCCESS] Product catalog: {len(app.state.products_lookup)} items")

        app.state.models_loaded = True
        print("[SUCCESS] All model artifacts loaded successfully!")

    except FileNotFoundError as e:
        print(f"   [WARNING] Model artifacts not found: {e}")
        print("   Run 'python run_pipeline.py' first to generate data and train models.")
        app.state.collab_recommendations = {}
        app.state.similar_products = {}
        app.state.trending_products = []
        app.state.products_lookup = {}
        app.state.dataset_signals = {}
        app.state.models_loaded = False


def seed_database():
    """Populate MongoDB collections from the cleaned CSV files if empty."""
    try:
        products_col = db["products"]
        count = products_col.count_documents({})
        if count > 0:
            products_path = os.path.join(DATA_DIR, "products_clean.csv")
            if os.path.exists(products_path):
                df = pd.read_csv(products_path)
                source_rows = df.to_dict("records")
                has_real_images = "image_url" in df and df["image_url"].fillna("").astype(str).str.strip().ne("").any()
                catalog_rows = source_rows if has_real_images else expand_products(source_rows)
                current_ids = [int(row["product_id"]) for row in catalog_rows]
                for row in catalog_rows:
                    product = enrich_product({
                        "product_id": int(row["product_id"]),
                        "product_name": str(row["product_name"]),
                        "category": str(row["category"]),
                        "description": str(row["description"]),
                        "image_url": str(row.get("image_url", "")),
                        "price": float(row["price"]),
                    })
                    products_col.replace_one({"product_id": product["product_id"]}, product, upsert=True)
                products_col.delete_many({"product_id": {"$nin": current_ids}})
                count = len(current_ids)
            print(f"[DB] Product catalog synchronized ({count} products in 'products' collection)")
            return

        products_path = os.path.join(DATA_DIR, "products_clean.csv")
        if not os.path.exists(products_path):
            print("[WARNING] No products_clean.csv found - skipping MongoDB seed")
            return

        df = pd.read_csv(products_path)
        source_rows = df.to_dict("records")
        has_real_images = "image_url" in df and df["image_url"].fillna("").astype(str).str.strip().ne("").any()
        catalog_rows = source_rows if has_real_images else expand_products(source_rows)
        products_docs = [
            {
                "product_id": int(row["product_id"]),
                "product_name": str(row["product_name"]),
                "category": str(row["category"]),
                "description": str(row["description"]),
                **enrich_product({
                    "product_id": int(row["product_id"]),
                    "product_name": str(row["product_name"]),
                    "category": str(row["category"]),
                    "description": str(row["description"]),
                    "image_url": str(row.get("image_url", "")),
                    "price": float(row["price"]),
                }),
            }
            for row in catalog_rows
        ]
        if products_docs:
            products_col.insert_many(products_docs)
            print(f"[DB] MongoDB seeded with {len(products_docs)} products")
    except Exception as e:
        print(f"[ERROR] Failed to seed MongoDB: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown lifecycle manager."""
    # Startup
    init_db()
    seed_database()
    load_model_artifacts(app)
    yield
    # Shutdown
    print("[INFO] Shutting down...")
    close_db()


# ─── Create App ──────────────────────────────────────────────────────────────

app = FastAPI(
    title="AI E-commerce Recommendation System (MongoDB)",
    description=(
        "Backend API for an AI-powered product recommendation engine backed by MongoDB. "
        "Supports collaborative filtering (SVD), content-based filtering (TF-IDF), "
        "and popularity-based trending products."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

if os.path.isdir(HM_IMAGES_DIR):
    app.mount("/images", StaticFiles(directory=HM_IMAGES_DIR), name="images")

# CORS — allow all origins for frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Include Routers ─────────────────────────────────────────────────────────

app.include_router(products.router)
app.include_router(recommendations.router)
app.include_router(interactions.router)
app.include_router(auth.router)


# ─── Health Check ─────────────────────────────────────────────────────────────

@app.get("/health", tags=["Health"])
def health_check():
    """Health check endpoint — verifies server is running, MongoDB is connected, and models are loaded."""
    mongo_healthy = False
    try:
        db.command("ping")
        mongo_healthy = True
    except Exception:
        mongo_healthy = False

    return {
        "status": "healthy",
        "database": "mongodb",
        "mongodb_connected": mongo_healthy,
        "models_loaded": getattr(app.state, "models_loaded", False),
        "product_count": len(getattr(app.state, "products_lookup", {})),
    }
