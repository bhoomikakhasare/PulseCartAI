"""
Database Configuration — MongoDB
Connects to MongoDB using pymongo.
Defaults to local MongoDB instance: mongodb://localhost:27017
Configurable via MONGO_URI and MONGO_DB environment variables.
"""

import os
from pymongo import MongoClient, ASCENDING, DESCENDING, TEXT
from pymongo.database import Database

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB_NAME = os.getenv("MONGO_DB", "ecommerce_db")

# Global MongoClient instance
client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
db = client[MONGO_DB_NAME]


def get_db() -> Database:
    """FastAPI dependency that returns the active MongoDB database instance."""
    return db


def init_db():
    """
    Initialize collections and create appropriate indexes for optimal query performance.
    """
    try:
        # Verify connection
        client.admin.command("ping")
        print(f"[DB] Connected to MongoDB at {MONGO_URI} (Database: {MONGO_DB_NAME})")

        # Products collection indexes
        products_col = db["products"]
        products_col.create_index([("product_id", ASCENDING)], unique=True)
        products_col.create_index([("category", ASCENDING)])
        products_col.create_index([("product_name", TEXT), ("description", TEXT)])

        # Interactions collection indexes
        interactions_col = db["interactions"]
        interactions_col.create_index([("user_id", ASCENDING)])
        interactions_col.create_index([("product_id", ASCENDING)])
        interactions_col.create_index([("timestamp", ASCENDING)])
        interactions_col.create_index([("user_id", ASCENDING), ("timestamp", DESCENDING)])

        print("[DB] MongoDB indexes ensured successfully")
    except Exception as e:
        print(f"[WARNING] Could not connect or set indexes on MongoDB: {e}")


def close_db():
    """Close MongoDB connection on shutdown."""
    try:
        client.close()
        print("[DB] MongoDB connection closed")
    except Exception:
        pass
