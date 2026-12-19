from typing import Any

from src.config import (
    ConfigurationError,
    get_input_cost_per_1m_tokens,
    get_output_cost_per_1m_tokens,
)


class TokenTracker:
    """Track usage reported by successful API responses for one session."""

    def __init__(self) -> None:
        self.successful_responses = 0
        self.responses_with_usage = 0
        self.responses_without_usage = 0
        self.input_tokens = 0
        self.output_tokens = 0
        self._input_cost = 0.0
        self._output_cost = 0.0
        self._input_price: float | None = None
        self._output_price: float | None = None
        self.pricing_message: str | None = None
        self._load_prices()

    def _load_prices(self) -> None:
        errors = []
        try:
            self._input_price = get_input_cost_per_1m_tokens()
        except ConfigurationError as error:
            errors.append(str(error))
        try:
            self._output_price = get_output_cost_per_1m_tokens()
        except ConfigurationError as error:
            errors.append(str(error))

        if errors:
            self._input_price = None
            self._output_price = None
            self.pricing_message = " ".join(errors)

    @staticmethod
    def _get_usage_value(usage: Any, primary: str, alternative: str) -> Any:
        if isinstance(usage, dict):
            value = usage.get(primary)
            return value if value is not None else usage.get(alternative)
        value = getattr(usage, primary, None)
        return value if value is not None else getattr(usage, alternative, None)

    @staticmethod
    def _valid_token_count(value: Any) -> bool:
        return isinstance(value, int) and not isinstance(value, bool) and value >= 0

    def record_response(
        self, response: Any
    ) -> dict[str, int | float | None] | None:
        """Record actual response usage, leaving totals unchanged if unavailable."""
        self.successful_responses += 1
        usage = getattr(response, "usage", None)
        if usage is None:
            self.responses_without_usage += 1
            return None

        input_tokens = self._get_usage_value(
            usage, "prompt_tokens", "input_tokens"
        )
        output_tokens = self._get_usage_value(
            usage, "completion_tokens", "output_tokens"
        )
        if not self._valid_token_count(input_tokens) or not self._valid_token_count(
            output_tokens
        ):
            self.responses_without_usage += 1
            return None

        self.responses_with_usage += 1
        self.input_tokens += input_tokens
        self.output_tokens += output_tokens

        input_cost = None
        output_cost = None
        total_cost = None
        if self._input_price is not None and self._output_price is not None:
            input_cost = input_tokens / 1_000_000 * self._input_price
            output_cost = output_tokens / 1_000_000 * self._output_price
            total_cost = input_cost + output_cost
            self._input_cost += input_cost
            self._output_cost += output_cost

        return {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
            "input_cost": input_cost,
            "output_cost": output_cost,
            "estimated_cost": total_cost,
        }

    def get_summary(self) -> dict[str, int | float | bool | str | None]:
        """Return cumulative session usage and cost-estimate status."""
        estimated_cost = None
        if (
            self.responses_with_usage
            and self._input_price is not None
            and self._output_price is not None
        ):
            estimated_cost = self._input_cost + self._output_cost

        return {
            "successful_responses": self.successful_responses,
            "responses_with_usage": self.responses_with_usage,
            "responses_without_usage": self.responses_without_usage,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_tokens": self.input_tokens + self.output_tokens,
            "estimated_cost": estimated_cost,
            "cost_estimate_is_partial": self.responses_without_usage > 0,
            "pricing_message": self.pricing_message,
        }


SESSION_TOKEN_TRACKER = TokenTracker()


def get_session_token_tracker() -> TokenTracker:
    """Return the shared tracker for the current application process."""
    return SESSION_TOKEN_TRACKER