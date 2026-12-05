"""AI-powered cybersecurity quiz generator."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import List

from services import llm_service

VALID_DIFFICULTIES = ("beginner", "intermediate", "advanced")
VALID_TOPICS = (
    "Networking Security",
    "Cryptography",
    "Malware",
    "Phishing & Social Engineering",
    "Authentication",
    "Firewalls & IDS",
    "Data Protection",
    "Web Security",
)

QUIZ_SYSTEM = (
    "You are a cybersecurity quiz author. Respond ONLY with valid JSON. "
    "No prose, no markdown fences. Follow the schema exactly."
)

QUIZ_TEMPLATE = """\
Generate exactly {count} multiple-choice questions on the topic
"{topic}" at "{difficulty}" difficulty for a college student.

Return JSON in this exact shape:
{{
  "questions": [
    {{
      "question": "…",
      "options": ["A text", "B text", "C text", "D text"],
      "correct_index": 0,
      "explanation": "…"
    }}
  ]
}}

Rules:
- 4 options per question.
- correct_index is an integer 0–3.
- Explanation is 1–2 sentences.
- No duplicate questions.
"""


@dataclass
class Question:
    question: str
    options: List[str]
    correct_index: int
    explanation: str


@dataclass
class Quiz:
    topic: str
    difficulty: str
    questions: List[Question] = field(default_factory=list)


def _extract_json(raw: str) -> dict:
    """Best-effort JSON extraction from an LLM response."""
    raw = raw.strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        raise ValueError("No JSON object found in LLM response.")
    return json.loads(match.group(0))


def _validate(data: dict, count: int) -> List[Question]:
    """Convert raw JSON into Question objects and reject malformed items."""
    items = data.get("questions", [])
    if not isinstance(items, list):
        raise ValueError("'questions' must be a list.")

    questions: List[Question] = []
    for item in items[:count]:
        try:
            q = item["question"].strip()
            opts = [str(o).strip() for o in item["options"]]
            idx = int(item["correct_index"])
            exp = str(item.get("explanation", "")).strip()
        except (KeyError, TypeError, ValueError):
            continue
        if len(opts) != 4 or not q or not (0 <= idx <= 3):
            continue
        questions.append(Question(q, opts, idx, exp))
    return questions


def generate_quiz(
    topic: str,
    difficulty: str,
    count: int = 5,
) -> Quiz:
    if difficulty not in VALID_DIFFICULTIES:
        raise ValueError(f"Difficulty must be one of {VALID_DIFFICULTIES}.")
    if topic not in VALID_TOPICS:
        raise ValueError(f"Topic must be one of {VALID_TOPICS}.")
    count = max(3, min(count, 10))

    prompt = QUIZ_TEMPLATE.format(
        count=count, topic=topic, difficulty=difficulty
    )
    raw = llm_service.generate(
        prompt, system=QUIZ_SYSTEM, temperature=0.6, max_tokens=1600
    )

    if "Demo Mode" in raw:
        # No key → return a tiny built-in fallback quiz so UI is still usable
        return _fallback_quiz(topic, difficulty)

    try:
        data = _extract_json(raw)
        questions = _validate(data, count)
        if not questions:
            raise ValueError("LLM returned no valid questions.")
        return Quiz(topic=topic, difficulty=difficulty, questions=questions)
    except Exception:
        return _fallback_quiz(topic, difficulty)


def _fallback_quiz(topic: str, difficulty: str) -> Quiz:
    """Small hard-coded quiz for demo mode (clearly labelled in UI)."""
    sample = [
        Question(
            "Which of these is the strongest password?",
            ["password123", "Qwerty!1", "T7#kL!9mRv@2pX", "hello2024"],
            2,
            "Long passphrases mixing upper/lower/digits/symbols are strongest.",
        ),
        Question(
            "What does HTTPS primarily protect against?",
            ["Phishing emails", "Eavesdropping in transit",
             "Weak passwords", "Malware installs"],
            1,
            "HTTPS encrypts traffic in transit via TLS.",
        ),
        Question(
            "Which is a common phishing red flag?",
            ["Personalised greeting", "Requests for credentials under urgency",
             "Valid company domain", "Detailed product info"],
            1,
            "Urgent credential requests are a classic phishing indicator.",
        ),
    ]
    return Quiz(topic=topic, difficulty=difficulty, questions=sample)


def grade_quiz(quiz: Quiz, answers: dict) -> dict:
    """answers = {question_index: chosen_option_index}."""
    correct = 0
    detail = []
    for i, q in enumerate(quiz.questions):
        chosen = answers.get(i)
        ok = chosen == q.correct_index
        correct += int(ok)
        detail.append({
            "index": i,
            "correct": ok,
            "chosen": chosen,
            "expected": q.correct_index,
            "explanation": q.explanation,
        })
    total = len(quiz.questions)
    percent = round((correct / total) * 100, 1) if total else 0.0
    if percent >= 85:
        feedback = "Excellent — you clearly know this topic."
    elif percent >= 60:
        feedback = "Good foundation. Review the missed questions."
    else:
        feedback = "Keep practising — revisit the topic notes and try again."
    return {
        "correct": correct,
        "total": total,
        "percent": percent,
        "feedback": feedback,
        "detail": detail,
    }