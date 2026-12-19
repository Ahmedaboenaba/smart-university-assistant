import json
import re
from pathlib import Path
from typing import Any

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    NotFoundError,
    OpenAI,
    OpenAIError,
    PermissionDeniedError,
    RateLimitError,
)

from src.config import (
    get_openai_api_key,
    get_openai_model,
    get_openai_reasoning_effort,
)
from src.document_loader import chunk_documents, load_documents
from src.retriever import build_tfidf_index, retrieve_relevant_chunks
from src.token_tracker import SESSION_TOKEN_TRACKER
from src.university_tools import (
    STUDENT_RESULT_TOOL_NAMES,
    UNIVERSITY_TOOL_SCHEMAS,
    execute_university_tool,
)

DEFAULT_DOCUMENT_DIRECTORY = (
    Path(__file__).resolve().parents[1] / "data" / "documents"
)
MAX_TOOL_ROUNDS = 3
_SAFE_ERROR_FIELD = re.compile(r"^[A-Za-z0-9_.\[\]-]{1,80}$")

SYSTEM_INSTRUCTIONS = """\
You are the Smart University Assistant. The supplied university documents and
student CSV are fictional demonstration data, not official university records
or policies.

For university policy questions, use only relevant excerpts explicitly
retrieved for the current question. Do not treat irrelevant excerpts as
evidence. Never invent regulations, exam dates, registration deadlines, or
grades. If the retrieved documents do not contain the requested policy
information, clearly say that the documents do not contain the answer. You may
give general explanations only when clearly distinguished from documented
university policy. Mention the source filename when referring to a policy.

For individual student results, use the provided local student tools. Never
guess or generate a student ID. Pass the exact student ID or full name supplied
by the user to the tool; it will look up the record in the fictional CSV.
Never calculate or infer a student's result yourself. Explain tool results
faithfully, and ask for the student ID if a name matches multiple records.
"""


class AssistantError(RuntimeError):
    """Raised when the model service fails or returns an unusable response."""


def send_messages(
    messages: list[dict[str, Any]],
    *,
    client: Any = None,
    model: str | None = None,
    tools: list[dict[str, Any]] | None = None,
) -> Any:
    """Send a Chat Completions request, hiding SDK error details from callers."""
    configured_model = model if model is not None else get_openai_model()
    if not configured_model.strip():
        raise ValueError("The OpenAI model name cannot be empty.")
    configured_client = client
    if configured_client is None:
        configured_client = OpenAI(api_key=get_openai_api_key())

    request: dict[str, Any] = {
        "model": configured_model,
        "messages": messages,
    }
    if tools is not None:
        request["tools"] = tools
        request["tool_choice"] = "auto"
    reasoning_effort = get_openai_reasoning_effort()
    if reasoning_effort is not None:
        request["reasoning_effort"] = reasoning_effort

    try:
        response = configured_client.chat.completions.create(**request)
    except AuthenticationError:
        raise AssistantError(
            "OpenAI rejected the API key. Replace it with a valid key and retry."
        ) from None
    except PermissionDeniedError:
        raise AssistantError(
            "OpenAI denied access. Check the key's project permissions and "
            "model access."
        ) from None
    except NotFoundError:
        raise AssistantError(
            "OpenAI could not find the requested model. Check OPENAI_MODEL "
            "and confirm the model is available to your account."
        ) from None
    except RateLimitError:
        raise AssistantError(
            "OpenAI reported a rate or quota limit. Check usage limits and "
            "billing before retrying."
        ) from None
    except APITimeoutError:
        raise AssistantError(
            "The OpenAI request timed out. Please try again."
        ) from None
    except APIConnectionError:
        raise AssistantError(
            "Could not connect to OpenAI. Check your network and try again."
        ) from None
    except APIStatusError as error:
        diagnostic = _safe_api_error_diagnostic(error)
        suffix = f" ({diagnostic})" if diagnostic else ""
        raise AssistantError(
            f"OpenAI returned an HTTP {error.status_code} error{suffix}."
        ) from None
    except OpenAIError:
        raise AssistantError(
            "The OpenAI request failed. Please check the service and try again."
        ) from None
    SESSION_TOKEN_TRACKER.record_response(response)
    return response


def _safe_api_error_diagnostic(error: APIStatusError) -> str:
    """Extract only safe structured identifiers, never the API error message."""
    body = error.body
    details = body.get("error") if isinstance(body, dict) else None
    if not isinstance(details, dict):
        return ""

    fields = []
    for name in ("code", "param"):
        value = details.get(name)
        if isinstance(value, str) and _SAFE_ERROR_FIELD.fullmatch(value):
            fields.append(f"{name}={value}")
    return ", ".join(fields)


