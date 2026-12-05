"""Phishing analyzer tests — heuristics only (no LLM)."""
from modules.phishing_analyzer import analyze_message


def test_obvious_phishing_is_high_risk():
    msg = (
        "Dear Customer, URGENT! Your account will be suspended in 24 hours. "
        "Verify your identity now: http://secure-paypal-login.tk/verify "
        "Enter your password and OTP to confirm. Failure to comply results "
        "in legal action!!!"
    )
    r = analyze_message(msg, use_ai=False)
    assert r.risk == "High"
    assert r.risk_score >= 60
    assert any("urgency" in i.lower() for i in r.indicators)
    assert any("credential" in i.lower() for i in r.indicators)
    assert any("threat" in i.lower() for i in r.indicators)


def test_neutral_message_is_low_risk():
    msg = "Hi team, the meeting tomorrow is at 10am in room 4B. Thanks."
    r = analyze_message(msg, use_ai=False)
    assert r.risk == "Low"
    assert r.risk_score < 30


def test_empty_message_handled():
    r = analyze_message("", use_ai=False)
    assert r.risk == "Low"
    assert "Empty input" in r.indicators


def test_url_extraction():
    msg = "Click here: https://evil.example.com/login and https://a.tk/x"
    r = analyze_message(msg, use_ai=False)
    assert len(r.urls_found) == 2
    assert any("evil.example.com" in u for u in r.urls_found)


def test_suspicious_tld_flagged():
    msg = "Verify at http://bank-verify.tk/now"
    r = analyze_message(msg, use_ai=False)
    assert any(".tk" in i for i in r.indicators)


def test_ip_url_flagged():
    msg = "Login at http://192.168.1.5/admin"
    r = analyze_message(msg, use_ai=False)
    assert any("Raw IP" in i for i in r.indicators)


def test_brand_lookalike_flagged():
    msg = "Confirm at http://paypal-secure.xyz/login"
    r = analyze_message(msg, use_ai=False)
    assert any("Brand" in i or "lookalike" in i.lower() for i in r.indicators)


def test_risk_bands_ordered():
    low = analyze_message("Meeting at 3pm.", use_ai=False)
    high = analyze_message(
        "URGENT! Verify your password and OTP immediately or legal action!!!",
        use_ai=False,
    )
    assert low.risk_score < high.risk_score