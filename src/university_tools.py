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
                "Look up a fictional sample student by ID and return their "
                "calculated average and grade from the sample CSV."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "student_id": {
                        "type": "string",
                        "description": "The exact student ID from the sample records.",
                    }
                },
                "required": ["student_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_student_pass_status_tool",
            "description": (
                "Look up a fictional sample student by ID and check whether "
                "their calculated course grade is passing."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "student_id": {
                        "type": "string",
                        "description": "The exact student ID from the sample records.",
                    }
                },
                "required": ["student_id"],
                "additionalProperties": False,
            },
        },
    },
]


def _get_analyzed_student(student_id: str) -> dict[str, Any]:
    students = load_student_data(STUDENT_DATA_PATH)
    student = get_student_by_id(student_id, students)
    return analyze_students([student])[0]


def calculate_student_average_tool(student_id: str) -> dict[str, Any]:
    """Calculate the average and grade for a fictional sample student."""
    student = _get_analyzed_student(student_id)
    return {
        "student_id": student["student_id"],
        "student_name": student["student_name"],
        "course_name": student["course_name"],
        "average": student["average"],
        "grade": student["grade"],
        "data_source": "fictional sample student CSV",
    }


def check_student_pass_status_tool(student_id: str) -> dict[str, Any]:
    """Check pass status using the grade from the existing analyzer."""
    student = _get_analyzed_student(student_id)
    passed = student["grade"] != "F"
    return {
        "student_id": student["student_id"],
        "student_name": student["student_name"],
        "course_name": student["course_name"],
        "average": student["average"],
        "grade": student["grade"],
        "passed": passed,
        "status": "Pass" if passed else "Not pass",
        "data_source": "fictional sample student CSV",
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

    if (
        not isinstance(parsed_arguments, dict)
        or set(parsed_arguments) != {"student_id"}
        or not isinstance(parsed_arguments["student_id"], str)
        or not parsed_arguments["student_id"].strip()
    ):
        return {"error": "Provide one non-empty student_id string."}

    try:
        return function(**parsed_arguments)
    except (TypeError, ValueError) as error:
        return {"error": str(error)}