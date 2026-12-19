import builtins

from main import main


def test_menu_rejects_invalid_input_and_exits(monkeypatch, capsys):
    choices = iter(["invalid", "6"])
    monkeypatch.setattr(builtins, "input", lambda _prompt="": next(choices))

    main()

    output = capsys.readouterr().out
    assert "Invalid selection" in output
    assert "Goodbye!" in output


def test_menu_analyzes_sample_student_data(monkeypatch, capsys):
    choices = iter(["2", "6"])
    monkeypatch.setattr(builtins, "input", lambda _prompt="": next(choices))

    main()

    output = capsys.readouterr().out
    assert "Students analyzed: 18" in output
    assert "fictional sample data" in output


def test_menu_handles_unknown_student_id(monkeypatch, capsys):
    choices = iter(["3", "SAMPLE-UNKNOWN", "6"])
    monkeypatch.setattr(builtins, "input", lambda _prompt="": next(choices))

    main()

    output = capsys.readouterr().out
    assert "No student found with ID" in output
    assert "Goodbye!" in output


def test_menu_displays_session_usage(monkeypatch, capsys):
    choices = iter(["5", "6"])
    monkeypatch.setattr(builtins, "input", lambda _prompt="": next(choices))

    main()

    output = capsys.readouterr().out
    assert "API Usage for This Session" in output
    assert "Total tokens reported" in output


def test_menu_distinguishes_student_csv_from_university_sources(monkeypatch, capsys):
    class FakeAssistant:
        last_sources = []
        last_student_sources = ["Fictional student CSV data (students.csv)"]

        def __init__(self):
            pass

        def answer_question(self, _question):
            return "Amira's average is 91.67."

    monkeypatch.setattr("main.UniversityAssistant", FakeAssistant)
    choices = iter(["1", "What is Amira Haddad's average?", "6"])
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(choices))

    main()

    output = capsys.readouterr().out
    assert "Fictional student data sources:" in output
    assert "students.csv" in output
    assert "University document sources:" not in output
