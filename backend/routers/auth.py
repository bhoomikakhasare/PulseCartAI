"""Lightweight account and preference endpoints for the local shopping app."""

import hashlib
import hmac
import os
from fastapi import APIRouter, Depends, HTTPException
from pymongo import ReturnDocument
from pymongo.database import Database

from backend.catalog import enrich_product
from backend.database import get_db
from backend.schemas import LoginRequest, PreferencesRequest, UserResponse, SignupRequest

router = APIRouter(prefix="/auth", tags=["Auth"])


def _hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 120_000)
    return f"{salt.hex()}${digest.hex()}"


def _check_password(password: str, stored: str) -> bool:
    salt, expected = stored.split("$", 1)
    actual = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 120_000).hex()
    return hmac.compare_digest(actual, expected)


def _user_response(user: dict) -> UserResponse:
    return UserResponse(
        id=int(user["user_id"]),
        name=user["name"],
        email=user["email"],
        preferences=user.get("preferences", {}),
    )


@router.post("/signup", response_model=UserResponse, status_code=201)
def signup(payload: SignupRequest, db: Database = Depends(get_db)):
    users = db["users"]
    if users.find_one({"email": payload.email.lower().strip()}):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    latest = users.find_one(sort=[("user_id", -1)])
    user = {
        "user_id": int(latest["user_id"]) + 1 if latest else 100000,
        "name": payload.name.strip(),
        "email": payload.email.lower().strip(),
        "password_hash": _hash_password(payload.password),
        "preferences": {},
    }
    users.insert_one(user)
    return _user_response(user)


@router.post("/login", response_model=UserResponse)
def login(payload: LoginRequest, db: Database = Depends(get_db)):
    user = db["users"].find_one({"email": payload.email.lower().strip()})
    if not user or not _check_password(payload.password, user.get("password_hash", "")):
        raise HTTPException(status_code=401, detail="Email or password is incorrect")
    return _user_response(user)


@router.put("/{user_id}/preferences", response_model=UserResponse)
def update_preferences(user_id: int, payload: PreferencesRequest, db: Database = Depends(get_db)):
    result = db["users"].find_one_and_update(
        {"user_id": user_id},
        {"$set": {"preferences": payload.model_dump(exclude_none=True)}},
        return_document=ReturnDocument.AFTER,
    )
    if not result:
        raise HTTPException(status_code=404, detail="User not found")
    return _user_response(result)