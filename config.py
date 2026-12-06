"""Central configuration. Loads .env and exposes validated settings."""
import os
from pathlib import Path

import streamlit as st

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent

# ── Paths ─────────────────────────────────────────────────────
CHROMA_DIR = BASE_DIR / os.getenv("CHROMA_PERSIST_DIR", "data/chroma_store")
CHROMA_DIR.mkdir(parents=True, exist_ok=True)

DOCUMENTS_DIR = BASE_DIR / "data" / "documents"
DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)

# ── LLM ───────────────────────────────────────────────────────
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq").strip().lower()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "").strip() or None

# ── VirusTotal ────────────────────────────────────────────────
VIRUSTOTAL_API_KEY = os.getenv("VIRUSTOTAL_API_KEY", "").strip()

# ── RAG ───────────────────────────────────────────────────────
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
)
MAX_PDF_MB = int(os.getenv("MAX_PDF_MB", "15"))
MAX_PDF_BYTES = MAX_PDF_MB * 1024 * 1024


def llm_is_configured() -> bool:
    """Return True only when the selected provider has a usable key."""
    if LLM_PROVIDER == "groq":
        return bool(GROQ_API_KEY)
    if LLM_PROVIDER == "gemini":
        return bool(GEMINI_API_KEY)
    if LLM_PROVIDER == "openai":
        return bool(OPENAI_API_KEY)
    return False


def vt_is_configured() -> bool:
    return bool(VIRUSTOTAL_API_KEY)


def active_provider_label() -> str:
    """Human-readable provider name for the UI badge."""
    if not llm_is_configured():
        return "Demo Mode (no LLM key)"
    return {
        "groq": f"Groq · {GROQ_MODEL}",
        "gemini": f"Gemini · {GEMINI_MODEL}",
        "openai": f"OpenAI · {OPENAI_MODEL}",
    }.get(LLM_PROVIDER, LLM_PROVIDER)