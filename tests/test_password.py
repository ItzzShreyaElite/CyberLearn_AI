"""Password analyzer tests — pure logic, no network."""
from modules.password_analyzer import (
    analyze_password,
    score_color,
    COMMON_PASSWORDS,
)


def test_common_password_is_very_weak():
    r = analyze_password("password")
    assert r.is_common is True
    assert r.score < 25
    assert r.label == "Very Weak"
    assert any("common" in w.lower() for w in r.warnings)


def test_strong_password_scores_high():
    r = analyze_password("X9#mL2$vQ!pZ7rT4w")
    assert r.score >= 70
    assert r.label in ("Strong", "Very Strong")
    assert r.has_lower and r.has_upper and r.has_digit and r.has_symbol


def test_short_password_flagged():
    r = analyze_password("Ab1!")
    assert r.length == 4
    assert r.score < 50
    assert any("8 characters" in w for w in r.warnings)

def test_keyboard_pattern_detected():
    r = analyze_password("qwertyABCD1234!")
    assert r.has_keyboard_pattern is True
    # The score won't be terrible because of length/symbols, 
    # but it should not be a perfect 100, and a warning must be present.
    assert r.score < 100
    assert any("keyboard sequence" in w.lower() for w in r.warnings)


def test_repeated_chars_detected():
    r = analyze_password("aaaaBBBB1111!!!!")
    assert r.has_repeats is True


def test_entropy_increases_with_length():
    short = analyze_password("abc123")
    long = analyze_password("abc123abc123abc123abc123")
    assert long.entropy_bits > short.entropy_bits


def test_score_color_mapping():
    assert score_color(10) == "#ef4444"     # red
    assert score_color(40) == "#f97316"     # orange
    assert score_color(60) == "#eab308"     # yellow
    assert score_color(80) == "#22c55e"     # green
    assert score_color(95) == "#06b6d4"     # cyan


def test_empty_password():
    r = analyze_password("")
    assert r.length == 0
    assert r.score < 25


def test_common_password_list_has_expected_entries():
    assert "password" in COMMON_PASSWORDS
    assert "123456" in COMMON_PASSWORDS