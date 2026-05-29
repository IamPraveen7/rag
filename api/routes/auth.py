from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from api.auth import (
    create_user, get_user, verify_password,
    create_access_token, get_current_user, save_api_key,
)

router = APIRouter(prefix="/auth", tags=["auth"])


# ── Models ────────────────────────────────────────────────────────────────────
class RegisterRequest(BaseModel):
    username: str
    password: str


class LoginRequest(BaseModel):
    username: str
    password: str


class ApiKeyRequest(BaseModel):
    groq_api_key: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user_id: str
    username: str
    has_api_key: bool          # ← tells the frontend whether to show the key prompt


# ── Helpers ───────────────────────────────────────────────────────────────────
def _token_response(user: dict) -> TokenResponse:
    token = create_access_token({"sub": user["username"]})
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user_id=user["user_id"],
        username=user["username"],
        has_api_key=bool(user.get("groq_api_key")),
    )


# ── Endpoints ─────────────────────────────────────────────────────────────────
@router.post("/register", response_model=TokenResponse, status_code=201)
async def register(req: RegisterRequest):
    if not req.username.strip() or not req.password.strip():
        raise HTTPException(status_code=422, detail="Username and password cannot be empty.")
    if len(req.password) < 8:
        raise HTTPException(status_code=422, detail="Password must be at least 8 characters.")
    user = create_user(req.username.strip().lower(), req.password)
    return _token_response(user)


@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest):
    user = get_user(req.username.strip().lower())
    if not user or not verify_password(req.password, user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Invalid username or password.")
    return _token_response(user)


@router.get("/me")
async def me(current_user: dict = Depends(get_current_user)):
    return {
        "user_id":     current_user["user_id"],
        "username":    current_user["username"],
        "has_api_key": bool(current_user.get("groq_api_key")),
    }


@router.put("/apikey", status_code=204)
async def update_api_key(
    req: ApiKeyRequest,
    current_user: dict = Depends(get_current_user),
):
    """Save or replace the user's Groq API key."""
    if not req.groq_api_key.strip():
        raise HTTPException(status_code=422, detail="API key cannot be empty.")
    save_api_key(current_user["username"], req.groq_api_key.strip())
