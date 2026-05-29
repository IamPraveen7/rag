"""
Run from your project root (same folder as main.py):

    uvicorn server:app --reload

FastAPI will be available at http://localhost:8000
React dev server proxies /api/* there automatically.
"""
from api.app import app  # noqa: F401

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)
