"""Configuration and demo-mode detection tests."""
import config


def test_llm_is_configured_returns_bool():
    assert isinstance(config.llm_is_configured(), bool)


def test_vt_is_configured_returns_bool():
    assert isinstance(config.vt_is_configured(), bool)


def test_active_provider_label_nonempty():
    label = config.active_provider_label()
    assert isinstance(label, str)
    assert len(label) > 0


def test_demo_mode_label_when_no_key(monkeypatch):
    monkeypatch.setattr(config, "GROQ_API_KEY", "")
    monkeypatch.setattr(config, "LLM_PROVIDER", "groq")
    assert config.llm_is_configured() is False
    assert "Demo" in config.active_provider_label()