# Smart University Assistant

A beginner-friendly Python project for a fictional university assistant.

The records in `data/students.csv` and the policies in `data/documents/` are
fictional demonstration content only. They do not represent real students or
official university requirements.

## Set up

Use Python 3.11 or newer. From the project root, create and activate a virtual
environment, then install the project dependencies:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env` and replace its placeholders with your
configuration before using AI features. Set both token-price values to the
provider's current prices per one million tokens for cost estimates. The
application does not need an API key just to start.
For GPT-6 Luna Chat Completions function calling, also set
`OPENAI_REASONING_EFFORT=none` in `.env`.

## Run

```powershell
python main.py
```

The menu can answer questions from the sample university guides, analyze the
fictional student CSV, calculate an individual student's average or pass
status, and show session API usage. Token costs are estimates based on usage
reported by the API and the configured prices; missing usage is not counted.

## Test

```powershell
python -m pytest
```