"""
Auth Routes — /api/auth
"""

from fastapi import APIRouter, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from fastapi import Depends
from datetime import datetime

from app.models.schemas import UserCreate, UserOut
from app.api.dependencies.auth import (
    hash_password, verify_password, create_access_token, get_current_active_user
)
from app.database.mongodb import get_collection
from app.utils.logger import get_logger

# Alias to avoid circular naming confusion in route decorator
get_current_active_user_lazy = get_current_active_user

logger = get_logger(__name__)
router = APIRouter(prefix="/api/auth", tags=["Auth"])


@router.post("/register", status_code=201)
async def register(body: UserCreate):
    users = get_collection("users")

    # Check duplicate email
    existing = await users.find_one({"email": body.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    doc = {
        "username": body.username,
        "email": body.email,
        "hashed_password": hash_password(body.password),
        "created_at": datetime.utcnow(),
        "is_active": True,
    }
    result = await users.insert_one(doc)
    logger.info("New user registered: %s", body.email)

    return {
        "id": str(result.inserted_id),
        "username": body.username,
        "email": body.email,
    }


@router.post("/login")
async def login(form: OAuth2PasswordRequestForm = Depends()):
    users = get_collection("users")
    user = await users.find_one({"email": form.username})

    if not user or not verify_password(form.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token({"sub": str(user["_id"]), "email": user["email"]})
    logger.info("User logged in: %s", user["email"])
    return {"access_token": token, "token_type": "bearer"}


@router.get("/me")
async def me(current_user: dict = Depends(get_current_active_user_lazy)):
    """Return profile of the logged-in user."""
    return current_user
