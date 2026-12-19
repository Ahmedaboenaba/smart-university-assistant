from types import SimpleNamespace

import pytest

from src.token_tracker import TokenTracker


def set_prices(monkeypatch, input_price="2.0", output_price="8.0"):
    monkeypatch.setenv("INPUT_COST_PER_1M_TOKENS", input_price)
    monkeypatch.setenv("OUTPUT_COST_PER_1M_TOKENS", output_price)


def test_tracker_calculates_input_output_and_total_cost(monkeypatch):
    set_prices(monkeypatch)
    tracker = TokenTracker()
    response = SimpleNamespace(
        usage=SimpleNamespace(prompt_tokens=110, completion_tokens=40)
    )

    recorded = tracker.record_response(response)

    assert recorded["input_tokens"] == 110
    assert recorded["output_tokens"] == 40
    assert recorded["total_tokens"] == 150
    assert recorded["input_cost"] == 110 / 1_000_000 * 2
    assert recorded["output_cost"] == 40 / 1_000_000 * 8
    assert recorded["estimated_cost"] == 0.00054


def test_tracker_reads_alternative_token_usage_field_names(monkeypatch):
    set_prices(monkeypatch)
    tracker = TokenTracker()

    recorded = tracker.record_response(
        SimpleNamespace(usage={"input_tokens": 12, "output_tokens": 7})
    )

    assert recorded["total_tokens"] == 19


def test_missing_usage_does_not_invent_token_counts(monkeypatch):
    set_prices(monkeypatch)
    tracker = TokenTracker()

    assert tracker.record_response(SimpleNamespace(usage=None)) is None
    assert tracker.get_summary() == {
        "successful_responses": 1,
        "responses_with_usage": 0,
        "responses_without_usage": 1,
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
        "estimated_cost": None,
        "cost_estimate_is_partial": True,
        "pricing_message": None,
    }


def test_missing_price_configuration_preserves_usage_without_cost(monkeypatch):
    monkeypatch.delenv("INPUT_COST_PER_1M_TOKENS", raising=False)
    monkeypatch.delenv("OUTPUT_COST_PER_1M_TOKENS", raising=False)
    tracker = TokenTracker()

    tracker.record_response(
        SimpleNamespace(
            usage=SimpleNamespace(prompt_tokens=12, completion_tokens=4)
        )
    )

    summary = tracker.get_summary()
    assert summary["total_tokens"] == 16
    assert summary["estimated_cost"] is None
    assert "INPUT_COST_PER_1M_TOKENS" in summary["pricing_message"]
    assert "OUTPUT_COST_PER_1M_TOKENS" in summary["pricing_message"]


def test_multiple_responses_accumulate_tokens_and_cost(monkeypatch):
    set_prices(monkeypatch, input_price="1", output_price="3")
    tracker = TokenTracker()

    tracker.record_response(
        SimpleNamespace(
            usage=SimpleNamespace(prompt_tokens=100, completion_tokens=20)
        )
    )
    tracker.record_response(
        SimpleNamespace(
            usage=SimpleNamespace(prompt_tokens=50, completion_tokens=30)
        )
    )

    summary = tracker.get_summary()
    assert summary["successful_responses"] == 2
    assert summary["responses_with_usage"] == 2
    assert summary["input_tokens"] == 150
    assert summary["output_tokens"] == 50
    assert summary["total_tokens"] == 200
    assert summary["estimated_cost"] == pytest.approx(0.0003)
