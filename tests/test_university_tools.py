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
        assert function["parameters"]["required"] == ["student_id"]
        assert function["parameters"]["properties"]["student_id"]["type"] == "string"


def test_calculate_student_average_tool_uses_sample_csv():
    result = calculate_student_average_tool("SAMPLE-1001")

    assert result["average"] == pytest.approx((92 + 88 + 95) / 3)
    assert result["grade"] == "A"
    assert result["data_source"] == "fictional sample student CSV"
    assert STUDENT_DATA_PATH.is_file()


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

    assert result == {"error": "Provide one non-empty student_id string."}
