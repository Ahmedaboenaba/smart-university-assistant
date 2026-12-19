import json
from types import SimpleNamespace

import pytest
from openai import OpenAIError

from src.assistant import (
    AssistantError,
    UniversityAssistant,
    send_messages,
)
from src.config import ConfigurationError


def make_response(content=None, tool_calls=None):
    message = SimpleNamespace(content=content, tool_calls=tool_calls or [])
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


class MockCompletions:
    def __init__(self, responses=None, error=None):
        self.responses = list(responses or [])
        self.error = error
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        return self.responses.pop(0)


def make_client(responses=None, error=None):
    completions = MockCompletions(responses=responses, error=error)
    client = SimpleNamespace(
        chat=SimpleNamespace(completions=completions)
    )
    return client, completions


def make_assistant(tmp_path, client, **kwargs):
    documents_directory = tmp_path / "documents"
    documents_directory.mkdir()
    return UniversityAssistant(
        client=client,
        model="test-model",
        document_directory=documents_directory,
        **kwargs,
    )


def test_send_messages_requires_api_configuration(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_MODEL", "test-model")

    with pytest.raises(ConfigurationError, match="OPENAI_API_KEY"):
        send_messages([], model="test-model")


def test_send_messages_uses_configured_model_and_mock_client(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-not-real")
    monkeypatch.setenv("OPENAI_MODEL", "configured-model")
    client, completions = make_client([make_response("Hello")])

    monkeypatch.setattr(
        "src.assistant.OpenAI",
        lambda api_key: client if api_key == "test-key-not-real" else None,
    )

    response = send_messages([{"role": "user", "content": "Hello"}])

    assert response.choices[0].message.content == "Hello"
    assert completions.calls[0]["model"] == "configured-model"


def test_send_messages_hides_openai_error_details():
    client, _ = make_client(error=OpenAIError("secret-api-key-detail"))

    with pytest.raises(AssistantError, match="OpenAI request failed") as error:
        send_messages(
            [{"role": "user", "content": "Hello"}],
            client=client,
            model="test-model",
        )

    assert "secret-api-key-detail" not in str(error.value)


def test_answer_question_includes_retrieved_context_and_source(tmp_path):
    documents_directory = tmp_path / "documents"
    documents_directory.mkdir()
    (documents_directory / "credit_guide.txt").write_text(
        "Courses have credit hours representing expected academic workload.",
        encoding="utf-8",
    )
    client, completions = make_client([make_response("Credit hours reflect workload.")])
    assistant = UniversityAssistant(
        client=client,
        model="test-model",
        document_directory=documents_directory,
    )

    answer = assistant.answer_question("What do course credit hours represent?")

    assert answer == "Credit hours reflect workload."
    messages = completions.calls[0]["messages"]
    assert messages[0]["role"] == "system"
    assert "never invent regulations" in messages[0]["content"].lower()
    assert "credit_guide.txt" in messages[-1]["content"]
    assert "expected academic workload" in messages[-1]["content"]


def test_answer_question_signals_missing_university_information(tmp_path):
    client, completions = make_client(
        [make_response("The documents do not contain that information.")]
    )
    assistant = make_assistant(tmp_path, client)

    answer = assistant.answer_question("What is the campus cafeteria menu?")

    assert "documents do not contain" in answer.lower()
    messages = completions.calls[0]["messages"]
    assert "No relevant university document excerpts" in messages[-1]["content"]
    assert "documents do not contain the answer" in messages[0]["content"]


def test_tool_result_is_returned_to_model_for_natural_language_answer(tmp_path):
    tool_call = SimpleNamespace(
        id="call-average",
        function=SimpleNamespace(
            name="calculate_student_average_tool",
            arguments=json.dumps({"student_id": "SAMPLE-1001"}),
        ),
    )
    client, completions = make_client(
        [
            make_response(tool_calls=[tool_call]),
            make_response("The sample student average is 91.67 (grade A)."),
        ]
    )
    assistant = make_assistant(tmp_path, client)

    answer = assistant.answer_question(
        "What is the average and grade for student SAMPLE-1001?"
    )

    assert answer == "The sample student average is 91.67 (grade A)."
    assert completions.calls[0]["tool_choice"] == "auto"
    assert len(completions.calls[0]["tools"]) == 2
    tool_messages = [
        message
        for message in completions.calls[1]["messages"]
        if message["role"] == "tool"
    ]
    assert len(tool_messages) == 1
    result = json.loads(tool_messages[0]["content"])
    assert result["average"] == pytest.approx((92 + 88 + 95) / 3)
    assert result["grade"] == "A"
    assert result["data_source"] == "fictional sample student CSV"


def test_assistant_explains_unknown_student_tool_result(tmp_path):
    tool_call = SimpleNamespace(
        id="call-unknown",
        function=SimpleNamespace(
            name="calculate_student_average_tool",
            arguments=json.dumps({"student_id": "SAMPLE-UNKNOWN"}),
        ),
    )
    client, completions = make_client(
        [
            make_response(tool_calls=[tool_call]),
            make_response("I could not find that student in the sample records."),
        ]
    )
    assistant = make_assistant(tmp_path, client)

    answer = assistant.answer_question("Find student SAMPLE-UNKNOWN.")

    assert "could not find" in answer.lower()
    tool_result = json.loads(completions.calls[1]["messages"][-1]["content"])
    assert "No student found" in tool_result["error"]


def test_conversation_history_is_bounded_and_system_prompt_is_preserved(tmp_path):
    client, completions = make_client(
        [
            make_response("First answer."),
            make_response("Second answer."),
            make_response("Third answer."),
        ]
    )
    assistant = make_assistant(tmp_path, client, max_history_turns=1)

    assistant.answer_question("First question")
    assistant.answer_question("Second question")
    assistant.answer_question("Third question")

    assert len(assistant.history) == 2
    third_request = completions.calls[2]["messages"]
    assert third_request[0]["role"] == "system"
    assert third_request[1]["content"].startswith("Student question: Second question")
