"""RAG pipeline: PDF → page-aware chunks → ChromaDB → semantic retrieval."""
from __future__ import annotations

import hashlib
import logging
from pathlib import Path
from typing import List

import chromadb
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

import config
from services.embedding_service import get_embeddings

logger = logging.getLogger(__name__)

COLLECTION_NAME = "cyberlearn_documents"


def _get_chroma_client():
    return chromadb.PersistentClient(path=str(config.CHROMA_DIR))


def _get_or_create_collection():
    client = _get_chroma_client()
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


def extract_pdf_pages(file_bytes: bytes) -> List[dict]:
    """Extract text page-by-page from PDF bytes. Returns [{page, text}]."""
    import io

    reader = PdfReader(io.BytesIO(file_bytes))
    pages = []
    for page_num, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            pages.append({"page": page_num, "text": text})
    return pages


def ingest_pdf(file_bytes: bytes, filename: str) -> dict:
    """Chunk, embed, and store a PDF in ChromaDB. Returns stats."""
    if len(file_bytes) > config.MAX_PDF_BYTES:
        raise ValueError(
            f"PDF exceeds the {config.MAX_PDF_MB} MB limit."
        )

    pages = extract_pdf_pages(file_bytes)
    if not pages:
        raise ValueError("No extractable text found in this PDF.")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=900,
        chunk_overlap=150,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks = []
    for page in pages:
        for piece in splitter.split_text(page["text"]):
            if piece.strip():
                chunks.append(
                    {
                        "text": piece.strip(),
                        "page": page["page"],
                        "source": filename,
                    }
                )

    embeddings_model = get_embeddings()
    texts = [c["text"] for c in chunks]
    vectors = embeddings_model.embed_documents(texts)

    collection = _get_or_create_collection()
    ids = [
        hashlib.sha256(
            f"{filename}:{c['page']}:{i}:{c['text'][:80]}".encode()
        ).hexdigest()[:24]
        for i, c in enumerate(chunks)
    ]

    collection.add(
        ids=ids,
        documents=texts,
        embeddings=vectors,
        metadatas=[
            {"source": c["source"], "page": c["page"]} for c in chunks
        ],
    )

    return {
        "filename": filename,
        "pages": len(pages),
        "chunks": len(chunks),
        "stored": True,
    }


def retrieve(query: str, top_k: int = 5) -> List[dict]:
    """Semantic search over stored chunks."""
    collection = _get_or_create_collection()
    if collection.count() == 0:
        return []

    embeddings_model = get_embeddings()
    query_vector = embeddings_model.embed_query(query)

    results = collection.query(
        query_embeddings=[query_vector],
        n_results=min(top_k, collection.count()),
        include=["documents", "metadatas", "distances"],
    )

    chunks = []
    for doc, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        chunks.append(
            {
                "text": doc,
                "page": meta.get("page", "?"),
                "source": meta.get("source", "document"),
                "distance": round(dist, 4),
            }
        )
    return chunks


def list_documents() -> List[str]:
    """Return distinct source filenames currently indexed."""
    collection = _get_or_create_collection()
    if collection.count() == 0:
        return []
    result = collection.get(include=["metadatas"])
    sources = {m.get("source", "unknown") for m in result["metadatas"]}
    return sorted(sources)


def clear_collection() -> None:
    """Delete all vectors (used for re-indexing)."""
    client = _get_chroma_client()
    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:  # noqa: BLE001
        logger.info("Collection did not exist; nothing to delete.")