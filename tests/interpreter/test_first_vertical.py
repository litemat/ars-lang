import asyncio

from ars.ast import Program
from ars.interpreter import Interpreter
from ars.lexer import Lexer
from ars.parser import Parser


def evaluate_source(source: str) -> tuple[object, Interpreter, list[str]]:
    parser = Parser(Lexer(source).tokenize())
    program = parser.parse_program()
    assert isinstance(program, Program)
    assert parser.is_at_end() is True

    lines: list[str] = []
    interpreter = Interpreter(output=lines.append)
    result = asyncio.run(interpreter.evaluate(program))
    return result, interpreter, lines


def test_first_complete_vertical_selects_true_branch() -> None:
    source = (
        "#target: 20\n"
        "\n"
        "value: 10\n"
        "result: value * 2\n"
        "\n"
        "if result = target:\n"
        '    print("works")\n'
        "else:\n"
        '    print("failed")'
    )

    result, interpreter, lines = evaluate_source(source)

    assert result is None
    assert lines == ["works"]
    assert interpreter.global_scope.get("target") == 20
    assert interpreter.global_scope.resolve_binding("target").constant is True
    assert interpreter.global_scope.get("value") == 10
    assert interpreter.global_scope.get("result") == 20


def test_first_complete_vertical_selects_false_branch() -> None:
    source = (
        "#target: 30\n"
        "\n"
        "value: 10\n"
        "result: value * 2\n"
        "\n"
        "if result = target:\n"
        '    print("works")\n'
        "else:\n"
        '    print("failed")'
    )

    result, interpreter, lines = evaluate_source(source)

    assert result is None
    assert lines == ["failed"]
    assert interpreter.global_scope.get("target") == 30
    assert interpreter.global_scope.get("result") == 20


def test_complete_elif_vertical_selects_critical_branch() -> None:
    source = (
        "#healthy: 200\n"
        "#critical: 500\n"
        "\n"
        "code: 503\n"
        "\n"
        "if code = healthy:\n"
        '    print("healthy")\n'
        "elif code >= critical:\n"
        '    print("critical")\n'
        "else:\n"
        '    print("unknown")'
    )

    result, interpreter, lines = evaluate_source(source)

    assert result is None
    assert lines == ["critical"]
    assert interpreter.global_scope.get("code") == 503
    assert interpreter.global_scope.resolve_binding("healthy").constant is True
    assert interpreter.global_scope.resolve_binding("critical").constant is True
