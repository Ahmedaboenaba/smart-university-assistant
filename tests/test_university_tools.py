import csv

import pytest

from src.university_tools import (
    STUDENT_DATA_PATH,
    UNIVERSITY_TOOL_SCHEMAS,
    calculate_student_average_tool,
    check_student_pass_status_tool,
    execute_university_tool,
)


def test_tool_schemas_define_both_student_tools():
    functions = {
        tool["function"]["name"]: tool["function"]
        for tool in UNIVERSITY_TOOL_SCHEMAS
    }

    assert set(functions) == {
        "calculate_student_average_tool",
        "check_student_pass_status_tool",
    }
    for function in functions.values():
        assert function["parameters"]["required"] == []
        assert set(function["parameters"]["properties"]) == {
            "student_id",
            "student_name",
        }
        assert function["parameters"]["additionalProperties"] is False


def test_calculate_student_average_tool_uses_sample_csv():
    result = calculate_student_average_tool("SAMPLE-1001")

    assert result["average"] == pytest.approx((92 + 88 + 95) / 3)
    assert result["grade"] == "A"
    assert result["data_source"] == "Fictional student CSV data (students.csv)"
    assert STUDENT_DATA_PATH.is_file()


def test_student_tools_find_exact_full_name_case_insensitively():
    result = calculate_student_average_tool(student_name="aMiRa hAdDaD")

    assert result["student_id"] == "SAMPLE-1001"
    assert result["student_name"] == "Amira Haddad"
    assert result["average"] == pytest.approx((92 + 88 + 95) / 3)


def test_tool_dispatch_resolves_student_name_without_guessing_an_id():
    result = execute_university_tool(
        "calculate_student_average_tool",
        '{"student_name": "Amira Haddad"}',
    )

    assert result["student_id"] == "SAMPLE-1001"
    assert result["student_name"] == "Amira Haddad"


def test_unknown_student_name_is_reported():
    result = execute_university_tool(
        "calculate_student_average_tool",
        '{"student_name": "Unknown Example"}',
    )

    assert "No student found with name" in result["error"]


def test_ambiguous_student_name_asks_for_student_id(tmp_path, monkeypatch):
    csv_path = tmp_path / "students.csv"
    columns = [
        "student_id",
        "student_name",
        "course_name",
        "assignment_mark",
        "midterm_mark",
        "final_mark",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(
            [
                {
                    "student_id": "SAMPLE-2001",
                    "student_name": "Alex Example",
                    "course_name": "Sample Course",
                    "assignment_mark": "70",
                    "midterm_mark": "75",
                    "final_mark": "80",
                },
                {
                    "student_id": "SAMPLE-2002",
                    "student_name": "aLeX eXaMpLe",
                    "course_name": "Sample Course",
                    "assignment_mark": "80",
                    "midterm_mark": "85",
                    "final_mark": "90",
                },
            ]
        )
    monkeypatch.setattr("src.university_tools.STUDENT_DATA_PATH", csv_path)

    result = execute_university_tool(
        "check_student_pass_status_tool",
        '{"student_name": "Alex Example"}',
    )

    assert "Multiple students match name" in result["error"]
    assert "provide the student ID" in result["error"]


def test_check_student_pass_status_tool_uses_existing_grade_logic():
    result = check_student_pass_status_tool("SAMPLE-1001")

    assert result["passed"] is True
    assert result["status"] == "Pass"
    assert result["grade"] == "A"


def test_check_student_pass_status_tool_reports_non_passing_result():
    result = check_student_pass_status_tool("SAMPLE-1004")

    assert result["passed"] is False
    assert result["status"] == "Not pass"
    assert result["grade"] == "F"


def test_unknown_student_id_is_reported_by_tool():
    result = execute_university_tool(
        "calculate_student_average_tool",
        '{"student_id": "SAMPLE-UNKNOWN"}',
    )

    assert "No student found" in result["error"]


def test_tool_dispatch_rejects_malformed_arguments():
    result = execute_university_tool(
        "calculate_student_average_tool",
        '{"student_id": ""}',
    )

    assert result == {"error": "The student ID or full name must not be empty."}


def test_tool_dispatch_rejects_both_identifier_fields():
    result = execute_university_tool(
        "calculate_student_average_tool",
        '{"student_id": "SAMPLE-1001", "student_name": "Amira Haddad"}',
    )

    assert result == {
        "error": "Provide exactly one student_id or student_name."
    }
