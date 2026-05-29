"""
Per-user RAG instance manager.

Each authenticated user gets their own isolated RAGSearch object,
keyed by user_id. Instances are created lazily and cached in memory.

The cache is invalidated when a user updates their API key so the
next request rebuilds RAGSearch with the new key.
"""
import sys
import os
import threading

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.search import RAGSearch  # noqa: E402

_instances: dict[str, RAGSearch] = {}
_lock = threading.Lock()

DATA_ROOT = os.path.join(os.path.dirname(__file__), "..", "data")


def get_user_data_dir(user_id: str) -> str:
    path = os.path.join(DATA_ROOT, user_id)
    os.makedirs(path, exist_ok=True)
    return path


def get_rag(user_id: str, groq_api_key: str) -> RAGSearch:
    """
    Return the RAGSearch instance for this user.
    If the cached instance was built with a different key, it is evicted
    and rebuilt so key updates take effect immediately.
    """
    with _lock:
        instance = _instances.get(user_id)

        # Rebuild if missing or if the key has changed
        if instance is None or getattr(instance, "_groq_api_key", None) != groq_api_key:
            data_dir = get_user_data_dir(user_id)
            new_instance = RAGSearch(
                groq_api_key=groq_api_key,
                persist_dir=os.path.join(data_dir, "faiss_store"),
            )
            new_instance._groq_api_key = groq_api_key  # track for change detection

            # Auto-index existing documents (handles server restarts)
            try:
                from src.data_loader import load_all_documents
                docs = load_all_documents(data_dir)
                if docs:
                    new_instance.vectorstore.build_from_documents(docs)
                    print(f"[RAGManager] Auto-indexed {len(docs)} pages for user {user_id}")
            except Exception as e:
                print(f"[RAGManager] Warning: could not auto-index for {user_id}: {e}")

            _instances[user_id] = new_instance

    return _instances[user_id]


def reset_rag(user_id: str) -> None:
    """Evict a user's cached instance (e.g. after all docs deleted)."""
    with _lock:
        _instances.pop(user_id, None)
