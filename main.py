from typing import Any

from src.assistant import AssistantError, UniversityAssistant
from src.config import ConfigurationError
from src.student_analyzer import (
    analyze_students,
    get_class_statistics,
    load_student_data,
)
from src.token_tracker import get_session_token_tracker
from src.university_tools import (
    STUDENT_DATA_PATH,
    calculate_student_average_tool,
    check_student_pass_status_tool,
)


def _show_menu() -> None:
    print("\nMain Menu")
    print("1. Ask the AI University Assistant")
    print("2. Analyze student marks")
    print("3. Calculate a student's average")
    print("4. Check whether a student passed")
    print("5. View API usage statistics")
    print("6. Exit")


def _ask_student_id() -> str | None:
    student_id = input("Enter student ID (or leave blank to return): ").strip()
    if not student_id:
        print("Returning to the main menu.")
        return None
    return student_id


def _display_student_tool_result(result: dict[str, Any]) -> None:
    print(f"\nStudent: {result['student_name']} ({result['student_id']})")
    print(f"Course: {result['course_name']}")
    print(f"Average: {result['average']:.2f}")
    print(f"Grade: {result['grade']}")
    if "status" in result:
        print(f"Pass status: {result['status']}")
    print("Data source: fictional sample student records.")


def _analyze_all_students() -> None:
    try:
        students = load_student_data(STUDENT_DATA_PATH)
        analyzed_students = analyze_students(students)
        statistics = get_class_statistics(students)
    except (FileNotFoundError, ValueError) as error:
        print(f"Could not analyze student data: {error}")
        return

    print(f"\nStudents analyzed: {statistics['student_count']}")
    print(f"Class average: {statistics['class_average']:.2f}")
    print(f"Highest average: {statistics['highest_average']:.2f}")
    print(f"Lowest average: {statistics['lowest_average']:.2f}")
    print("\nStudent results (fictional sample data):")
    for student in analyzed_students:
        print(
            f"- {student['student_id']}: {student['student_name']} | "
            f"{student['course_name']} | Average {student['average']:.2f} | "
            f"Grade {student['grade']}"
        )


def _show_usage_statistics() -> None:
    summary = get_session_token_tracker().get_summary()
    print("\nAPI Usage for This Session")
    print(f"Successful API responses: {summary['successful_responses']}")
    print(f"Responses with reported usage: {summary['responses_with_usage']}")
    print(f"Responses without usage data: {summary['responses_without_usage']}")
    print(f"Input tokens reported: {summary['input_tokens']}")
    print(f"Output tokens reported: {summary['output_tokens']}")
    print(f"Total tokens reported: {summary['total_tokens']}")

    estimated_cost = summary["estimated_cost"]
    if not isinstance(estimated_cost, (int, float)):
        print("Estimated API cost: unavailable.")
        if summary["pricing_message"]:
            print(f"Pricing configuration: {summary['pricing_message']}")
    else:
        print(f"Estimated API cost: ${estimated_cost:.8f}")
        print("Cost is an estimate based on configured prices.")
        if summary["cost_estimate_is_partial"]:
            print("This estimate excludes responses without reported token usage.")


def main() -> None:
    print("Welcome to the Smart University Assistant!")
    print("University guides and student records are fictional examples.")
    assistant = None

    while True:
        _show_menu()
        try:
            choice = input("Select an option (1-6): ").strip()
        except EOFError:
            print("\nGoodbye! Thanks for using the assistant.")
            return

        if choice == "1":
            question = input(
                "\nEnter your question (or leave blank to return): "
            ).strip()
            if not question:
                print("Returning to the main menu.")
                continue
            try:
                if assistant is None:
                    assistant = UniversityAssistant()
                answer = assistant.answer_question(question)
                print(f"\nAssistant:\n{answer}")
                if assistant.last_student_sources:
                    print("\nFictional student data sources:")
                    for source in assistant.last_student_sources:
                        print(f"- {source}")
                if assistant.last_sources:
                    print("\nUniversity document sources:")
                    for filename in assistant.last_sources:
                        print(f"- {filename}")
                elif not assistant.last_student_sources:
                    print("\nNo relevant university documents were retrieved.")
            except (
                AssistantError,
                ConfigurationError,
                FileNotFoundError,
                ValueError,
            ) as error:
                print(f"Could not answer the question: {error}")
        elif choice == "2":
            _analyze_all_students()
        elif choice == "3":
            student_id = _ask_student_id()
            if student_id is not None:
                try:
                    result = calculate_student_average_tool(student_id)
                    _display_student_tool_result(result)
                except (FileNotFoundError, ValueError) as error:
                    print(f"Could not calculate the student's average: {error}")
        elif choice == "4":
            student_id = _ask_student_id()
            if student_id is not None:
                try:
                    result = check_student_pass_status_tool(student_id)
                    _display_student_tool_result(result)
                except (FileNotFoundError, ValueError) as error:
                    print(f"Could not check the student's pass status: {error}")
        elif choice == "5":
            _show_usage_statistics()
        elif choice == "6":
            print("Goodbye! Thanks for using the Smart University Assistant.")
            return
        else:
            print("Invalid selection. Please enter a number from 1 to 6.")


if __name__ == "__main__":
    main()
