"""
Products Router — MongoDB
Endpoints for browsing and searching the product catalog stored in MongoDB.
"""

import math
import re
from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo.database import Database

from backend.database import get_db
from backend.schemas import ProductResponse, ProductListResponse
from backend.catalog import enrich_product

router = APIRouter(tags=["Products"])


@router.get("/products", response_model=ProductListResponse)
def list_products(
    search: str = Query(None, description="Search term for product name or description"),
    category: str = Query(None, description="Filter by category"),
    brand: str = Query(None, description="Filter by brand"),
    min_price: float = Query(None, ge=0, description="Minimum price"),
    max_price: float = Query(None, ge=0, description="Maximum price"),
    sort: str = Query("featured", pattern="^(featured|price_asc|price_desc|rating|reviews)$"),
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(20, ge=1, le=100, description="Items per page"),
    db: Database = Depends(get_db),
):
    """
    Paginated product listing from MongoDB with optional regex search and category filter.
    """
    query_filter = {}
    conditions = []

    # Apply search filter across name or description
    if search:
        escaped_search = re.escape(search.strip())
        conditions.append({
            "$or": [
                {"product_name": {"$regex": escaped_search, "$options": "i"}},
                {"description": {"$regex": escaped_search, "$options": "i"}},
            ]
        })

    # Apply category filter
    if category:
        escaped_category = re.escape(category.strip())
        conditions.append({
            "category": {"$regex": escaped_category, "$options": "i"}
        })

    if brand:
        conditions.append({"brand": {"$regex": re.escape(brand.strip()), "$options": "i"}})
    if min_price is not None:
        conditions.append({"price": {"$gte": min_price}})
    if max_price is not None:
        conditions.append({"price": {"$lte": max_price}})

    if len(conditions) == 1:
        query_filter = conditions[0]
    elif len(conditions) > 1:
        query_filter = {"$and": conditions}

    products_col = db["products"]

    # Total matching count
    total = products_col.count_documents(query_filter)
    total_pages = math.ceil(total / per_page) if total > 0 else 1

    sort_field = {"price_asc": "price", "price_desc": "price", "rating": "rating", "reviews": "review_count"}.get(sort, "product_id")
    sort_direction = -1 if sort in {"price_desc", "rating", "reviews"} else 1
    skip_count = (page - 1) * per_page
    cursor = (
        products_col
        .find(query_filter, {"_id": 0})
        .sort(sort_field, sort_direction)
        .skip(skip_count)
        .limit(per_page)
    )
    products = list(cursor)
    products = [enrich_product(product) for product in products]

    return ProductListResponse(
        products=[ProductResponse(**p) for p in products],
        total=total,
        page=page,
        per_page=per_page,
        total_pages=total_pages,
    )


@router.get("/products/{product_id}", response_model=ProductResponse)
def get_product(product_id: int, db: Database = Depends(get_db)):
    """Get a single product from MongoDB by product_id."""
    product = db["products"].find_one({"product_id": product_id}, {"_id": 0})
    if not product:
        raise HTTPException(status_code=404, detail=f"Product {product_id} not found")
    return ProductResponse(**enrich_product(product))
