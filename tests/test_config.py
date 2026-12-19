import pytest

from src.config import (
    ConfigurationError,
    get_input_cost_per_1m_tokens,
    get_openai_api_key,
    get_openai_model,
    get_openai_reasoning_effort,
    get_output_cost_per_1m_tokens,
)


def test_get_openai_api_key_requires_configuration(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    with pytest.raises(ConfigurationError, match="OPENAI_API_KEY"):
        get_openai_api_key()


def test_configuration_values_are_read_from_environment(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sample-key")
    monkeypatch.setenv("OPENAI_MODEL", "sample-model")
    monkeypatch.setenv("INPUT_COST_PER_1M_TOKENS", "2.5")
    monkeypatch.setenv("OUTPUT_COST_PER_1M_TOKENS", "10")

    assert get_openai_api_key() == "sample-key"
    assert get_openai_model() == "sample-model"
    assert get_input_cost_per_1m_tokens() == 2.5
    assert get_output_cost_per_1m_tokens() == 10.0


def test_reasoning_effort_is_optional(monkeypatch):
    monkeypatch.delenv("OPENAI_REASONING_EFFORT", raising=False)
    assert get_openai_reasoning_effort() is None

    monkeypatch.setenv("OPENAI_REASONING_EFFORT", "none")
    assert get_openai_reasoning_effort() == "none"


@pytest.mark.parametrize("value", ["not-a-number", "-1", "inf"])
def test_token_prices_reject_invalid_values(monkeypatch, value):
    monkeypatch.setenv("INPUT_COST_PER_1M_TOKENS", value)

    with pytest.raises(ConfigurationError, match="non-negative number"):
        get_input_cost_per_1m_tokens()
