"""Singleton Hugging Face embedding model (runs locally, no API key)."""
from __future__ import annotations

import logging
from functools import lru_cache

import config

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_embeddings():
    """Return a cached HuggingFaceEmbeddings instance."""
    try:
        from langchain_huggingface import HuggingFaceEmbeddings

        embeddings = HuggingFaceEmbeddings(
            model_name=config.EMBEDDING_MODEL,
            encode_kwargs={"normalize_embeddings": True},
            model_kwargs={"device": "cpu"},
        )
        logger.info("Loaded embedding model: %s", config.EMBEDDING_MODEL)
        return embeddings
    except Exception as exc:  # noqa: BLE001
        logger.exception("Failed to load embedding model")
        raise RuntimeError(
            f"Embedding model could not be loaded: {exc}. "
            "Ensure `langchain-huggingface` and `sentence-transformers>=5.2` "
            "are installed."
        ) from exc