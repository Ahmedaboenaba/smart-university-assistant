import csv
import math
from pathlib import Path
from typing import Any

MARK_COLUMNS = ("assignment_mark", "midterm_mark", "final_mark")
REQUIRED_COLUMNS = (
    "student_id",
    "student_name",
    "course_name",
    *MARK_COLUMNS,
)


def _parse_mark(value: Any, column_name: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{column_name} must be a number from 0 to 100.")

    try:
        mark = float(value)
    except (OverflowError, TypeError, ValueError):
        raise ValueError(
            f"{column_name} must be a number from 0 to 100."
        ) from None

    if not math.isfinite(mark) or not 0 <= mark <= 100:
        raise ValueError(f"{column_name} must be a number from 0 to 100.")
    return mark


def load_student_data(file_path: str | Path) -> list[dict[str, str]]:
    """Load and validate student records from a CSV file."""
    path = Path(file_path)
    try:
        file = path.open(newline="", encoding="utf-8-sig")
    except FileNotFoundError:
        raise FileNotFoundError(f"Student data file not found: {path}") from None

    try:
        with file:
            reader = csv.DictReader(file)
            fieldnames = reader.fieldnames
            if not fieldnames:
                raise ValueError("Student CSV is missing its header row.")
            if len(fieldnames) != len(set(fieldnames)):
                raise ValueError("Student CSV contains duplicate column names.")

            missing_columns = [
                column for column in REQUIRED_COLUMNS if column not in fieldnames
            ]
            if missing_columns:
                raise ValueError(
                    "Student CSV is missing required columns: "
                    + ", ".join(missing_columns)
                )

            students = []
            seen_ids = set()
            for row_number, row in enumerate(reader, start=2):
                if None in row:
                    raise ValueError(
                        f"Student CSV row {row_number} contains extra values."
                    )

                student = {
                    column: (row.get(column) or "").strip()
                    for column in REQUIRED_COLUMNS
                }
                for column in ("student_id", "student_name", "course_name"):
                    if not student[column]:
                        raise ValueError(
                            f"Student CSV row {row_number} has an empty {column}."
                        )

                if student["student_id"] in seen_ids:
                    raise ValueError(
                        f"Student CSV row {row_number} has duplicate student ID "
                        f"{student['student_id']}."
                    )
                seen_ids.add(student["student_id"])

                for column in MARK_COLUMNS:
                    _parse_mark(student[column], column)
                students.append(student)
    except (csv.Error, UnicodeDecodeError) as error:
        raise ValueError(f"Could not read valid student CSV data: {error}") from error

    return students


def calculate_student_average(student_record: dict[str, Any]) -> float:
    """Return the equal-weight arithmetic mean of the three course marks."""
    marks = [_parse_mark(student_record.get(column), column) for column in MARK_COLUMNS]
    return sum(marks) / len(MARK_COLUMNS)


def assign_grade(average: float) -> str:
    """Assign the grade defined by the illustrative academic regulations."""
    mark = _parse_mark(average, "average")
    if mark >= 85:
        return "A"
    if mark >= 70:
        return "B"
    if mark >= 60:
        return "C"
    if mark >= 50:
        return "D"
    return "F"


def get_student_by_id(
    student_id: str, students: list[dict[str, Any]]
) -> dict[str, Any]:
    """Return a student by ID, or raise a clear error if there is no match."""
    requested_id = str(student_id).strip()
    for student in students:
        if str(student.get("student_id", "")).strip() == requested_id:
            return student
    raise ValueError(f"No student found with ID {requested_id!r}.")


def analyze_students(students: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return student records augmented with their average and letter grade."""
    results = []
    for student in students:
        average = calculate_student_average(student)
        results.append({**student, "average": average, "grade": assign_grade(average)})
    return results


def get_class_statistics(students: list[dict[str, Any]]) -> dict[str, float | int]:
    """Return class average, highest and lowest averages, and student count."""
    if not students:
        raise ValueError("At least one student is required for class statistics.")

    averages = [calculate_student_average(student) for student in students]
    return {
        "class_average": sum(averages) / len(averages),
        "highest_average": max(averages),
        "lowest_average": min(averages),
        "student_count": len(averages),
    }
