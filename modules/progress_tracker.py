"""Session-scoped learning progress tracker.

Stored only in Streamlit's session_state. Never persisted to disk.
Resets when the browser tab closes — perfect for a demo.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List

import streamlit as st

_KEY = "cyberlearn_progress"


def _default() -> Dict[str, Any]:
    return {
        "quizzes": [],          # list of {topic, difficulty, score, total, percent, when}
        "pdfs_indexed": [],     # list of filenames
        "modules_used": set(),  # {"tutor", "phishing", "password", "url", "quiz", "pdf"}
        "started_at": datetime.utcnow().isoformat(timespec="seconds"),
    }


def _state() -> Dict[str, Any]:
    if _KEY not in st.session_state:
        st.session_state[_KEY] = _default()
    return st.session_state[_KEY]


def record_module_use(module: str) -> None:
    _state()["modules_used"].add(module)


def record_quiz(
    topic: str,
    difficulty: str,
    score: int,
    total: int,
    percent: float,
) -> None:
    s = _state()
    s["quizzes"].append({
        "topic": topic,
        "difficulty": difficulty,
        "score": score,
        "total": total,
        "percent": percent,
        "when": datetime.utcnow().isoformat(timespec="seconds"),
    })
    s["modules_used"].add("quiz")


def record_pdf(filename: str) -> None:
    s = _state()
    if filename not in s["pdfs_indexed"]:
        s["pdfs_indexed"].append(filename)
    s["modules_used"].add("pdf")


def snapshot() -> Dict[str, Any]:
    """Return a JSON-safe snapshot (set → list)."""
    s = _state()
    return {
        "quizzes": list(s["quizzes"]),
        "pdfs_indexed": list(s["pdfs_indexed"]),
        "modules_used": sorted(s["modules_used"]),
        "started_at": s["started_at"],
    }


def summary() -> Dict[str, Any]:
    """High-level metrics for the dashboard."""
    s = _state()
    quizzes: List[dict] = s["quizzes"]
    total_correct = sum(q["score"] for q in quizzes)
    total_q = sum(q["total"] for q in quizzes)
    avg = round(100 * total_correct / total_q, 1) if total_q else 0.0

    # Weakest topic by average
    by_topic: Dict[str, List[float]] = {}
    for q in quizzes:
        by_topic.setdefault(q["topic"], []).append(q["percent"])
    topic_avgs = {t: sum(v) / len(v) for t, v in by_topic.items()}
    weakest = min(topic_avgs, key=topic_avgs.get) if topic_avgs else None

    return {
        "quizzes_taken": len(quizzes),
        "total_questions": total_q,
        "average_percent": avg,
        "modules_used": len(s["modules_used"]),
        "pdfs_indexed": len(s["pdfs_indexed"]),
        "weakest_topic": weakest,
        "topic_averages": {k: round(v, 1) for k, v in topic_avgs.items()},
    }


def reset() -> None:
    st.session_state[_KEY] = _default()