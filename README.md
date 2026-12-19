# Smart University Assistant

## 2. Project Overview

Smart University Assistant is a beginner-friendly Python command-line project
that answers university questions from fictional sample guides, analyzes
fictional student marks, and demonstrates OpenAI tool calling and API usage
tracking.

All university policies and student records in this repository are
demonstrations. They are not official rules or real student information.

## 3. Problem Statement

Students often need to find policy information in university documents and
understand their marks. This project demonstrates a small local assistant that
can retrieve relevant guide excerpts and calculate results from a sample CSV
without asking an AI model to invent university policies or perform student
arithmetic.

## 4. Project Objectives

- Answer questions using the supplied university guide documents.
- Retrieve relevant excerpts with a lightweight TF-IDF pipeline.
- Calculate student averages and grades from validated CSV records.
- Demonstrate local Python tools called through the OpenAI Chat Completions
  function-calling interface.
- Track reported API token usage and estimate cost from configured prices.
- Keep the code and command-line interface understandable to new Python
  developers.

## 5. Features

- Menu-driven CLI for questions, student analysis, and usage statistics.
- Search of `.txt` guides with source filenames preserved.
- Local lookup by exact student ID or full name (case-insensitive).
- Equal-weight average calculation and the grade bands in the sample
  regulations.
- Pass-status tool based on the existing grade calculation.
- Bounded in-memory conversation history.
- Session token totals and configurable cost estimates.
- Mocked API tests; running the test suite does not require an API key.

## 6. Technologies Used

- Python 3.11 or newer
- OpenAI Python SDK and Chat Completions API
- scikit-learn `TfidfVectorizer` and cosine similarity
- python-dotenv
- pytest

## 7. Project Architecture

`main.py` presents the CLI and calls the appropriate module. The assistant
retrieves guide excerpts, assembles the model request, and dispatches any
selected function call to an allowlisted local tool. Student tools use the
validated CSV loader and analysis functions. Successful API responses are
passed to the session token tracker.

```text
CLI -> Assistant -> TF-IDF Retriever -> University Documents
                 -> Local Student Tools -> students.csv
                 -> OpenAI Chat Completions
                 -> Session Token Tracker
```

## 8. Project Folder Structure

```text
smart-university-assistant/
├── data/
│   ├── documents/
│   │   ├── academic_regulations.txt
│   │   ├── exam_guidelines.txt
│   │   └── registration_guide.txt
│   └── students.csv
├── docs/
│   ├── PROJECT_DOCUMENTATION.md
│   └── SAMPLE_QA.md
├── src/
│   ├── __init__.py
│   ├── assistant.py
│   ├── config.py
│   ├── document_loader.py
│   ├── retriever.py
│   ├── student_analyzer.py
│   ├── token_tracker.py
│   └── university_tools.py
├── tests/
│   ├── test_assistant.py
│   ├── test_config.py
│   ├── test_document_loader.py
│   ├── test_main.py
│   ├── test_retriever.py
│   ├── test_student_analyzer.py
│   ├── test_token_tracker.py
│   └── test_university_tools.py
├── .env.example
├── .gitignore
├── main.py
├── README.md
└── requirements.txt
```

The local `.env` file is intentionally not part of the tracked project.

## 9. Installation Requirements

- Python 3.11 or newer and pip.
- Internet access and a valid OpenAI API key are needed only for menu option 1.
- Student analysis and document retrieval run locally.

## 10. Installation Instructions

From the repository root, create a virtual environment and install the listed
dependencies.

**Windows PowerShell**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

**macOS or Linux**

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## 11. Environment Configuration

Copy the example file, then edit `.env` locally. Never commit or share the
actual API key.

```powershell
Copy-Item .env.example .env
```

Set the following values in `.env`:

```dotenv
OPENAI_API_KEY=your-api-key
OPENAI_MODEL=your-chat-completions-model-id
INPUT_COST_PER_1M_TOKENS=your-input-price-per-million
OUTPUT_COST_PER_1M_TOKENS=your-output-price-per-million
```

The two price settings must use the provider's current prices per one million
tokens. They are used only for cost estimates. `OPENAI_REASONING_EFFORT` is
optional; for GPT-6 Luna function calling through Chat Completions, set:

```dotenv
OPENAI_REASONING_EFFORT=none
```

