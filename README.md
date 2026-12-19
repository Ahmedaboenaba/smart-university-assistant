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
configuration before using AI features. The application does not need an API
key just to start.

## Run

```powershell
python main.py
```

## Test

```powershell
python -m pytest
```