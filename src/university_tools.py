import json
from pathlib import Path
from typing import Any

from src.student_analyzer import (
    analyze_students,
    get_student_by_id,
    load_student_data,
)

STUDENT_DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "students.csv"

UNIVERSITY_TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "calculate_student_average_tool",
            "description": (
                "Look up one fictional sample student using exactly one "
                "student ID or full name, then return their average and grade. "
                "Do not guess student IDs."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "student_id": {
                        "type": "string",
                        "description": "An exact student ID supplied by the user.",
                    },
                    "student_name": {
                        "type": "string",
                        "description": (
                            "The full student name supplied by the user; "
                            "matched case-insensitively."
                        ),
                    }
                },
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_student_pass_status_tool",
            "description": (
                "Look up one fictional sample student using exactly one "
                "student ID or full name, then check whether their grade is "
                "passing. Do not guess student IDs."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "student_id": {
                        "type": "string",
                        "description": "An exact student ID supplied by the user.",
                    },
                    "student_name": {
                        "type": "string",
                        "description": (
                            "The full student name supplied by the user; "
                            "matched case-insensitively."
                        ),
                    }
                },
                "required": [],
                "additionalProperties": False,
            },
        },
    },
]

STUDENT_RESULT_TOOL_NAMES = frozenset(
    {
        "calculate_student_average_tool",
        "check_student_pass_status_tool",
    }
)


def _get_analyzed_student(
    student_id: str | None = None,
    student_name: str | None = None,
) -> dict[str, Any]:
    if (student_id is None) == (student_name is None):
        raise ValueError("Provide exactly one student_id or student_name.")

    lookup_value = student_id if student_id is not None else student_name
    if not isinstance(lookup_value, str) or not lookup_value.strip():
        raise ValueError("The student ID or full name must not be empty.")

    students = load_student_data(STUDENT_DATA_PATH)
    if student_id is not None:
        student = get_student_by_id(student_id, students)
    else:
        requested_name = student_name.strip().casefold()
        matches = [
            record
            for record in students
            if record["student_name"].strip().casefold() == requested_name
        ]
        if not matches:
            raise ValueError(f"No student found with name {student_name!r}.")
        if len(matches) > 1:
            raise ValueError(
                f"Multiple students match name {student_name!r}; "
                "please provide the student ID."
            )
        student = matches[0]
    return analyze_students([student])[0]


def calculate_student_average_tool(
    student_id: str | None = None,
    student_name: str | None = None,
) -> dict[str, Any]:
    """Calculate the average and grade for a fictional sample student."""
    student = _get_analyzed_student(student_id, student_name)
    return {
        "student_id": student["student_id"],
        "student_name": student["student_name"],
        "course_name": student["course_name"],
        "average": student["average"],
        "grade": student["grade"],
        "data_source": "Fictional student CSV data (students.csv)",
    }


def check_student_pass_status_tool(
    student_id: str | None = None,
    student_name: str | None = None,
) -> dict[str, Any]:
    """Check pass status using the grade from the existing analyzer."""
    student = _get_analyzed_student(student_id, student_name)
    passed = student["grade"] != "F"
    return {
        "student_id": student["student_id"],
        "student_name": student["student_name"],
        "course_name": student["course_name"],
        "average": student["average"],
        "grade": student["grade"],
        "passed": passed,
        "status": "Pass" if passed else "Not pass",
        "data_source": "Fictional student CSV data (students.csv)",
    }


TOOL_FUNCTIONS = {
    "calculate_student_average_tool": calculate_student_average_tool,
    "check_student_pass_status_tool": check_student_pass_status_tool,
}


def execute_university_tool(
    tool_name: str,
    arguments: str,
) -> dict[str, Any]:
    """Validate model-supplied arguments and run an allowlisted local tool."""
    function = TOOL_FUNCTIONS.get(tool_name)
    if function is None:
        return {"error": "The requested tool is not available."}

    try:
        parsed_arguments = json.loads(arguments)
    except (TypeError, json.JSONDecodeError):
        return {"error": "The tool arguments were not valid JSON."}

    if not isinstance(parsed_arguments, dict) or set(parsed_arguments) not in (
        {"student_id"},
        {"student_name"},
    ):
        return {"error": "Provide exactly one student_id or student_name."}

    lookup_value = next(iter(parsed_arguments.values()))
    if not isinstance(lookup_value, str) or not lookup_value.strip():
        return {"error": "The student ID or full name must not be empty."}

    try:
        return function(**parsed_arguments)
    except (TypeError, ValueError) as error:
        return {"error": str(error)}