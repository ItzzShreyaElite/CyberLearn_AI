"""Password strength analyzer — 100% local, zero transmission.

The password string is never logged, stored, or sent anywhere.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import List

# ── Common passwords (short educational sample) ─────────────
COMMON_PASSWORDS = {
    "password", "123456", "12345678", "qwerty", "abc123", "letmein",
    "monkey", "dragon", "111111", "iloveyou", "admin", "welcome",
    "login", "passw0rd", "password1", "qwerty123", "1q2w3e4r",
    "sunshine", "princess", "football", "charlie", "aa123456",
}

KEYBOARD_PATTERNS = [
    "qwerty", "asdf", "zxcv", "qwertyuiop", "asdfgh", "1234",
    "abcd", "0987", "poiu", "lkjh",
]


@dataclass
class PasswordReport:
    score: int                       # 0–100
    label: str                       # Very Weak → Very Strong
    length: int
    entropy_bits: float
    has_lower: bool
    has_upper: bool
    has_digit: bool
    has_symbol: bool
    is_common: bool
    has_keyboard_pattern: bool
    has_repeats: bool
    warnings: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)


def _estimate_entropy(password: str) -> float:
    """Approximate Shannon-style pool entropy in bits."""
    pool = 0
    if re.search(r"[a-z]", password):
        pool += 26
    if re.search(r"[A-Z]", password):
        pool += 26
    if re.search(r"\d", password):
        pool += 10
    if re.search(r"[^a-zA-Z0-9]", password):
        pool += 32
    if pool == 0 or not password:
        return 0.0
    return round(len(password) * math.log2(pool), 2)


def _has_repeats(password: str) -> bool:
    """Detect 3+ identical characters in a row or a repeated substring."""
    if re.search(r"(.)\1{2,}", password):
        return True
    for size in (2, 3):
        for i in range(len(password) - size * 2 + 1):
            if password[i : i + size] == password[i + size : i + size * 2]:
                return True
    return False


def analyze_password(password: str) -> PasswordReport:
    """Return a full educational password report."""
    length = len(password)
    has_lower = bool(re.search(r"[a-z]", password))
    has_upper = bool(re.search(r"[A-Z]", password))
    has_digit = bool(re.search(r"\d", password))
    has_symbol = bool(re.search(r"[^a-zA-Z0-9]", password))

    lower_pw = password.lower()
    is_common = lower_pw in COMMON_PASSWORDS
    has_keyboard_pattern = any(pat in lower_pw for pat in KEYBOARD_PATTERNS)
    has_repeats = _has_repeats(password)
    entropy = _estimate_entropy(password)

    # ── Scoring ─────────────────────────────────────────────
    score = 0
    score += min(length * 4, 40)                  # length: max 40
    score += 10 if has_lower else 0
    score += 10 if has_upper else 0
    score += 10 if has_digit else 0
    score += 15 if has_symbol else 0
    score += int(min(entropy / 5, 15))            # entropy bonus: max 15

    # ── Penalties ───────────────────────────────────────────
    if is_common:
        score = max(score - 50, 5)
    if has_keyboard_pattern:
        score -= 20
    if has_repeats:
        score -= 10
    if length < 8:
        score -= 20
    score = max(0, min(score, 100))

    # ── Label ───────────────────────────────────────────────
    if score < 25:
        label = "Very Weak"
    elif score < 50:
        label = "Weak"
    elif score < 70:
        label = "Fair"
    elif score < 85:
        label = "Strong"
    else:
        label = "Very Strong"

    # ── Educational feedback ────────────────────────────────
    warnings: List[str] = []
    suggestions: List[str] = []

    if length < 8:
        warnings.append("Shorter than 8 characters — brute-forceable in minutes.")
    if is_common:
        warnings.append("Found in common-password lists — compromised instantly.")
    if has_keyboard_pattern:
        warnings.append("Contains a keyboard sequence (qwerty, asdf, 1234…).")
    if has_repeats:
        warnings.append("Contains repeated characters or substrings.")
    if not has_upper:
        suggestions.append("Add uppercase letters (A–Z).")
    if not has_lower:
        suggestions.append("Add lowercase letters (a–z).")
    if not has_digit:
        suggestions.append("Add at least one digit (0–9).")
    if not has_symbol:
        suggestions.append("Add a symbol (!@#$%^&*).")
    if length < 12:
        suggestions.append("Aim for 12+ characters, or use a 4-word passphrase.")
    if not warnings and not suggestions:
        suggestions.append("Excellent. Store it in a password manager and enable MFA.")

    return PasswordReport(
        score=score,
        label=label,
        length=length,
        entropy_bits=entropy,
        has_lower=has_lower,
        has_upper=has_upper,
        has_digit=has_digit,
        has_symbol=has_symbol,
        is_common=is_common,
        has_keyboard_pattern=has_keyboard_pattern,
        has_repeats=has_repeats,
        warnings=warnings,
        suggestions=suggestions,
    )


def score_color(score: int) -> str:
    """Return a hex color for the score gauge."""
    if score < 25:
        return "#ef4444"      # red
    if score < 50:
        return "#f97316"      # orange
    if score < 70:
        return "#eab308"      # yellow
    if score < 85:
        return "#22c55e"      # green
    return "#06b6d4"          # cyan


# ── Standalone test ────────────────────────────────────────
if __name__ == "__main__":
    samples = ["password", "P@ssw0rd123", "Tr0ub4dor&3!", "qwerty123",
               "aaaaaaaa", "correct-horse-battery-staple", "X9#mL2$vQ!pZ7"]
    for s in samples:
        r = analyze_password(s)
        print(f"{s!r:35} → {r.score:3d}  {r.label}")