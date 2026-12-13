"""Validate curated image URLs against the running API."""

import argparse
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen

import pandas as pd


def validate(csv_path: Path, base_url: str, sample_size: int = 20) -> int:
    products = pd.read_csv(csv_path).dropna(subset=["image_url"])
    products = products[products["image_url"].astype(str).str.len() > 0]
    sample = products.sample(min(sample_size, len(products)), random_state=42)
    failures = 0
    for _, row in sample.iterrows():
        url = urljoin(base_url.rstrip("/") + "/", str(row["image_url"]).lstrip("/"))
        request = Request(url, method="HEAD", headers={"User-Agent": "hm-image-validator/1.0"})
        try:
            with urlopen(request, timeout=10) as response:
                ok = response.status == 200
        except Exception as exc:
            ok = False
            print(f"[FAIL] product_id={row['product_id']} {url}: {exc}")
        if ok:
            print(f"[OK]   product_id={row['product_id']} {url}")
        else:
            failures += 1
    print(f"Checked {len(sample)} image URLs: {len(sample) - failures} OK, {failures} failed")
    return failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", type=Path, default=Path(__file__).resolve().parents[1] / "data/products_clean.csv")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    raise SystemExit(1 if validate(args.csv, args.base_url) else 0)