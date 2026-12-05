"""AI Cybersecurity Tutor — conversational educational assistant."""
from __future__ import annotations

from typing import List, Dict

from services import llm_service

SYSTEM_PROMPT = (
    "You are CyberLearn AI, a friendly cybersecurity tutor for college students. "
    "Explain concepts in simple English with one concrete example per answer. "
    "Cover networking security, ethical hacking (defensive only), cryptography, "
    "malware, firewalls, phishing, authentication, and data protection. "
    "Never provide offensive exploitation instructions, working malware, "
    "or steps to attack systems you do not own. "
    "If a question drifts toward illegal activity, redirect to the defensive, "
    "educational angle. Keep answers under 300 words unless asked for depth."
)

MAX_HISTORY_TURNS = 6      # 6 user + 6 assistant = 12 messages


def _build_conversation_prompt(history: List[Dict[str, str]], question: str) -> str:
    """Fold recent history into a single prompt string."""
    recent = history[-(MAX_HISTORY_TURNS * 2):]
    lines = []
    for msg in recent:
        role = "Student" if msg["role"] == "user" else "Tutor"
        lines.append(f"{role}: {msg['content']}")
    lines.append(f"Student: {question}")
    lines.append("Tutor:")
    return "\n".join(lines)


def ask_tutor(question: str, history: List[Dict[str, str]]) -> str:
    """Return the tutor's answer and (implicitly) extend the caller's history."""
    if not question or not question.strip():
        return "Please type a cybersecurity question and I'll help."

    prompt = _build_conversation_prompt(history, question.strip())
    return llm_service.generate(
        prompt,
        system=SYSTEM_PROMPT,
        temperature=0.5,
        max_tokens=800,
    )


SUGGESTED_STARTERS = [
    "Explain the difference between symmetric and asymmetric encryption.",
    "How does a phishing attack actually work?",
    "What is the difference between a firewall and antivirus?",
    "Why is multi-factor authentication important?",
    "What is SQL injection (defensively speaking)?",
    "How does HTTPS protect me?",
    "What makes a strong password?",
    "Explain zero-day vulnerabilities simply.",
]