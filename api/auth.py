"""
Auth utilities: JWT creation/validation, password hashing, MongoDB user store.
"""

import os
import uuid
import hashlib
import base64
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from pymongo import MongoClient
from pymongo.collection import Collection

# ── Config ────────────────────────────────────────────────────────────────────
SECRET_KEY = os.getenv("SECRET_KEY", "change-me-before-deploying-to-production")
ALGORITHM  = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours

MONGO_URI = os.getenv("MONGO_URI")
if not MONGO_URI:
    raise RuntimeError("MONGO_URI environment variable is not set.")

# ── MongoDB client (module-level singleton) ───────────────────────────────────
_client = MongoClient(MONGO_URI)
_db     = _client["rag_app"]

def _users() -> Collection:
    return _db["users"]

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


# ── Password hashing ──────────────────────────────────────────────────────────
def _hash_password(password: str) -> str:
    digest = base64.b64encode(hashlib.sha256(password.encode()).digest())
    return bcrypt.hashpw(digest, bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    digest = base64.b64encode(hashlib.sha256(plain.encode()).digest())
    return bcrypt.checkpw(digest, hashed.encode())


# ── User store ────────────────────────────────────────────────────────────────
def get_user(username: str) -> Optional[dict]:
    return _users().find_one({"username": username}, {"_id": 0})


def create_user(username: str, password: str) -> dict:
    if get_user(username):
        raise HTTPException(status_code=400, detail="Username already exists.")
    user = {
        "user_id":         str(uuid.uuid4()),
        "username":        username,
        "hashed_password": _hash_password(password),
        "groq_api_key":    None,
    }
    _users().insert_one({**user})
    return user


def save_api_key(username: str, groq_api_key: str) -> None:
    result = _users().update_one(
        {"username": username},
        {"$set": {"groq_api_key": groq_api_key}},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found.")
    from api.rag_manager import reset_rag
    user = get_user(username)
    if user:
        reset_rag(user["user_id"])


# ── JWT ───────────────────────────────────────────────────────────────────────
def create_access_token(data: dict) -> str:
    payload = data.copy()
    payload["exp"] = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


# ── FastAPI dependency ────────────────────────────────────────────────────────
async def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if not username:
            raise exc
    except JWTError:
        raise exc

    user = get_user(username)
    if not user:
        raise exc
    return user
