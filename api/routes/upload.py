import os
import shutil
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from pydantic import BaseModel
from typing import List

from api.auth import get_current_user
from api.rag_manager import get_rag, get_user_data_dir, reset_rag
from src.data_loader import load_all_documents

router = APIRouter()


# ── Models ────────────────────────────────────────────────────────────────────
class UploadResponse(BaseModel):
    message: str
    uploaded: List[str]
    total_documents: int


class DocumentListResponse(BaseModel):
    documents: List[str]
    total: int


# ── Helpers ───────────────────────────────────────────────────────────────────
def _safe_filename(filename: str) -> str:
    """Strip any path components to prevent directory traversal attacks."""
    return os.path.basename(filename)


def _rebuild_index(user_id: str, data_dir: str) -> None:
    """Reload all PDFs for this user and rebuild their FAISS index."""
    rag = get_rag(user_id)
    docs = load_all_documents(data_dir)
    if docs:
        rag.vectorstore.build_from_documents(docs)
        print(f"[Upload] Index rebuilt: {len(docs)} pages for user {user_id}")
    else:
        # No documents left — clear the index
        rag.vectorstore.index = None
        rag.vectorstore.metadata = []
        print(f"[Upload] No documents left; index cleared for user {user_id}")


# ── Endpoints ─────────────────────────────────────────────────────────────────
@router.post("/upload", response_model=UploadResponse)
async def upload_documents(
    files: List[UploadFile] = File(...),
    current_user: dict = Depends(get_current_user),
):
    """
    Upload one or more PDFs into the current user's private document store,
    then rebuild their personal vector index.
    """
    data_dir = get_user_data_dir(current_user["user_id"])

    # Validate all files are PDFs before writing any to disk
    for file in files:
        safe_name = _safe_filename(file.filename)
        if not safe_name.lower().endswith(".pdf"):
            raise HTTPException(
                status_code=400,
                detail=f"'{file.filename}' is not a PDF. Only PDF files are supported.",
            )

    uploaded_names: List[str] = []
    for file in files:
        safe_name = _safe_filename(file.filename)
        dest = os.path.join(data_dir, safe_name)
        with open(dest, "wb") as f:
            shutil.copyfileobj(file.file, f)
        uploaded_names.append(safe_name)
        print(f"[Upload] Saved {dest} for user {current_user['username']}")

    # Rebuild this user's vector store
    try:
        docs = load_all_documents(data_dir)
        if not docs:
            raise HTTPException(
                status_code=422,
                detail="No content could be extracted from the uploaded PDFs.",
            )
        rag = get_rag(current_user["user_id"])
        rag.vectorstore.build_from_documents(docs)
        print(f"[Upload] Index rebuilt: {len(docs)} pages for user {current_user['username']}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to index documents: {str(e)}")

    all_pdfs = [f for f in os.listdir(data_dir) if f.lower().endswith(".pdf")]

    return UploadResponse(
        message="Documents uploaded and indexed successfully.",
        uploaded=uploaded_names,
        total_documents=len(all_pdfs),
    )


@router.get("/documents", response_model=DocumentListResponse)
async def list_documents(current_user: dict = Depends(get_current_user)):
    """List PDFs in the current user's private document store."""
    data_dir = get_user_data_dir(current_user["user_id"])
    pdfs = sorted([f for f in os.listdir(data_dir) if f.lower().endswith(".pdf")])
    return DocumentListResponse(documents=pdfs, total=len(pdfs))


@router.delete("/documents/{filename}")
async def delete_document(
    filename: str,
    current_user: dict = Depends(get_current_user),
):
    """
    Delete a PDF from the current user's store and rebuild their index.
    Only the owner of the document can delete it.
    """
    safe_name = _safe_filename(filename)
    data_dir = get_user_data_dir(current_user["user_id"])
    path = os.path.join(data_dir, safe_name)

    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="File not found.")

    os.remove(path)
    print(f"[Upload] Deleted {path} for user {current_user['username']}")

    _rebuild_index(current_user["user_id"], data_dir)

    return {"message": f"'{safe_name}' deleted and index updated."}
