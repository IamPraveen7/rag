import os
import faiss
import numpy as np
import pickle
from typing import List, Any
from sentence_transformers import SentenceTransformer
from src.embedding import EmbeddingPipeline


class FaissVectorStore:
    def __init__(
        self,
        persist_dir: str = "faiss_store",
        embedding_model: str = "all-MiniLM-L6-v2",
        chunk_size: int = 500,
        chunk_overlap: int = 50,
    ):
        self.persist_dir     = persist_dir
        os.makedirs(self.persist_dir, exist_ok=True)
        self.index           = None          # None = not built yet
        self.metadata        = []
        self.embedding_model = embedding_model
        self.model           = SentenceTransformer(embedding_model)
        self.chunk_size      = chunk_size
        self.chunk_overlap   = chunk_overlap
        print(f"[INFO] Loaded embedding model: {embedding_model}")

    def build_from_documents(self, documents: List[Any]):
        if not documents:
            print("[WARN] build_from_documents called with empty document list. Skipping.")
            return

        print(f"[INFO] Building vector store from {len(documents)} raw documents...")
        emb_pipe = EmbeddingPipeline(
            model_name=self.embedding_model,
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
        )
        chunks = emb_pipe.chunk_documents(documents)

        if not chunks:
            print("[WARN] No chunks produced from documents. Skipping index build.")
            return

        metadatas = [
            {
                "page_content": chunk.page_content,
                "metadata": {
                    "source": chunk.metadata.get("source"),
                    "page":   chunk.metadata.get("page"),
                },
            }
            for chunk in chunks
        ]
        embeddings = emb_pipe.embed_chunks(chunks)

        if embeddings is None or len(embeddings) == 0:
            print("[WARN] No embeddings generated. Skipping index build.")
            return

        # Reset index and metadata before rebuilding from scratch
        self.index    = None
        self.metadata = []

        self.add_embeddings(np.array(embeddings), metadatas)
        self.save()
        print(f"[INFO] Vector store built and saved to {self.persist_dir}")

    def add_embeddings(self, embeddings: np.ndarray, metadatas: List[Any] = None):
        if embeddings is None or embeddings.size == 0:
            print("[WARN] add_embeddings called with empty array. Skipping.")
            return

        if embeddings.ndim == 1:
            embeddings = embeddings.reshape(1, -1)

        dim = embeddings.shape[1]
        if self.index is None:
            self.index = faiss.IndexFlatL2(dim)

        self.index.add(embeddings)
        if metadatas:
            self.metadata.extend(metadatas)
        print(f"[INFO] Added {embeddings.shape[0]} vectors to Faiss index.")

    def save(self):
        faiss_path = os.path.join(self.persist_dir, "faiss.index")
        meta_path  = os.path.join(self.persist_dir, "metadata.pkl")
        faiss.write_index(self.index, faiss_path)
        with open(meta_path, "wb") as f:
            pickle.dump(self.metadata, f)
        print(f"[INFO] Saved Faiss index and metadata to {self.persist_dir}")

    def load(self):
        faiss_path = os.path.join(self.persist_dir, "faiss.index")
        meta_path  = os.path.join(self.persist_dir, "metadata.pkl")
        self.index = faiss.read_index(faiss_path)
        with open(meta_path, "rb") as f:
            self.metadata = pickle.load(f)
        print(f"[INFO] Loaded Faiss index and metadata from {self.persist_dir}")

    def search(self, query_embedding: np.ndarray, top_k: int = 5) -> List:
        if self.index is None:
            return []
        D, I = self.index.search(query_embedding, top_k)
        results = []
        for idx, dist in zip(I[0], D[0]):
            if idx < 0 or idx >= len(self.metadata):
                continue
            meta = self.metadata[idx]
            results.append({
                "index":        idx,
                "distance":     dist,
                "page_content": meta["page_content"],
                "metadata":     meta["metadata"],
            })
        return results

    def query(self, query_text: str, top_k: int = 5):
        print(f"[INFO] Querying vector store for: {query_text}")
        query_embedding = self.model.encode([query_text]).astype("float32")
        return self.search(query_embedding, top_k=top_k)
