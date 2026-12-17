"""
Pydantic Schemas
Request/response validation models for the API.
"""

from pydantic import BaseModel, Field, model_validator
from typing import Optional
from datetime import datetime


# ─── Product Schemas ──────────────────────────────────────────────────────────

class ProductBase(BaseModel):
    product_id: int
    product_name: str
    category: str
    description: str = ""
    price: float
    brand: str = ""
    rating: float = 0
    review_count: int = 0
    quantity: int = 0
    image_url: str = ""

class ProductResponse(ProductBase):
    """Single product response."""
    class Config:
        from_attributes = True  # Pydantic v2: allows ORM model → schema conversion


class ProductListResponse(BaseModel):
    """Paginated product list response."""
    products: list[ProductResponse]
    total: int
    page: int
    per_page: int
    total_pages: int


# ─── Interaction Schemas ──────────────────────────────────────────────────────

class InteractionCreate(BaseModel):
    """Request body for logging a new interaction."""
    user_id: int = Field(..., ge=0, description="User ID")
    product_id: int = Field(..., ge=0, description="Product ID")
    event_type: str = Field(
        ...,
        pattern="^(view|click|save|unsave|add_to_cart|purchase|rating)$",
        description="Type of interaction: view, click, save, unsave, add_to_cart, purchase, or rating",
    )
    rating: Optional[int] = Field(
        None,
        ge=1,
        le=5,
        description="Rating (1-5), only required for 'rating' event_type",
    )

    @model_validator(mode="after")
    def validate_rating_event(self):
        if self.event_type == "rating" and self.rating is None:
            raise ValueError("rating is required when event_type is 'rating'")
        if self.event_type != "rating" and self.rating is not None:
            raise ValueError("rating is only allowed when event_type is 'rating'")
        return self


class InteractionResponse(BaseModel):
    """Response after logging an interaction."""
    id: str | int
    user_id: int
    product_id: int
    event_type: str
    rating: Optional[int] = None
    timestamp: datetime

    class Config:
        from_attributes = True


# ─── Recommendation Schemas ──────────────────────────────────────────────────

class RecommendedProduct(BaseModel):
    """A product with its recommendation/similarity score."""
    product_id: int
    product_name: str
    category: str
    description: str = ""
    price: float
    brand: str = ""
    rating: float = 0
    review_count: int = 0
    quantity: int = 0
    image_url: str = ""
    score: float = Field(..., description="Recommendation or similarity score")


class RecommendationResponse(BaseModel):
    """Response for recommendation endpoints."""
    user_id: Optional[int] = None
    source: str = Field(
        ...,
        description="Algorithm used: collaborative, hybrid_personalized, behavioral_personalized, content_based, or trending",
    )
    recommendations: list[RecommendedProduct]


class SignupRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    email: str = Field(..., min_length=5)
    password: str = Field(..., min_length=6)


class LoginRequest(BaseModel):
    email: str
    password: str


class PreferencesRequest(BaseModel):
    age: Optional[int] = Field(None, ge=13, le=120)
    age_band: Optional[str] = None
    gender: Optional[str] = None
    categories: list[str] = []
    brands: list[str] = []
    favorite_products: list[str] = []
    budget: Optional[float] = Field(None, gt=0)
    price_band: Optional[str] = None
    colors: list[str] = []
    materials: list[str] = []
    sizes: list[str] = []
    occasions: list[str] = []
    shopping_priorities: list[str] = []
    pros: list[str] = []
    cons: list[str] = []
    profile_photo: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    preferences: dict = {}


# ─── Health Check ─────────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str
    models_loaded: bool
    product_count: int
