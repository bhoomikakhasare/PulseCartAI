"""Curate the available Flipkart product catalog for the demo pipeline."""

import ast
from pathlib import Path

import numpy as np
import pandas as pd


PROJECT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_DIR / "data"
SOURCE_PATH = DATA_DIR / "archive" / "flipkart_com-ecommerce_sample.csv"
CATEGORY_RULES = {
    "Electronics": "laptop|phone|mobile|tablet|camera|headset|speaker|keyboard|mouse|charger|usb|computer|tv|television|router|watch",
    "Home & Kitchen": "sofa|furniture|bed|table|chair|curtain|kitchen|cook|mug|plate|bottle|lamp|candle|towel|storage",
    "Beauty": "shampoo|cream|lipstick|makeup|cosmetic|perfume|soap|lotion|nail|hair",
    "Books": "book|novel|guide|dictionary|encyclopedia",
    "Sports": "football|cricket|tennis|gym|fitness|yoga|running|cycling|badminton|basketball",
    "Toys": "toy|doll|puzzle|game|remote control|building block",
    "Grocery": "honey|food|coffee|tea|spice|snack|oil|sugar|rice|grocery",
    "Automotive": "car|bike|motorcycle|helmet|vehicle|tyre|tire|automotive",
    "Fashion": "shirt|jeans|jacket|dress|shorts|top|saree|kurta|women|men|clothing",
    "Footwear": "shoe|shoes|sandal|slipper|bellies|boots|footwear",
}


def _category(value: str) -> str:
    try:
        tree = ast.literal_eval(value)
        value = tree[0] if isinstance(tree, list) else str(value)
    except (ValueError, SyntaxError):
        value = str(value)
    parts = [part.strip() for part in str(value).split(">>") if part.strip()]
    if len(parts) > 1:
        return parts[0]
    text = str(value).lower()
    for category, pattern in CATEGORY_RULES.items():
        if any(word in text for word in pattern.split("|")):
            return category
    return "Other"


def _image_url(value: str) -> str:
    try:
        images = ast.literal_eval(value)
        if isinstance(images, list):
            return next((str(image).strip() for image in images if str(image).startswith("http")), "")
    except (ValueError, SyntaxError):
        pass
    return ""


def _select_products(products: pd.DataFrame, limit: int) -> pd.DataFrame:
    products = products.copy()
    products["category"] = products["product_category_tree"].map(_category)
    products["product_name"] = products["product_name"].fillna("Unnamed product").astype(str).str.strip()
    products["description"] = products["description"].fillna("").astype(str).str.strip()
    products["image"] = products["image"].fillna("").map(_image_url)
    products = products[products["image"] != ""]
    products = products.drop_duplicates(subset=["product_name", "image"])

    anchor_terms = ["honey", "coffee", "chocolate", "laptop", "phone", "book", "shoe", "dress", "sofa", "shampoo", "toy"]
    anchor_indexes = []
    for term in anchor_terms:
        match = products[products["product_name"].str.contains(term, case=False, na=False)].head(1)
        anchor_indexes.extend(match.index.tolist())
    anchor_mask = products["product_name"].str.contains("|".join(anchor_terms), case=False, regex=True, na=False)
    remaining_anchors = products[anchor_mask].drop(index=anchor_indexes, errors="ignore").head(max(0, min(40, limit) - len(anchor_indexes)))
    anchors = pd.concat([products.loc[anchor_indexes], remaining_anchors])
    products = products.drop(index=anchors.index)
    groups = [group for _, group in products.groupby("category", sort=True)]
    selected = [row for _, row in anchors.iterrows()]
    while groups and len(selected) < limit:
        next_groups = []
        for group in groups:
            if len(selected) >= limit:
                break
            selected.append(group.iloc[0])
            group = group.iloc[1:]
            if not group.empty:
                next_groups.append(group)
        groups = next_groups
    return pd.DataFrame(selected)


def _simulate_interactions(products: pd.DataFrame, users: int = 300, per_user: int = 16) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    categories = products["category"].unique().tolist()
    by_category = products.groupby("category")["product_id"].apply(list).to_dict()
    rows = []
    for user_id in range(users):
        preferred = rng.choice(categories, size=min(2, len(categories)), replace=False)
        for _ in range(per_user):
            category = preferred[rng.integers(len(preferred))] if rng.random() < 0.75 else rng.choice(categories)
            product_id = int(rng.choice(by_category[category]))
            rows.append({
                "user_id": user_id,
                "product_id": product_id,
                "event_type": rng.choice(["view", "click", "purchase", "rating"], p=[0.35, 0.30, 0.20, 0.15]),
                "rating": int(np.clip(rng.normal(4.2 if category in preferred else 3.0, 0.8), 1, 5)),
                "timestamp": f"2024-{rng.integers(1, 13):02d}-{rng.integers(1, 28):02d}T{rng.integers(0, 24):02d}:00:00",
            })
    return pd.DataFrame(rows).drop_duplicates(["user_id", "product_id", "timestamp"])


def load_flipkart_data(product_limit: int = 400):
    if not SOURCE_PATH.exists():
        raise FileNotFoundError(f"Flipkart source not found: {SOURCE_PATH}")
    source = pd.read_csv(SOURCE_PATH)
    selected = _select_products(source, product_limit)
    selected = selected.reset_index(drop=True)
    selected["product_id"] = selected.index.astype(int)
    selected["price"] = pd.to_numeric(selected["discounted_price"], errors="coerce")
    selected["price"] = selected["price"].fillna(pd.to_numeric(selected["retail_price"], errors="coerce"))
    selected["price"] = selected["price"].fillna(0).clip(lower=0).round(2)
    selected.loc[selected["price"] <= 0, "price"] = 29.99

    products = selected[["product_id", "product_name", "category", "description", "price", "image"]].rename(
        columns={"image": "image_url"}
    )
    interactions = _simulate_interactions(products)
    users = pd.DataFrame({"user_id": range(interactions["user_id"].nunique())})
    DATA_DIR.mkdir(exist_ok=True)
    products.to_csv(DATA_DIR / "raw_products.csv", index=False)
    interactions.to_csv(DATA_DIR / "raw_interactions.csv", index=False)
    users.to_csv(DATA_DIR / "users.csv", index=False)
    print(f"[SUCCESS] Flipkart products: {len(products)} across {products['category'].nunique()} categories")
    print(f"[SUCCESS] Product-specific image URLs: {products['image_url'].notna().sum()}/{len(products)}")
    print(f"[INFO] Simulated interactions: {len(interactions)} from {len(users)} users")
    return products, interactions


if __name__ == "__main__":
    load_flipkart_data()