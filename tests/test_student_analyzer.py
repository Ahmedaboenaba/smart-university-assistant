import csv

import pytest

from src.student_analyzer import (
    analyze_students,
    assign_grade,
    calculate_student_average,
    get_class_statistics,
    get_student_by_id,
    load_student_data,
)


SAMPLE_STUDENTS = [
    {
        "student_id": "S-1",
        "student_name": "Ari Example",
        "course_name": "Sample Course",
        "assignment_mark": "90",
        "midterm_mark": "80",
        "final_mark": "70",
    },
    {
        "student_id": "S-2",
        "student_name": "Bea Example",
        "course_name": "Sample Course",
        "assignment_mark": "60",
        "midterm_mark": "50",
        "final_mark": "40",
    },
]


def write_csv(path, columns, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def test_load_student_data_reads_valid_csv(tmp_path):
    path = tmp_path / "students.csv"
    write_csv(path, SAMPLE_STUDENTS[0].keys(), SAMPLE_STUDENTS[:1])

    assert load_student_data(path) == SAMPLE_STUDENTS[:1]


def test_load_student_data_reports_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError, match="Student data file not found"):
        load_student_data(tmp_path / "missing.csv")


def test_load_student_data_reports_missing_required_columns(tmp_path):
    path = tmp_path / "students.csv"
    write_csv(path, ["student_id", "student_name"], [])

    with pytest.raises(ValueError, match="missing required columns"):
        load_student_data(path)


def test_calculate_student_average():
    assert calculate_student_average(SAMPLE_STUDENTS[0]) == 80


@pytest.mark.parametrize(
    ("average", "expected_grade"),
    [(85, "A"), (84.99, "B"), (70, "B"), (69.99, "C"),
     (60, "C"), (59.99, "D"), (50, "D"), (49.99, "F")],
)
def test_assign_grade_uses_documented_boundaries(average, expected_grade):
    assert assign_grade(average) == expected_grade


def test_get_student_by_id_reports_unknown_id():
    with pytest.raises(ValueError, match="No student found with ID"):
        get_student_by_id("missing", SAMPLE_STUDENTS)


@pytest.mark.parametrize("invalid_mark", ["", "not-a-number", "-1", "100.1", "nan"])
def test_calculate_student_average_rejects_invalid_marks(invalid_mark):
    student = {**SAMPLE_STUDENTS[0], "final_mark": invalid_mark}

    with pytest.raises(ValueError, match="final_mark"):
        calculate_student_average(student)


def test_load_student_data_rejects_invalid_marks(tmp_path):
    path = tmp_path / "students.csv"
    invalid_student = {**SAMPLE_STUDENTS[0], "midterm_mark": "101"}
    write_csv(path, invalid_student.keys(), [invalid_student])

    with pytest.raises(ValueError, match="midterm_mark"):
        load_student_data(path)


def test_analyze_students_adds_average_and_grade():
    analyzed = analyze_students(SAMPLE_STUDENTS)

    assert analyzed[0]["average"] == 80
    assert analyzed[0]["grade"] == "B"
    assert analyzed[1]["average"] == 50
    assert analyzed[1]["grade"] == "D"
    assert SAMPLE_STUDENTS[0].get("average") is None


def test_get_class_statistics():
    assert get_class_statistics(SAMPLE_STUDENTS) == {
        "class_average": 65,
        "highest_average": 80,
        "lowest_average": 50,
        "student_count": 2,
    }


def test_get_class_statistics_rejects_empty_class():
    with pytest.raises(ValueError, match="At least one student"):
        get_class_statistics([])
