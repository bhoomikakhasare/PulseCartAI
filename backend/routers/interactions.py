"""
Interactions Router — MongoDB
Endpoint for logging user interaction events (views, clicks, purchases, ratings) into MongoDB.
"""

from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pymongo.database import Database

from backend.database import get_db
from backend.schemas import InteractionCreate, InteractionResponse

router = APIRouter(tags=["Interactions"])


@router.post("/interactions", response_model=InteractionResponse, status_code=201)
def log_interaction(
    interaction: InteractionCreate,
    db: Database = Depends(get_db),
):
    """
    Log a user interaction event into MongoDB.
    
    Validates that the product exists. Requires a rating (1-5) if event_type is "rating".
    """
    # Validate product exists in MongoDB
    product = db["products"].find_one({"product_id": interaction.product_id})
    if not product:
        raise HTTPException(
            status_code=404,
            detail=f"Product {interaction.product_id} not found",
        )

    # Validate rating is provided for rating events
    if interaction.event_type == "rating" and interaction.rating is None:
        raise HTTPException(
            status_code=422,
            detail="Rating (1-5) is required when event_type is 'rating'",
        )

    # Insert interaction document into MongoDB
    doc = {
        "user_id": interaction.user_id,
        "product_id": interaction.product_id,
        "event_type": interaction.event_type,
        "rating": interaction.rating,
        "timestamp": datetime.utcnow(),
    }
    result = db["interactions"].insert_one(doc)

    return InteractionResponse(
        id=str(result.inserted_id),
        user_id=doc["user_id"],
        product_id=doc["product_id"],
        event_type=doc["event_type"],
        rating=doc["rating"],
        timestamp=doc["timestamp"],
    )
