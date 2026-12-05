"""Phishing awareness analyzer.

Combines regex heuristics with optional LLM explanation.
Always returns a risk band of Low / Medium / High.
Never asserts a message is safe.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List

from services import llm_service

# ── Indicator catalog ──────────────────────────────────────
URGENCY_PATTERNS = [
    r"\burgent(ly)?\b", r"\bimmediat(e|ely)\b", r"\bwithin \d+ (hours?|minutes?)\b",
    r"\bact now\b", r"\blast chance\b", r"\bfinal warning\b",
    r"\bexpires? (today|tonight|in \d+)\b", r"\b24 hours?\b",
    r"\bsuspend(ed)?\b", r"\bterminat(e|ed)\b", r"\bdeactivat(e|ed)\b",
]

CREDENTIAL_PATTERNS = [
    r"\bpassword\b", r"\bOTP\b", r"\bone[- ]time (code|password)\b",
    r"\bPIN\b", r"\bCVV\b", r"\bcard number\b", r"\bSSN\b",
    r"\bverify (your )?(account|identity|login)\b",
    r"\bconfirm (your )?(details|information|identity)\b",
    r"\bre-?enter (your )?(password|credentials)\b",
    r"\bclick (here|below|this link) to (log ?in|verify|confirm)\b",
]

MONEY_PATTERNS = [
    r"\$\s?\d+", r"\bprize\b", r"\bwinner\b", r"\bcongratulations\b",
    r"\bclaim (your|now)\b", r"\brefund\b", r"\bwire transfer\b",
    r"\bgift card\b", r"\bcrypto\b", r"\bbitcoin\b",
]

THREAT_PATTERNS = [
    r"\byou (have|will) (been )?(locked|suspended|banned|charged)\b",
    r"\baccount (has been|will be) (closed|deleted|locked)\b",
    r"\blegal action\b", r"\bfine\b", r"\bpenalt(y|ies)\b",
]

GREETING_PATTERNS = [
    r"^dear (customer|user|sir/madam|valued (customer|member))\b",
    r"^hello (dear|sir|madam)\b",
]

SUSPICIOUS_TLD = (
    r"\.(tk|ml|ga|cf|gq|xyz|top|club|online|click|link|work|zip|mov)$"
)
URL_RE = re.compile(
    r"https?://[^\s<>()\"']+", re.IGNORECASE
)


@dataclass
class PhishingReport:
    risk: str                            # "Low" | "Medium" | "High"
    risk_score: int                      # 0–100
    indicators: List[str] = field(default_factory=list)
    urls_found: List[str] = field(default_factory=list)
    heuristic_summary: str = ""
    ai_explanation: str = ""


def _scan(text: str, patterns: List[str], label: str) -> List[str]:
    hits = []
    for p in patterns:
        if re.search(p, text, re.IGNORECASE):
            hits.append(label)
            break
    return hits


def _extract_urls(text: str) -> List[str]:
    return URL_RE.findall(text)


def _url_flags(url: str) -> List[str]:
    flags = []
    if re.search(SUSPICIOUS_TLD, url, re.IGNORECASE):
        flags.append(f"Suspicious TLD in URL: {url}")
    if re.search(r"https?://\d+\.\d+\.\d+\.\d+", url):
        flags.append(f"Raw IP address used as host: {url}")
    if "@" in url.split("//", 1)[-1]:
        flags.append(f"'@' trick in URL (hides real host): {url}")
    if re.search(r"(paypal|microsoft|google|apple|amazon|bank)[-.]", url, re.IGNORECASE):
        flags.append(f"Brand name embedded in lookalike domain: {url}")
    if len(url) > 90:
        flags.append(f"Unusually long URL ({len(url)} chars)")
    if url.count("-") > 4:
        flags.append("Many hyphens in URL (common in phishing domains)")
    return flags


def analyze_message(text: str, use_ai: bool = True) -> PhishingReport:
    if not text or not text.strip():
        return PhishingReport(
            risk="Low", risk_score=0,
            heuristic_summary="No content provided.",
            indicators=["Empty input"],
        )

    text = text.strip()
    indicators: List[str] = []

    if any(re.search(p, text, re.IGNORECASE) for p in URGENCY_PATTERNS):
        indicators.append("Urgency / pressure language")
    if any(re.search(p, text, re.IGNORECASE) for p in CREDENTIAL_PATTERNS):
        indicators.append("Requests credentials or sensitive data")
    if any(re.search(p, text, re.IGNORECASE) for p in MONEY_PATTERNS):
        indicators.append("Financial bait / prize claim")
    if any(re.search(p, text, re.IGNORECASE) for p in THREAT_PATTERNS):
        indicators.append("Threat or account-suspension scare")
    if any(re.search(p, text, re.IGNORECASE) for p in GREETING_PATTERNS):
        indicators.append("Generic greeting (no personal name)")

    urls = _extract_urls(text)
    for u in urls:
        indicators.extend(_url_flags(u))

    if text.count("!") >= 3:
        indicators.append("Excessive exclamation marks")

    # ── Scoring ─────────────────────────────────────────────
    risk_score = min(len(indicators) * 18, 100)

    if risk_score >= 60:
        risk = "High"
    elif risk_score >= 30:
        risk = "Medium"
    else:
        risk = "Low"

    heuristic_summary = (
        f"{len(indicators)} warning indicator(s) detected. "
        f"Heuristic risk score: {risk_score}/100. "
        "This is an automated heuristic assessment, not a guarantee of safety."
    )

    ai_explanation = ""
    if use_ai and indicators:
        prompt = (
            "Analyse this message as a cybersecurity awareness educator. "
            "Explain in simple English why the following indicators matter, "
            "and give the reader 2–3 concrete safety steps. "
            "Do NOT claim the message is safe.\n\n"
            f"MESSAGE:\n{text[:1500]}\n\n"
            f"DETECTED INDICATORS:\n- " + "\n- ".join(indicators)
        )
        ai_explanation = llm_service.generate(
            prompt,
            system="You are a cautious, educational phishing awareness trainer.",
            max_tokens=500,
        )

    return PhishingReport(
        risk=risk,
        risk_score=risk_score,
        indicators=list(dict.fromkeys(indicators)),   # dedupe, preserve order
        urls_found=urls,
        heuristic_summary=heuristic_summary,
        ai_explanation=ai_explanation,
    )


if __name__ == "__main__":
    sample = (
        "Dear Customer, URGENT! Your account will be suspended in 24 hours. "
        "Verify your identity now: http://secure-paypal-login.tk/verify "
        "Enter your password and OTP to confirm. Failure to comply results in "
        "legal action!!!"
    )
    r = analyze_message(sample, use_ai=False)
    print("RISK:", r.risk, r.risk_score)
    for i in r.indicators:
        print(" •", i)