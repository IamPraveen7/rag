from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional

from api.auth import get_current_user
from api.rag_manager import get_rag

router = APIRouter()


# ── Models ────────────────────────────────────────────────────────────────────
class QueryRequest(BaseModel):
    query: str


class SourceDocument(BaseModel):
    file_name: str
    source: str
    page: Optional[int] = None
    content: str


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatResponse(BaseModel):
    answer: str
    original_copy: str
    vector_search_query: str
    source_documents: list[SourceDocument]
    chat_history: list[ChatMessage]


# ── Endpoint ──────────────────────────────────────────────────────────────────
@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: QueryRequest,
    current_user: dict = Depends(get_current_user),
):
    if not request.query.strip():
        raise HTTPException(status_code=422, detail="Query cannot be empty.")

    groq_api_key = current_user.get("groq_api_key")
    if not groq_api_key:
        raise HTTPException(
            status_code=402,
            detail="No Groq API key configured. Please add your API key in settings.",
        )

    rag = get_rag(current_user["user_id"], groq_api_key)
    result = rag.search_and_chat(request.query)

    if result["answer"].startswith("An error occurred"):
        # Surface Groq auth/quota errors clearly so frontend can prompt key update
        msg = result["answer"]
        if "401" in msg or "invalid_api_key" in msg.lower():
            raise HTTPException(status_code=401, detail="Invalid Groq API key. Please update it.")
        if "429" in msg or "rate_limit" in msg.lower() or "quota" in msg.lower():
            raise HTTPException(status_code=429, detail="Groq API quota exceeded. Please update your API key.")
        raise HTTPException(status_code=500, detail=msg)

    return ChatResponse(
        answer=result["answer"],
        original_copy=result["original_copy"],
        vector_search_query=result["vector_search_query"],
        source_documents=[SourceDocument(**s) for s in result["source_documents"]],
        chat_history=[ChatMessage(**m) for m in result["chat_history"]],
    )
