"""URL checker tests — heuristics only (VirusTotal not hit)."""
from modules.url_checker import check_url

def test_valid_https_url_low_risk():
    r = check_url("https://www.google.com")
    assert r.heuristic_band == "Low"
    assert r.heuristic_score < 30


def test_http_flagged():
    r = check_url("http://example.com")
    assert any("HTTPS" in f for f in r.flags)


def test_suspicious_tld_high_risk():
    r = check_url("http://secure-paypal-login.tk/verify")
    assert r.heuristic_band in ("Medium", "High")
    assert any(".tk" in f for f in r.flags)


def test_ip_host_flagged():
    r = check_url("http://192.168.1.1/login")
    assert any("Raw IP" in f for f in r.flags)


def test_at_symbol_flagged():
    r = check_url("http://user@evil.example.com/")
    assert any("'@'" in f for f in r.flags)


def test_shortener_flagged():
    r = check_url("https://bit.ly/abc123")
    assert any("shortener" in f.lower() for f in r.flags)


def test_invalid_url_returns_flag():
    r = check_url("not-a-url")
    assert any("Invalid" in f for f in r.flags)


def test_virustotal_not_checked_without_key(monkeypatch):
    # Simulate no key
    import config
    monkeypatch.setattr(config, "VIRUSTOTAL_API_KEY", "")
    r = check_url("https://example.com")
    assert r.vt_checked is False
    assert "not configured" in r.vt_message.lower()


def test_punycode_flagged():
    r = check_url("http://xn--pypal-4ve.com/login")
    assert any("Punycode" in f for f in r.flags)