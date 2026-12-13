"""
MongoDB Document Models
Helpers and validation definitions for documents stored in MongoDB collections.
"""

from typing import Optional, Dict, Any
from datetime import datetime


class ProductDocument:
    """Helper representing a document in the 'products' collection."""
    @staticmethod
    def to_dict(
        product_id: int,
        product_name: str,
        category: str,
        price: float,
        description: str = "",
    ) -> Dict[str, Any]:
        return {
            "product_id": int(product_id),
            "product_name": product_name,
            "category": category,
            "price": float(price),
            "description": description,
        }


class InteractionDocument:
    """Helper representing a document in the 'interactions' collection."""
    @staticmethod
    def to_dict(
        user_id: int,
        product_id: int,
        event_type: str,
        rating: Optional[int] = None,
        timestamp: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        return {
            "user_id": int(user_id),
            "product_id": int(product_id),
            "event_type": event_type,
            "rating": rating,
            "timestamp": timestamp or datetime.utcnow(),
        }
