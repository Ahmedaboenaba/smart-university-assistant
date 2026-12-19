# Project Documentation

## Project idea

Smart University Assistant is a small educational Python application. It
combines a command-line menu, local sample data, document retrieval, and an
optional OpenAI model. Its policies and student records are fictional
demonstrations.

## Problem being solved

Students may need to find answers in several university documents and
understand their marks. This project demonstrates how software can retrieve
text from supplied guides and calculate marks deterministically from a CSV,
while asking a language model to explain rather than invent policy or compute
student results.

## System architecture

```text
main.py
  ├── student_analyzer.py ── data/students.csv
  ├── university_tools.py ── student_analyzer.py
  ├── assistant.py
  │     ├── document_loader.py ── data/documents/*.txt
  │     ├── retriever.py
  │     ├── university_tools.py
  │     └── OpenAI Chat Completions API
  └── token_tracker.py
```

The CLI calls local modules directly for analysis and invokes
`UniversityAssistant` for AI questions. The assistant builds a document index
at startup, retrieves excerpts per question, and passes registered local
function tools to the model. The assistant executes any returned tool call
using an allowlist and returns the result to the model for a user-facing
explanation.

## Modules and how they interact

- `main.py` displays the six menu choices, validates input, and prints results.
- `src/config.py` loads `.env` values and provides accessors for the API key,
  model, optional reasoning effort, and token prices.
- `src/document_loader.py` loads UTF-8 `.txt` guides and splits them into
  chunks while retaining filenames.
- `src/retriever.py` builds the TF-IDF index and ranks document chunks for a
  question.
- `src/student_analyzer.py` validates the student CSV, calculates arithmetic
  averages, assigns documented grades, and computes class statistics.
- `src/university_tools.py` exposes student average and pass-status functions
  as model-callable tools. It resolves exact IDs or full names locally and
  reuses the analyzer's calculations.
- `src/assistant.py` creates Chat Completions requests, includes RAG context,
  executes only registered tools, bounds conversation history, and keeps
  document sources distinct from CSV sources.
- `src/token_tracker.py` collects reported usage from successful model
  responses and estimates cumulative session cost from configured prices.
- `tests/` contains pytest coverage for the independent modules and their
  interactions. External API requests are mocked.

## Technologies used

The application targets Python 3.11 or newer. It uses the official OpenAI
Python SDK for Chat Completions, python-dotenv for local configuration,
scikit-learn for TF-IDF and cosine similarity, and pytest for testing. No
database, web framework, vector database, or additional AI framework is used.

## Role of Generative AI

The model interprets a question and produces a natural-language answer. It
receives relevant retrieved text for university questions and may choose
registered Python tools for student results. The model is not the source of
student marks or the calculator: the local functions read and validate the
fictional CSV and calculate the result. System instructions tell the model to
avoid unsupported policies, grades, dates, and student records.

## How RAG works here

1. The loader reads every `.txt` file in `data/documents/`.
2. The chunker splits text into character windows with a configurable overlap.
   The assistant uses the defaults of 500 characters and 50 characters.
3. `TfidfVectorizer` converts chunks into weighted word vectors.
4. The question is transformed with the same vectorizer.
5. Cosine similarity ranks the chunks; the assistant uses at most three chunks
   with a score of at least 0.1.
6. Each excerpt is sent with its original filename and chunk number.

TF-IDF is lexical retrieval: it relies on word overlap. A relevant paraphrase
can be missed, and a related word can retrieve an excerpt that does not answer
the question. The assistant is instructed to ignore irrelevant excerpts and
say when the guides do not contain the answer.

## How tool calling works

The assistant sends the model function schemas for:

- `calculate_student_average_tool`
- `check_student_pass_status_tool`

Each tool accepts exactly one `student_id` or `student_name`. The dispatcher
validates the arguments, loads the local CSV, and resolves a full name using
case-insensitive exact matching. If a name matches multiple rows, it reports
that an ID is required. The model is instructed to pass the name or ID the
user provided rather than inventing an ID. The local analyzer calculates the
average and grade; the result is returned to the model as a tool message.

## How token usage is tracked

After each successful Chat Completions call, `send_messages` passes the
response to the shared in-memory `TokenTracker`. The tracker uses the actual
prompt and completion token counts when present. If usage is missing, it
increments a missing-usage counter and does not invent token values.

Estimated cost is calculated from input and output token totals and the
configured prices per million tokens. Prices are not hardcoded. Estimates
apply only to the current process session and can be partial if an API response
did not include usage.

## Testing methodology

Run the complete test suite with:

```powershell
python -m pytest
```

The tests use temporary CSV and document fixtures where appropriate. OpenAI
calls are mocked, so tests do not need a real API key or spend API credits.
The final review run reported **71 passed, 0 failed, and 0 skipped**.

## Limitations

- All sample university policies and student information are fictional.
- Retrieval is lexical and cannot guarantee semantic relevance.
- Language-model responses may still be wrong; verify important information
  against authoritative sources.
- Live AI questions require a valid API key, an accessible model, compatible
  settings, and internet access.
- Token-based cost is an estimate, not a billing report.
- Conversation and usage history are not saved after process exit.
- Student results come from a static local CSV, not an official student
  information system.

## Future improvements

Potential future work includes retrieval evaluation, additional test
documents, configurable paths, and more robust cost handling for model-specific
pricing features. Any changes should retain the project's simple, beginner
friendly structure.
