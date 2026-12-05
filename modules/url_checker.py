"""URL safety checker."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List
from urllib.parse import urlparse

import requests

import config

URL_RE = re.compile(r"^https?://[^\s<>()\"']+$", re.IGNORECASE)

SUSPICIOUS_TLDS = {
    ".tk", ".ml", ".ga", ".cf", ".gq", ".xyz", ".top", ".club",
    ".online", ".click", ".link", ".work", ".zip", ".mov", ".country",
}

SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd",
    "buff.ly", "cutt.ly", "shorte.st", "rb.gy",
}

BRANDS = [
    "paypal", "microsoft", "google", "apple", "amazon", "netflix",
    "facebook", "instagram", "whatsapp", "bank", "hdfc", "icici", "sbi",
]


@dataclass
class URLReport:
    url: str
    heuristic_score: int
    heuristic_band: str
    flags: List[str] = field(default_factory=list)
    vt_checked: bool = False
    vt_malicious: int = 0
    vt_suspicious: int = 0
    vt_harmless: int = 0
    vt_undetected: int = 0
    vt_message: str = ""


def _heuristic(url: str) -> tuple[int, str, List[str]]:
    flags: List[str] = []
    score = 0

    parsed = urlparse(url)
    host = parsed.hostname or ""
    host_lower = host.lower()

    if not parsed.scheme in ("http", "https"):
        flags.append("Uses a non-web scheme")
        score += 20
    if parsed.scheme == "http":
        flags.append("No HTTPS — traffic is unencrypted")
        score += 10

    if re.match(r"^\d+\.\d+\.\d+\.\d+$", host_lower):
        flags.append("Raw IP address used as host")
        score += 25

    if host_lower.startswith("xn--") or ".xn--" in host_lower:
        flags.append("Punycode-encoded host (possible homograph attack)")
        score += 25

    for tld in SUSPICIOUS_TLDS:
        if host_lower.endswith(tld):
            flags.append(f"Suspicious TLD: {tld}")
            score += 15
            break

    if host_lower in SHORTENERS:
        flags.append("URL shortener — real destination hidden")
        score += 15

    for brand in BRANDS:
        if brand in host_lower and not host_lower.endswith(f"{brand}.com"):
            flags.append(f"Brand '{brand}' appears in a non-official domain")
            score += 20
            break

    if "@" in parsed.netloc:
        flags.append("'@' in host (classic credential-hiding trick)")
        score += 20

    if len(url) > 90:
        flags.append(f"Unusually long URL ({len(url)} chars)")
        score += 10

    if host_lower.count("-") > 3:
        flags.append("Many hyphens in hostname")
        score += 10

    if parsed.port and parsed.port not in (80, 443):
        flags.append(f"Non-standard port: {parsed.port}")
        score += 10

    score = min(score, 100)
    band = "High" if score >= 60 else "Medium" if score >= 30 else "Low"
    return score, band, flags


def _virustotal_lookup(url: str) -> dict:
    if not config.vt_is_configured():
        return {"checked": False, "message": "VirusTotal key not configured."}

    headers = {"x-apikey": config.VIRUSTOTAL_API_KEY}
    try:
        submit = requests.post(
            "https://www.virustotal.com/api/v3/urls",
            headers=headers,
            data={"url": url},
            timeout=15,
        )
        submit.raise_for_status()
        analysis_id = submit.json()["data"]["id"]

        report = requests.get(
            f"https://www.virustotal.com/api/v3/analyses/{analysis_id}",
            headers=headers,
            timeout=15,
        )
        report.raise_for_status()
        stats = report.json()["data"]["attributes"].get("stats", {})
        return {
            "checked": True,
            "malicious": stats.get("malicious", 0),
            "suspicious": stats.get("suspicious", 0),
            "harmless": stats.get("harmless", 0),
            "undetected": stats.get("undetected", 0),
            "message": "VirusTotal report retrieved.",
        }
    except requests.RequestException as exc:
        return {
            "checked": False,
            "message": f"VirusTotal request failed: {exc}",
        }
    except (KeyError, ValueError) as exc:
        return {
            "checked": False,
            "message": f"Unexpected VirusTotal response: {exc}",
        }


def check_url(url: str) -> URLReport:
    url = url.strip()

    if not URL_RE.match(url):
        return URLReport(
            url=url,
            heuristic_score=0,
            heuristic_band="Low",
            flags=["Invalid URL — must start with http:// or https://"],
        )

    score, band, flags = _heuristic(url)
    vt = _virustotal_lookup(url)

    return URLReport(
        url=url,
        heuristic_score=score,
        heuristic_band=band,
        flags=flags,
        vt_checked=vt.get("checked", False),
        vt_malicious=vt.get("malicious", 0),
        vt_suspicious=vt.get("suspicious", 0),
        vt_harmless=vt.get("harmless", 0),
        vt_undetected=vt.get("undetected", 0),
        vt_message=vt.get("message", ""),
    )


if __name__ == "__main__":
    for u in [
        "https://www.google.com",
        "http://secure-paypal-login.tk/verify?id=123",
        "http://192.168.1.1/login",
        "https://bit.ly/abc123",
        "not-a-url",
    ]:
        r = check_url(u)
        print(f"{u:55} → {r.heuristic_band} ({r.heuristic_score})")
        for f in r.flags:
            print("   •", f)