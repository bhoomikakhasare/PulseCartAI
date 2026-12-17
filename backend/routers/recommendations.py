"""
Recommendations Router
Endpoints for personalized recommendations, similar products, and trending.
"""

from fastapi import APIRouter, HTTPException, Query, Request
from backend.catalog import enrich_product
from backend.database import get_db
from backend.schemas import RecommendationResponse, RecommendedProduct

router = APIRouter(tags=["Recommendations"])


def _cap_product_name_repeats(candidates: list, products_lookup: dict, limit: int) -> list:
    """Keep at most two variants of a named product while filling the requested list."""
    results = []
    seen_ids = set()
    name_counts = {}
    for product_id, score in candidates:
        if product_id in seen_ids:
            continue
        product = products_lookup.get(product_id)
        if not product:
            continue
        name = " ".join(str(product.get("product_name", "")).casefold().split())
        if name.endswith(" studio edition"):
            name = name[:-len(" studio edition")].rstrip()
        name_key = name or f"product:{product_id}"
        if name_counts.get(name_key, 0) >= 2:
            continue
        seen_ids.add(product_id)
        name_counts[name_key] = name_counts.get(name_key, 0) + 1
        results.append((product_id, score))
        if len(results) >= limit:
            break
    return results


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


def _behavioral_scores(interactions: list, products_lookup: dict, similar_products: dict) -> tuple[dict, set]:
    """Score unseen products from a user's recent shopping activity."""
    event_weights = {
        "view": 0.5,
        "click": 1.0,
        "save": 2.0,
        "unsave": -2.0,
        "add_to_cart": 3.0,
        "purchase": 4.0,
    }
    scores = {}
    category_scores = {}
    brand_scores = {}
    seen_products = set()

    for index, interaction in enumerate(interactions):
        product_id = int(interaction["product_id"])
        seen_products.add(product_id)
        if interaction.get("event_type") == "rating":
            weight = float(interaction.get("rating", 3)) - 3
        else:
            weight = event_weights.get(interaction.get("event_type"), 0)
        weight *= 0.9 ** index
        if not weight:
            continue

        product = products_lookup.get(product_id)
        if product:
            category = product.get("category")
            brand = product.get("brand")
            if category:
                category_scores[category] = category_scores.get(category, 0) + weight * 0.2
            if brand:
                brand_scores[brand] = brand_scores.get(brand, 0) + weight * 0.1

        for related_id, similarity in similar_products.get(product_id, []):
            related_id = int(related_id)
            if related_id not in seen_products:
                scores[related_id] = scores.get(related_id, 0) + weight * max(float(similarity), 0) * 1.5

    for product_id, product in products_lookup.items():
        product_id = int(product_id)
        if product_id in seen_products:
            continue
        scores[product_id] = scores.get(product_id, 0) + category_scores.get(product.get("category"), 0)
        scores[product_id] += brand_scores.get(product.get("brand"), 0)

    return scores, seen_products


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
    
    Blends SVD recommendations with recent behavior for users with history.
    Starts new or inactive users with trending products.
    """
    collab_recs = request.app.state.collab_recommendations
    trending = request.app.state.trending_products
    products_lookup = request.app.state.products_lookup
    dataset_signals = getattr(request.app.state, "dataset_signals", {})
    similar_products = getattr(request.app.state, "similar_products", {})
    user = get_db()["users"].find_one({"user_id": user_id}, {"preferences": 1})
    preferences = (user or {}).get("preferences", {})
    interactions = list(
        get_db()["interactions"]
        .find(
            {"user_id": user_id},
            {"_id": 0, "product_id": 1, "event_type": 1, "rating": 1},
        )
        .sort("timestamp", -1)
        .limit(50)
    )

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
            adjusted = max(0.0, float(score))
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
        ranked.sort(key=lambda item: item[1], reverse=sort != "price")
        return _cap_product_name_repeats(ranked, products_lookup, n)

    if interactions:
        behavior_scores, seen_products = _behavioral_scores(
            interactions, products_lookup, similar_products
        )
        base_recommendations = (
            _hybrid_recommendations(user_id, collab_recs[user_id], dataset_signals)
            if user_id in collab_recs
            else trending
        )
        combined_scores = {
            product_id: float(score) * 0.2
            for product_id, score in base_recommendations
            if product_id not in seen_products
        }
        for product_id, score in behavior_scores.items():
            if product_id not in seen_products:
                combined_scores[product_id] = combined_scores.get(product_id, 0) + score
        recs = ranked_candidates(list(combined_scores.items()))
        source = (
            "hybrid_personalized"
            if user_id in collab_recs or user_id in dataset_signals
            else "behavioral_personalized"
        )
    elif user_id in collab_recs:
        recs = ranked_candidates(
            _hybrid_recommendations(user_id, collab_recs[user_id], dataset_signals)
        )
        source = "hybrid_personalized" if user_id in dataset_signals else "collaborative"
    else:
        recs = ranked_candidates(trending)
        source = "trending"

    enriched = _enrich_products(recs, products_lookup)
    return RecommendationResponse(
        user_id=user_id,
        source=source,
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

    recs = _cap_product_name_repeats(similar_products[product_id], products_lookup, n)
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

    recs = _cap_product_name_repeats(trending, products_lookup, n)
    enriched = _enrich_products(recs, products_lookup)

    return RecommendationResponse(
        user_id=None,
        source="trending",
        recommendations=enriched,
    )
