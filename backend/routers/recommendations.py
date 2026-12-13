"""
Recommendations Router
Endpoints for personalized recommendations, similar products, and trending.
"""

from fastapi import APIRouter, HTTPException, Query, Request
from backend.catalog import enrich_product
from backend.database import get_db
from backend.schemas import RecommendationResponse, RecommendedProduct

router = APIRouter(tags=["Recommendations"])


def _enrich_products(product_ids_scores: list, products_lookup: dict) -> list[RecommendedProduct]:
    """Convert (product_id, score) tuples to full RecommendedProduct objects."""
    results = []
    for pid, score in product_ids_scores:
        product = products_lookup.get(pid)
        if product:
            results.append(RecommendedProduct(
                product_id=pid,
                product_name=product["product_name"],
                category=product["category"],
                description=product["description"],
                price=product["price"],
                brand=product.get("brand", ""),
                rating=product.get("rating", 0),
                review_count=product.get("review_count", 0),
                quantity=product.get("quantity", 0),
                image_url=product.get("image_url", ""),
                score=round(score, 4),
            ))
    return results


def _hybrid_recommendations(user_id: int, recs: list, dataset_signals: dict) -> list:
    """Blend SVD predictions with the external personalized dataset when available."""
    user_signals = dataset_signals.get(user_id, {})
    if not user_signals:
        return recs

    blended = []
    seen_products = set()
    for product_id, score in recs:
        seen_products.add(product_id)
        signal = user_signals.get(product_id)
        if not signal:
            blended.append((product_id, score))
            continue
        dataset_score = (
            0.45 * signal["purchase_probability"]
            + 0.25 * signal["personalization_factor"]
            + 0.15 * signal["similarity"]
            + 0.10 * signal["rating"]
            + 0.05 * signal["recommended"]
        )
        blended.append((product_id, 0.65 * score + 0.35 * (dataset_score * 5)))

    # Let strong external dataset matches enter the feed even when SVD ranked
    # them below its precomputed top-20 cutoff.
    for product_id, signal in user_signals.items():
        if product_id in seen_products:
            continue
        dataset_score = (
            0.45 * signal["purchase_probability"]
            + 0.25 * signal["personalization_factor"]
            + 0.15 * signal["similarity"]
            + 0.10 * signal["rating"]
            + 0.05 * signal["recommended"]
        )
        blended.append((product_id, dataset_score * 5))
    return sorted(blended, key=lambda item: item[1], reverse=True)


@router.get("/recommendations/{user_id}", response_model=RecommendationResponse)
def get_recommendations(
    user_id: int,
    n: int = Query(10, ge=1, le=20, description="Number of recommendations"),
    request: Request = None,
    category: str = Query(None),
    brand: str = Query(None),
    min_price: float = Query(None, ge=0),
    max_price: float = Query(None, ge=0),
    sort: str = Query("match", pattern="^(match|price|rating|reviews)$"),
):
    """
    Get personalized product recommendations for a user.
    
    Uses collaborative filtering (SVD) for known users.
    Falls back to trending products for unknown/cold-start users.
    """
    collab_recs = request.app.state.collab_recommendations
    trending = request.app.state.trending_products
    products_lookup = request.app.state.products_lookup
    dataset_signals = getattr(request.app.state, "dataset_signals", {})
    user = get_db()["users"].find_one({"user_id": user_id}, {"preferences": 1})
    preferences = (user or {}).get("preferences", {})

    def ranked_candidates(candidates):
        ranked = []
        for product_id, score in candidates:
            product = products_lookup.get(product_id)
            if not product:
                continue
            product = enrich_product(product)
            if category and product["category"].lower() != category.lower():
                continue
            if brand and product["brand"].lower() != brand.lower():
                continue
            if max_price is not None and product["price"] > max_price:
                continue
            if min_price is not None and product["price"] < min_price:
                continue
            adjusted = float(score)
            if product["category"] in preferences.get("categories", []):
                adjusted += 1.4
            if product["brand"] in preferences.get("brands", []):
                adjusted += 1.0
            if preferences.get("budget") and product["price"] <= preferences["budget"]:
                adjusted += 0.8
            if sort != "match":
                sort_key = {"price": "price", "rating": "rating", "reviews": "review_count"}[sort]
                adjusted = product[sort_key]
            ranked.append((product_id, adjusted))
        return sorted(ranked, key=lambda item: item[1], reverse=sort != "price")[:n]

    # Try collaborative filtering first
    if user_id in collab_recs:
        recs = ranked_candidates(_hybrid_recommendations(user_id, collab_recs[user_id], dataset_signals))
        enriched = _enrich_products(recs, products_lookup)
        return RecommendationResponse(
            user_id=user_id,
            source="hybrid_personalized" if user_id in dataset_signals else "collaborative",
            recommendations=enriched,
        )

    # Fallback to trending for unknown users (cold-start)
    recs = ranked_candidates(trending)
    enriched = _enrich_products(recs, products_lookup)
    return RecommendationResponse(
        user_id=user_id,
        source="trending",
        recommendations=enriched,
    )


@router.get("/similar/{product_id}", response_model=RecommendationResponse)
def get_similar_products(
    product_id: int,
    n: int = Query(10, ge=1, le=20, description="Number of similar products"),
    request: Request = None,
):
    """
    Get products similar to the given product using content-based filtering (TF-IDF).
    """
    similar_products = request.app.state.similar_products
    products_lookup = request.app.state.products_lookup

    if product_id not in similar_products:
        raise HTTPException(status_code=404, detail=f"Product {product_id} not found")

    recs = similar_products[product_id][:n]
    enriched = _enrich_products(recs, products_lookup)

    return RecommendationResponse(
        user_id=None,
        source="content_based",
        recommendations=enriched,
    )


@router.get("/trending", response_model=RecommendationResponse)
def get_trending(
    n: int = Query(10, ge=1, le=20, description="Number of trending products"),
    request: Request = None,
):
    """
    Get trending/popular products.
    Based on interaction volume and average rating — useful as cold-start fallback.
    """
    trending = request.app.state.trending_products
    products_lookup = request.app.state.products_lookup

    recs = trending[:n]
    enriched = _enrich_products(recs, products_lookup)

    return RecommendationResponse(
        user_id=None,
        source="trending",
        recommendations=enriched,
    )
