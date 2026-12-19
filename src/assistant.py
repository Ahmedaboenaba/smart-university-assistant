import json
from pathlib import Path
from typing import Any

from openai import OpenAI, OpenAIError

from src.config import get_openai_api_key, get_openai_model
from src.document_loader import chunk_documents, load_documents
from src.retriever import build_tfidf_index, retrieve_relevant_chunks
from src.university_tools import (
    UNIVERSITY_TOOL_SCHEMAS,
    execute_university_tool,
)

DEFAULT_DOCUMENT_DIRECTORY = (
    Path(__file__).resolve().parents[1] / "data" / "documents"
)
MAX_TOOL_ROUNDS = 3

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
invent student records or calculate or infer a student's result yourself.
Explain tool results faithfully, and clearly report when a tool cannot find a
student record.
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

    try:
        return configured_client.chat.completions.create(**request)
    except OpenAIError:
        raise AssistantError(
            "The OpenAI request failed. Please check the service and try again."
        ) from None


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

    @property
    def history(self) -> list[dict[str, Any]]:
        """Return a copy of the bounded conversation history."""
        return [message.copy() for message in self._history]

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