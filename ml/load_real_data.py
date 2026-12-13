"""Load and curate the official H&M Personalized Fashion Recommendations dump."""

import argparse
from pathlib import Path

import pandas as pd


PROJECT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_DIR / "data"
DEFAULT_SOURCE_DIR = DATA_DIR / "hm"


def _required(path: Path) -> Path:
    if not path.exists():
        raise FileNotFoundError(f"Missing H&M file: {path}")
    return path


def _find_image(images_dir: Path, article_id: str) -> str:
    matches = list(images_dir.rglob(f"{article_id}.jpg"))
    if not matches:
        return ""
    return f"/images/{matches[0].relative_to(images_dir).as_posix()}"


def _select_products(articles: pd.DataFrame, limit: int) -> pd.DataFrame:
    articles = articles.copy()
    articles["detail_desc"] = articles["detail_desc"].fillna("")
    articles["product_group_name"] = articles["product_group_name"].fillna("Other")
    articles["prod_name"] = articles["prod_name"].fillna("H&M product")
    articles = articles.drop_duplicates("article_id")
    groups = [group for _, group in articles.groupby("product_group_name", sort=True)]
    selected = []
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


def load_hm_data(source_dir: Path = DEFAULT_SOURCE_DIR, product_limit: int = 400, interaction_limit: int = 25_000):
    source_dir = Path(source_dir)
    articles = pd.read_csv(_required(source_dir / "articles.csv"), dtype={"article_id": str})
    transactions = pd.read_csv(
        _required(source_dir / "transactions_train.csv"),
        dtype={"customer_id": str, "article_id": str},
    )
    customers_path = source_dir / "customers.csv"
    customers = pd.read_csv(customers_path, dtype={"customer_id": str}) if customers_path.exists() else None

    selected = _select_products(articles, product_limit)
    selected_ids = set(selected["article_id"].astype(str))
    transactions["article_id"] = transactions["article_id"].astype(str)
    transactions = transactions[transactions["article_id"].isin(selected_ids)].copy()
    transactions["t_dat"] = pd.to_datetime(transactions["t_dat"], errors="coerce")
    transactions = transactions.dropna(subset=["t_dat"]).sort_values("t_dat")
    price_by_article = transactions.groupby("article_id")["price"].median()
    transactions = transactions.tail(interaction_limit)

    customer_ids = sorted(transactions["customer_id"].dropna().unique())
    user_map = {customer_id: index for index, customer_id in enumerate(customer_ids)}
    product_map = {article_id: index for index, article_id in enumerate(selected["article_id"].astype(str))}
    images_dir = source_dir / "images"
    products = pd.DataFrame({
        "product_id": selected["article_id"].astype(str).map(product_map).astype(int),
        "product_name": selected["prod_name"].astype(str).str.strip(),
        "category": selected["product_group_name"].astype(str).str.strip(),
        "description": selected["detail_desc"].astype(str).str.strip(),
        "price": 0.0,
        "image_url": [
            _find_image(images_dir, article_id) if images_dir.exists() else ""
            for article_id in selected["article_id"].astype(str)
        ],
    })
    products["price"] = selected["article_id"].astype(str).map(price_by_article).fillna(0.0).astype(float)
    products["price"] = (products["price"] * 100).round(2)
    products.loc[products["price"] <= 0, "price"] = 29.99

    interactions = pd.DataFrame({
        "user_id": transactions["customer_id"].map(user_map).astype(int),
        "product_id": transactions["article_id"].map(product_map).astype(int),
        "event_type": "purchase",
        "rating": 5,
        "timestamp": transactions["t_dat"].dt.strftime("%Y-%m-%dT%H:%M:%S"),
    }).drop_duplicates(["user_id", "product_id", "timestamp"])

    DATA_DIR.mkdir(exist_ok=True)
    products.to_csv(DATA_DIR / "raw_products.csv", index=False)
    interactions.to_csv(DATA_DIR / "raw_interactions.csv", index=False)
    pd.DataFrame({"user_id": list(user_map.values()), "source_customer_id": list(user_map.keys())}).to_csv(DATA_DIR / "users.csv", index=False)
    print(f"[SUCCESS] H&M products: {len(products)} across {products['category'].nunique()} groups")
    print(f"[SUCCESS] H&M purchase interactions: {len(interactions)} from {interactions['user_id'].nunique()} users")
    print(f"[INFO] Products with local images: {(products['image_url'] != '').sum()}/{len(products)}")
    if customers is not None:
        print(f"[INFO] Source customers.csv rows available: {len(customers)}")
    return products, interactions


def main():
    parser = argparse.ArgumentParser(description="Curate the official H&M dataset")
    parser.add_argument("--source-dir", type=Path, default=DEFAULT_SOURCE_DIR)
    parser.add_argument("--products", type=int, default=400)
    parser.add_argument("--interactions", type=int, default=25_000)
    args = parser.parse_args()
    load_hm_data(args.source_dir, args.products, args.interactions)


if __name__ == "__main__":
    main()