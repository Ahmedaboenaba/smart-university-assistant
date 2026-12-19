import json
from types import SimpleNamespace

import httpx
import pytest
from openai import APIStatusError, AuthenticationError, OpenAIError

from src.assistant import (
    AssistantError,
    UniversityAssistant,
    send_messages,
)
from src.config import ConfigurationError
from src.token_tracker import TokenTracker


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
    monkeypatch.setenv("OPENAI_REASONING_EFFORT", "none")
    client, completions = make_client([make_response("Hello")])

    monkeypatch.setattr(
        "src.assistant.OpenAI",
        lambda api_key: client if api_key == "test-key-not-real" else None,
    )

    response = send_messages([{"role": "user", "content": "Hello"}])

    assert response.choices[0].message.content == "Hello"
    assert completions.calls[0]["model"] == "configured-model"
    assert completions.calls[0]["reasoning_effort"] == "none"


def test_send_messages_hides_openai_error_details():
    client, _ = make_client(error=OpenAIError("secret-api-key-detail"))

    with pytest.raises(AssistantError, match="OpenAI request failed") as error:
        send_messages(
            [{"role": "user", "content": "Hello"}],
            client=client,
            model="test-model",
        )

    assert "secret-api-key-detail" not in str(error.value)


def test_send_messages_reports_authentication_failure_without_details():
    request = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    response = httpx.Response(401, request=request)
    error = AuthenticationError(
        "private authentication response",
        response=response,
        body={"message": "private authentication response"},
    )
    client, _ = make_client(error=error)

    with pytest.raises(AssistantError, match="rejected the API key") as caught:
        send_messages([], client=client, model="test-model")

    assert "private authentication response" not in str(caught.value)


def test_http_error_includes_safe_code_and_parameter_only():
    request = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    response = httpx.Response(400, request=request)
    error = APIStatusError(
        "private error text",
        response=response,
        body={
            "error": {
                "code": "unsupported_value",
                "param": "reasoning_effort",
                "message": "private error text",
            }
        },
    )
    client, _ = make_client(error=error)

    with pytest.raises(AssistantError) as caught:
        send_messages([], client=client, model="test-model")

    assert "HTTP 400" in str(caught.value)
    assert "code=unsupported_value" in str(caught.value)
    assert "param=reasoning_effort" in str(caught.value)
    assert "private error text" not in str(caught.value)


def test_successful_api_responses_update_the_session_tracker(monkeypatch):
    monkeypatch.setenv("INPUT_COST_PER_1M_TOKENS", "2")
    monkeypatch.setenv("OUTPUT_COST_PER_1M_TOKENS", "4")
    tracker = TokenTracker()
    monkeypatch.setattr("src.assistant.SESSION_TOKEN_TRACKER", tracker)
    client, _ = make_client(
        [
            SimpleNamespace(
                usage=SimpleNamespace(prompt_tokens=15, completion_tokens=5)
            ),
            SimpleNamespace(
                usage=SimpleNamespace(prompt_tokens=25, completion_tokens=10)
            ),
        ]
    )

    send_messages([], client=client, model="test-model")
    send_messages([], client=client, model="test-model")

    summary = tracker.get_summary()
    assert summary["successful_responses"] == 2
    assert summary["input_tokens"] == 40
    assert summary["output_tokens"] == 15
    assert summary["total_tokens"] == 55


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
            arguments=json.dumps({"student_name": "Amira Haddad"}),
        ),
    )
    client, completions = make_client(
        [
            make_response(tool_calls=[tool_call]),
            make_response("The sample student average is 91.67 (grade A)."),
        ]
    )
    documents_directory = tmp_path / "documents"
    documents_directory.mkdir()
    (documents_directory / "university_grades.txt").write_text(
        "Course average marks are calculated from course assessments.",
        encoding="utf-8",
    )
    assistant = UniversityAssistant(
        client=client,
        model="test-model",
        document_directory=documents_directory,
    )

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
    assert result["student_id"] == "SAMPLE-1001"
    assert result["data_source"] == "Fictional student CSV data (students.csv)"
    system_prompt = " ".join(
        completions.calls[0]["messages"][0]["content"].split()
    )
    assert "Never guess or generate a student ID" in system_prompt
    assert assistant.last_sources == []
    assert assistant.last_student_sources == [
        "Fictional student CSV data (students.csv)"
    ]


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
