"""PDF Learning Assistant (RAG)."""
from __future__ import annotations

from typing import List

from services import llm_service, rag_service


def ingest_pdf(file_bytes: bytes, filename: str) -> dict:
    """Wrapper exposing a stable API for the UI layer."""
    return rag_service.ingest_pdf(file_bytes, filename)


def list_documents() -> List[str]:
    return rag_service.list_documents()


def clear_index() -> None:
    rag_service.clear_collection()


def ask_pdf(question: str, top_k: int = 5) -> dict:
    """Retrieve from ChromaDB, then generate a grounded answer."""
    if not question or not question.strip():
        return {
            "answer": "Please type a question about the uploaded documents.",
            "sources": [],
        }

    chunks = rag_service.retrieve(question, top_k=top_k)
    if not chunks:
        return {
            "answer": (
                "No indexed documents yet. Upload a PDF on this page first. "
                "Once indexed, I can answer questions grounded in it."
            ),
            "sources": [],
        }

    prompt = llm_service.build_prompt_with_context(question, chunks)
    answer = llm_service.generate(
        prompt,
        system=(
            "You are a grounded PDF question-answering assistant. "
            "Use only the provided source excerpts. Cite as [Source N, page P]."
        ),
        temperature=0.2,
        max_tokens=900,
    )

    sources = [
        {
            "source": c["source"],
            "page": c["page"],
            "snippet": c["text"][:220],
            "distance": c["distance"],
        }
        for c in chunks
    ]
    return {"answer": answer, "sources": sources}