See the [GPT-6 Luna model documentation](https://developers.openai.com/api/docs/models/gpt-6-luna)
for that model-specific requirement. The application can start without an API
key, but the AI question option requires valid AI configuration.

## 12. How to Run the Application

Activate the virtual environment, then run:

```powershell
python main.py
```

The project can also run without activating the environment if called with the
environment's Python executable.

## 13. How to Use Each Feature

Choose a menu number:

1. **Ask the AI University Assistant** — enter a question. Retrieved university
   document filenames are shown separately from student CSV sources. An empty
   question returns to the menu.
2. **Analyze student marks** — view averages and grades for all sample
   students, plus class statistics.
3. **Calculate a student's average** — enter an exact student ID.
4. **Check whether a student passed** — enter an exact student ID.
5. **View API usage statistics** — see reported usage and the estimated cost
   for this process session.
6. **Exit** — close the application.

For options 3 and 4, a blank ID returns to the menu. AI tools also support full
student names when the model selects a tool.

## 14. Sample Questions and Answers

These expected answers are based on the fictional sample documents:

| Question | Expected answer | Source |
|---|---|---|
| How is the overall course mark calculated? | It is the arithmetic mean of the assignment, midterm, and final marks; all three are equally weighted. | `academic_regulations.txt` |
| What overall mark is a pass? | 50 or higher is a pass; no separate component minimum is defined in this example. | `academic_regulations.txt` |
| What are the grade boundaries? | A: 85+, B: 70–<85, C: 60–<70, D: 50–<60, F: <50. | `academic_regulations.txt` |
| When may a student add or drop a course? | During the first five business days of the term in this illustrative guide. | `registration_guide.txt` |
| What identification is requested at an exam? | Bring a current student identification card and show it if requested by the exam supervisor. | `exam_guidelines.txt` |
| What mark is used for a completed prerequisite in this example? | The prerequisite is considered completed with an overall mark of at least 50. | `registration_guide.txt` |

These statements are illustrative only, not official university policy.

## 15. Sample Tool Calling Scenarios

**Average by full name**

- User: “What is Amira Haddad's average?”
- The model can call `calculate_student_average_tool` with
  `student_name="Amira Haddad"`.
- Local lookup resolves `SAMPLE-1001` from the CSV. The existing analyzer
  calculates an average of approximately **91.67**, grade **A**.
- The result source is identified as the fictional `students.csv` data.

**Pass status by student ID**

- User: “Did SAMPLE-1004 pass?”
- The model can call `check_student_pass_status_tool` with
  `student_id="SAMPLE-1004"`.
- The CSV marks produce an average of approximately **43.33**, grade **F**;
  the tool returns **Not pass**.

If a full name matches multiple rows, the tool asks for a student ID. It does
not invent IDs.

## 16. Student CSV Dataset Description

[`data/students.csv`](data/students.csv) contains 18 fictional records across
six sample courses. Its columns are `student_id`, `student_name`, `course_name`,
`assignment_mark`, `midterm_mark`, and `final_mark`. Marks are numeric values
from 0 to 100. The analyzer validates columns, records, IDs, and marks before
calculating results.

## 17. RAG Workflow Explanation

1. `document_loader.py` reads `.txt` files and preserves their filenames.
2. It creates character-based chunks (default 500 characters, 50-character
   overlap) with chunk identifiers.
3. `retriever.py` builds a scikit-learn TF-IDF index and scores a question with
   cosine similarity.
4. The assistant includes the top three chunks above the configured
   `0.1` minimum relevance threshold in the model context.
5. The assistant prompt instructs the model to cite sources and state when
   relevant information is not present.

This is lexical retrieval, not semantic search. Keyword overlap can return
irrelevant excerpts, so the model is instructed not to treat irrelevant
chunks as evidence.

## 18. Token Tracking and Cost Estimation

The tracker uses `prompt_tokens` and `completion_tokens` reported in successful
Chat Completions responses. If usage is missing, token totals are not guessed;
the response is counted separately as missing usage.

```text
Input cost  = input tokens  / 1,000,000 × configured input price
Output cost = output tokens / 1,000,000 × configured output price
Total cost  = input cost + output cost
```

Costs are estimates, use the configured prices, and cover the current process
session only. They are not billing records.

## 19. Testing Instructions and Results

Run all unit tests from the project root:

```powershell
python -m pytest
```

The tests cover configuration, document loading and retrieval, student
analysis, local tools, assistant behavior, token tracking, and CLI behavior.
OpenAI calls are mocked; a real API key is not required for tests.

**Final review result:** 71 passed, 0 failed, 0 skipped.

## 20. Project Limitations

- Sample policies and student data are fictional and must not be used as real
  university guidance or records.
- TF-IDF ranks lexical overlap and may miss paraphrases or return unrelated
  chunks. The model's instructions reduce but cannot eliminate answer errors.
- API answers require a working internet connection, valid key, model access,
  and compatible model settings.
- Token costs are estimates based on configured prices and reported usage;
  missing usage and provider-specific pricing details may make them partial.
- Conversation history and usage totals are in memory only and reset when the
  application exits.
- The student dataset is a local demonstration CSV, not a live student system.

## 21. Security Considerations

- `.env` is ignored by Git. Keep API keys in the local environment and rotate
  any key that has been exposed.
- `.env.example` contains placeholders only.
- Confirm `git status` and staged changes before committing; do not stage
  credentials.
- Student names and IDs in the dataset are explicitly fictional.
- API error messages shown to users are sanitized; the application does not
  log API credentials.

## 22. Future Improvements

- Add broader retrieval evaluation and more representative sample questions.
- Add explicit model-specific API configuration validation.
- Add user-selectable data paths and richer CLI output.
- Expand the tests for ambiguous retrieval and model/tool compatibility.

## 23. Author and Acknowledgments

**Author:** @Ahmedaboenaba

Thanks to the maintainers of the OpenAI Python SDK, scikit-learn,
python-dotenv, and pytest. The project uses these packages as listed in
[`requirements.txt`](requirements.txt).

### GitHub Publication Commands

Create an empty GitHub repository first. For a fresh local project directory:

```bash
git init
git add .
git diff --cached --check
git commit -m "Prepare Smart University Assistant for review"
git branch -M main
git remote add origin https://github.com/<YOUR-USERNAME>/<NEW-REPOSITORY>.git
git push -u origin main
```

This checkout already has a Git repository and an `origin` remote. To point
this checkout at a different new repository, replace the remote URL instead
of adding a second `origin`:

```bash
git status --short
git add .
git diff --cached --check
git commit -m "Prepare Smart University Assistant for review"
git remote set-url origin https://github.com/<YOUR-USERNAME>/<NEW-REPOSITORY>.git
git push -u origin main
```

Review the staged files and confirm the remote URL before running the push
command. These instructions do not publish anything automatically.
