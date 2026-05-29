import os
import logging
from src.vectorstore import FaissVectorStore
from langchain_groq import ChatGroq
from langchain_classic.chains.conversational_retrieval.base import (
    ConversationalRetrievalChain,
)
from langchain_classic.memory import ConversationBufferWindowMemory
from langchain_classic.retrievers.multi_query import MultiQueryRetriever
from langchain_core.retrievers import BaseRetriever
from langchain_core.documents import Document
from langchain_classic.prompts import PromptTemplate
from pydantic import Field
from typing import Any, List

logging.basicConfig()
logging.getLogger("langchain.retrievers.multi_query").setLevel(logging.INFO)


class CustomRetriever(BaseRetriever):
    vectorstore: Any = Field(exclude=True)
    top_k: int = 5

    def _get_relevant_documents(
        self, query: str, *, run_manager=None
    ) -> List[Document]:
        if self.vectorstore.index is None:
            return []
        results = self.vectorstore.query(query, self.top_k)
        docs = [
            Document(page_content=r["page_content"], metadata=r["metadata"])
            for r in results
        ]
        return docs


class RAGSearch:
    def __init__(
        self,
        groq_api_key: str,                        # ← now required, no env fallback
        persist_dir: str = "faiss_store",
        llm_model: str = "llama-3.3-70b-versatile",
    ):
        os.makedirs("data", exist_ok=True)

        self.vectorstore = FaissVectorStore(persist_dir=persist_dir)

        faiss_path = os.path.join(persist_dir, "faiss.index")
        meta_path  = os.path.join(persist_dir, "metadata.pkl")

        if os.path.exists(faiss_path) and os.path.exists(meta_path):
            self.vectorstore.load()
        else:
            from src.data_loader import load_all_documents
            docs = load_all_documents("data")
            if docs:
                print(f"[INFO] Found {len(docs)} pages in data/. Building index...")
                self.vectorstore.build_from_documents(docs)
            else:
                print("[INFO] No documents found. Waiting for upload via /api/upload.")

        if not groq_api_key:
            raise ValueError("No Groq API key provided.")

        self.llm = ChatGroq(
            api_key=groq_api_key, model=llm_model, temperature=0.1, max_tokens=600
        )
        print(f"[INFO] Groq LLM initialized: {llm_model}")

        self.memory = ConversationBufferWindowMemory(
            memory_key="chat_history",
            return_messages=True,
            k=5,
            output_key="answer",
        )

        base_retriever = CustomRetriever(vectorstore=self.vectorstore, top_k=7)

        custom_prompt = PromptTemplate(
            input_variables=["question"],
            template="""You are an AI language model assistant. Your task is to generate 4 different versions of the given user question to retrieve relevant documents from a vector database. By generating multiple perspectives on the user question, your goal is to help the user overcome some of the limitations of the distance-based similarity search. Provide these alternative questions separated by newlines.

            Original question: {question}""",
        )

        multi_query_retriever = MultiQueryRetriever.from_llm(
            retriever=base_retriever, llm=self.llm, prompt=custom_prompt
        )

        self.qa_chain = ConversationalRetrievalChain.from_llm(
            llm=self.llm,
            retriever=multi_query_retriever,
            memory=self.memory,
            return_source_documents=True,
            return_generated_question=True,
        )

    def search_and_chat(self, query: str, top_k: int = 5) -> dict:
        if self.vectorstore.index is None:
            return {
                "answer": "No documents have been uploaded yet. Please upload PDFs first.",
                "original_copy": query,
                "vector_search_query": query,
                "chat_history": [],
                "source_documents": [],
            }

        try:
            response = self.qa_chain.invoke({"question": query})

            answer             = response.get("answer", "")
            source_docs        = response.get("source_documents", [])
            generated_question = response.get("generated_question", query)

            raw_history = self.memory.load_memory_variables({})["chat_history"]
            formatted_history = [
                {
                    "role": "user" if msg.type == "human" else "assistant",
                    "content": msg.content,
                }
                for msg in raw_history
            ]

            seen = set()
            source_documents = []
            for doc in source_docs:
                file_path = doc.metadata.get("source", "")
                file_name = os.path.basename(file_path)
                page_no   = doc.metadata.get("page", 0)
                dedup_key = f"{file_name}:{page_no}:{doc.page_content[:80]}"
                if dedup_key in seen:
                    continue
                seen.add(dedup_key)
                source_documents.append({
                    "file_name": file_name,
                    "source":    file_path,
                    "page":      page_no,
                    "content":   doc.page_content,
                })

            return {
                "answer":              answer,
                "original_copy":       query,
                "vector_search_query": generated_question,
                "chat_history":        formatted_history,
                "source_documents":    source_documents,
            }

        except Exception as e:
            return {
                "answer":              f"An error occurred: {str(e)}",
                "original_copy":       query,
                "vector_search_query": query,
                "chat_history":        [],
                "source_documents":    [],
            }
