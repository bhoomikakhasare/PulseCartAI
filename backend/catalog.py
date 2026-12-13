"""Derived catalog metadata for the generated product dataset."""

import hashlib


BRANDS = ["Nova", "Luma", "Northstar", "Morrow", "Kite", "Aster"]
IMAGE_IDS = {
    "laptop": "photo-1496181133206-80ce9b88a853",
    "headphone": "photo-1505740420928-5e560c06d30e",
    "speaker": "photo-1546435770-a3e426bf472b",
    "tablet": "photo-1544244015-0df4b3ffc6b0",
    "smartwatch": "photo-1523275335684-37898b6baf30",
    "camera": "photo-1516035069371-29a1b244cc32",
    "monitor": "photo-1527443224154-c4a3942d3acf",
    "shirt": "photo-1521572163474-6864f9cf17ab",
    "shoe": "photo-1542291026-7eec264c27ff",
    "dress": "photo-1595777457583-95e059d581b8",
    "sofa": "photo-1555041469-a586c61ea9bc",
    "coffee": "photo-1495474472287-4d71bcdd2085",
    "keyboard": "photo-1587829741301-dc798b83add3",
    "mouse": "photo-1527814050087-3793815479db",
    "jeans": "photo-1542272604-787c3835535d",
    "jacket": "photo-1551028719-00167b16eac5",
    "sneaker": "photo-1542291026-7eec264c27ff",
    "backpack": "photo-1553062407-98eeb64c6a62",
    "wallet": "photo-1627123424574-724758594e93",
    "lamp": "photo-1507473885765-e6ed057f782c",
    "chair": "photo-1505843490701-5be5d8f2f26b",
    "bottle": "photo-1602143407151-7111542de6e8",
    "power bank": "photo-1609592424809-e9f7c6c7b8a2",
    "earbuds": "photo-1590658268037-6bf12165a8df",
    "drone": "photo-1473968512647-3e447244af8f",
    "projector": "photo-1626379953822-baec19c3accd",
    "router": "photo-1606904825846-647eb07f5be2",
    "webcam": "photo-1587825140708-dfaf72ae4b04",
    "microphone": "photo-1590602847861-f357a9332bbc",
    "dress": "photo-1595777457583-95e059d581b8",
    "hoodie": "photo-1556821840-3a63f95609a7",
    "blazer": "photo-1507679799987-c73779587ccf",
    "sunglasses": "photo-1511499767150-a48a237f0083",
    "watch": "photo-1524805444758-089113d48a6d",
    "handbag": "photo-1584917865442-de89df76afd3",
    "boots": "photo-1608256246200-53e635b5b65f",
    "sofa": "photo-1555041469-a586c61ea9bc",
    "desk": "photo-1518455027359-f3f8164ba6b0",
}


def expand_products(products: list[dict]) -> list[dict]:
    """Add distinct named editions when the generated source catalog is small."""
    expanded = [dict(product) for product in products]
    for product in products[:40]:
        variant = dict(product)
        variant["product_id"] = int(product["product_id"]) + 200
        variant["product_name"] = f"{product['product_name']} Studio Edition"
        variant["description"] = f"{product['description']} Refined materials and extra everyday durability."
        variant["price"] = round(float(product["price"]) * 1.12, 2)
        expanded.append(variant)
    return expanded


def enrich_product(product: dict) -> dict:
    """Attach stable, explainable retail fields to generated products."""
    enriched = dict(product)
    text = f"{product.get('product_name', '')} {product.get('description', '')}".lower()
    product_id = int(product.get("product_id", 0))
    digest = int(hashlib.sha256(str(product_id).encode()).hexdigest()[:8], 16)
    keyword = next((key for key in IMAGE_IDS if key in text), None)
    source_image_url = product.get("image_url")
    if (
        not isinstance(source_image_url, str)
        or not source_image_url.strip()
        or source_image_url.strip().lower() in {"nan", "none"}
    ):
        source_image_url = ""
    enriched.update({
        "brand": product.get("brand") or BRANDS[product_id % len(BRANDS)],
        "rating": round(3.7 + (digest % 14) / 10, 1),
        "review_count": 80 + digest % 4200,
        "quantity": 3 + digest % 48,
        "image_url": source_image_url or (
            f"https://images.unsplash.com/{IMAGE_IDS[keyword]}?auto=format&fit=crop&w=900&q=85"
            if keyword else ""
        ),
    })
    return enriched