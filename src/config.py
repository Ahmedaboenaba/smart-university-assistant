import math
import os

from dotenv import load_dotenv

load_dotenv()


class ConfigurationError(ValueError):
    """Raised when required application configuration is missing or invalid."""


def _get_required_value(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise ConfigurationError(
            f"Missing required configuration: {name}. "
            "Set it in your .env file or environment."
        )
    return value


def get_openai_api_key() -> str:
    """Return the API key when an AI feature requests it."""
    return _get_required_value("OPENAI_API_KEY")


def get_openai_model() -> str:
    """Return the configured OpenAI model name."""
    return _get_required_value("OPENAI_MODEL")


def get_openai_reasoning_effort() -> str | None:
    """Return an optional reasoning effort setting for compatible models."""
    value = os.getenv("OPENAI_REASONING_EFFORT", "").strip()
    return value or None


def _get_token_price(name: str) -> float:
    value = _get_required_value(name)
    try:
        price = float(value)
    except ValueError:
        raise ConfigurationError(
            f"{name} must be a non-negative number."
        ) from None

    if not math.isfinite(price) or price < 0:
        raise ConfigurationError(f"{name} must be a non-negative number.")
    return price


def get_input_cost_per_1m_tokens() -> float:
    """Return the configured input-token price per one million tokens."""
    return _get_token_price("INPUT_COST_PER_1M_TOKENS")


def get_output_cost_per_1m_tokens() -> float:
    """Return the configured output-token price per one million tokens."""
    return _get_token_price("OUTPUT_COST_PER_1M_TOKENS")