class UniversityAssistant:
    """Answer questions with retrieved documents and local student tools."""

    def __init__(
        self,
        *,
        client: Any = None,
        model: str | None = None,
        document_directory: str | Path = DEFAULT_DOCUMENT_DIRECTORY,
        max_history_turns: int = 6,
        top_k: int = 3,
        min_relevance: float = 0.1,
    ) -> None:
        if (
            isinstance(max_history_turns, bool)
            or not isinstance(max_history_turns, int)
            or max_history_turns < 1
        ):
            raise ValueError("max_history_turns must be a positive integer.")

        self.client = client
        if self.client is None:
            self.client = OpenAI(api_key=get_openai_api_key())
        self.model = model if model is not None else get_openai_model()
        if not self.model.strip():
            raise ValueError("The OpenAI model name cannot be empty.")

        self.max_history_turns = max_history_turns
        self.top_k = top_k
        self.min_relevance = min_relevance
        documents = load_documents(document_directory)
        chunks = chunk_documents(documents)
        self.index = build_tfidf_index(chunks)
        self._history: list[dict[str, Any]] = []
        self._last_sources: list[str] = []
        self._last_student_sources: list[str] = []

    @property
    def history(self) -> list[dict[str, Any]]:
        """Return a copy of the bounded conversation history."""
        return [message.copy() for message in self._history]

    @property
    def last_sources(self) -> list[str]:
        """Return university document filenames used for the latest question."""
        return self._last_sources.copy()

    @property
    def last_student_sources(self) -> list[str]:
        """Return fictional student-data sources used for the latest question."""
        return self._last_student_sources.copy()

    def answer_question(self, question: str) -> str:
        """Retrieve context, handle local tool calls, and return a model answer."""
        if not isinstance(question, str) or not question.strip():
            raise ValueError("question must be a non-empty string.")

        retrieved_chunks = retrieve_relevant_chunks(
            question,
            self.index,
            top_k=self.top_k,
            min_relevance=self.min_relevance,
        )
        self._last_sources = list(
            dict.fromkeys(chunk["filename"] for chunk in retrieved_chunks)
        )
        self._last_student_sources = []
        current_user_message = {
            "role": "user",
            "content": self._build_question_context(question, retrieved_chunks),
        }
        messages = [
            {"role": "system", "content": SYSTEM_INSTRUCTIONS},
            *self._history,
            current_user_message,
        ]

        tool_rounds = 0
        while True:
            response = send_messages(
                messages,
                client=self.client,
                model=self.model,
                tools=UNIVERSITY_TOOL_SCHEMAS,
            )
            response_message = self._get_response_message(response)
            tool_calls = getattr(response_message, "tool_calls", None) or []
            content = getattr(response_message, "content", None)
            if not tool_calls:
                if not isinstance(content, str) or not content.strip():
                    raise AssistantError("The model returned an empty response.")
                self._remember(current_user_message, content)
                return content

            if tool_rounds >= MAX_TOOL_ROUNDS:
                raise AssistantError("The model exceeded the allowed tool-call limit.")
            messages.append(self._serialize_tool_call_message(content, tool_calls))
            for tool_call in tool_calls:
                tool_result = execute_university_tool(
                    tool_call.function.name,
                    tool_call.function.arguments,
                )
                if tool_call.function.name in STUDENT_RESULT_TOOL_NAMES:
                    self._last_sources = []
                    data_source = tool_result.get("data_source")
                    if isinstance(data_source, str):
                        self._last_student_sources = [data_source]
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": json.dumps(tool_result, ensure_ascii=False),
                    }
                )
            tool_rounds += 1

    @staticmethod
    def _get_response_message(response: Any) -> Any:
        try:
            return response.choices[0].message
        except (AttributeError, IndexError, TypeError):
            raise AssistantError(
                "The OpenAI service returned an invalid response."
            ) from None

    @staticmethod
    def _serialize_tool_call_message(
        content: str | None,
        tool_calls: list[Any],
    ) -> dict[str, Any]:
        return {
            "role": "assistant",
            "content": content,
            "tool_calls": [
                {
                    "id": tool_call.id,
                    "type": "function",
                    "function": {
                        "name": tool_call.function.name,
                        "arguments": tool_call.function.arguments,
                    },
                }
                for tool_call in tool_calls
            ],
        }

    @staticmethod
    def _build_question_context(
        question: str,
        retrieved_chunks: list[dict[str, Any]],
    ) -> str:
        if not retrieved_chunks:
            return (
                f"Student question: {question}\n\n"
                "No relevant university document excerpts were retrieved for "
                "this question. For university policy information, clearly "
                "state that the documents do not contain the answer."
            )

        excerpts = []
        for chunk in retrieved_chunks:
            source = chunk["filename"]
            chunk_id = chunk["chunk_id"]
            excerpts.append(
                f"[Source: {source}, chunk {chunk_id}]\n{chunk['text']}"
            )
        return (
            f"Student question: {question}\n\n"
            "Retrieved university document excerpts for this question:\n"
            + "\n\n".join(excerpts)
        )

    def _remember(
        self,
        user_message: dict[str, Any],
        assistant_content: str,
    ) -> None:
        self._history.extend(
            [
                user_message.copy(),
                {"role": "assistant", "content": assistant_content},
            ]
        )
        maximum_messages = self.max_history_turns * 2
        if len(self._history) > maximum_messages:
            self._history = self._history[-maximum_messages:]