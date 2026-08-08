import asyncio

import pytest

from ars.ast import Node
from ars.interpreter import Interpreter, UnsupportedNodeError
from ars.lexer import Lexer
from ars.parser import Parser
from ars.runtime.scope import Scope
from ars.runtime.values import RuntimeFormattingError


def parse_program(source: str) -> Node:
    return Parser(Lexer(source).tokenize()).parse_program()


def evaluate_source(
    source: str,
    *,
    interpreter: Interpreter,
    scope: Scope | None = None,
) -> object:
    return asyncio.run(interpreter.evaluate(parse_program(source), scope=scope))


def test_print_one_argument_emits_one_line_and_returns_null() -> None:
    lines: list[str] = []

    result = evaluate_source(
        'print("hello")',
        interpreter=Interpreter(output=lines.append),
    )

    assert lines == ["hello"]
    assert result is None


def test_print_accepts_zero_arguments() -> None:
    lines: list[str] = []

    result = evaluate_source("print()", interpreter=Interpreter(output=lines.append))

    assert lines == [""]
    assert result is None


def test_print_joins_multiple_arguments_with_one_space() -> None:
    lines: list[str] = []

    evaluate_source(
        'print("value:", 10, true, null)',
        interpreter=Interpreter(output=lines.append),
    )

    assert lines == ["value: 10 true null"]


def test_print_formats_current_scalar_values_with_ars_spellings() -> None:
    lines: list[str] = []
    source = (
        "print(10)\n"
        "print(3.5)\n"
        "print(true)\n"
        "print(false)\n"
        "print(null)\n"
        'print("hello")'
    )

    evaluate_source(source, interpreter=Interpreter(output=lines.append))

    assert lines == ["10", "3.5", "true", "false", "null", "hello"]


def test_print_formats_duration_percentage_and_ranges_without_expansion() -> None:
    lines: list[str] = []
    source = (
        "print(3s, 92.5%)\n"
        "print(1..10)\n"
        "print(1..10 by 2)"
    )

    evaluate_source(source, interpreter=Interpreter(output=lines.append))

    assert lines == ["3s 92.5%", "1..10", "1..10 by 2"]


def test_print_arguments_use_existing_expression_evaluation() -> None:
    lines: list[str] = []
    source = (
        "value: 10\n"
        "#limit: 20\n"
        "result: value * 2\n"
        'print("result:", result)\n'
        'print("matches:", result = limit)\n'
        "selected: null\n"
        'print("selected:", selected ?? 42)'
    )

    result = evaluate_source(source, interpreter=Interpreter(output=lines.append))

    assert lines == ["result: 20", "matches: true", "selected: 42"]
    assert result is None


def test_nested_print_uses_inner_result_as_null_argument() -> None:
    lines: list[str] = []

    result = evaluate_source(
        'print(print("inner"))',
        interpreter=Interpreter(output=lines.append),
    )

    assert lines == ["inner", "null"]
    assert result is None


def test_print_result_can_be_assigned_as_null() -> None:
    lines: list[str] = []
    interpreter = Interpreter(output=lines.append)

    result = evaluate_source(
        'result: print("hello")',
        interpreter=interpreter,
    )

    assert lines == ["hello"]
    assert result is None
    assert interpreter.global_scope.get("result") is None


def test_multiple_print_calls_preserve_program_order() -> None:
    lines: list[str] = []

    result = evaluate_source(
        'print("one")\nprint("two")\nprint("three")',
        interpreter=Interpreter(output=lines.append),
    )

    assert lines == ["one", "two", "three"]
    assert result is None


def test_output_sinks_are_isolated_per_interpreter() -> None:
    first_lines: list[str] = []
    second_lines: list[str] = []

    evaluate_source('print("first")', interpreter=Interpreter(output=first_lines.append))
    evaluate_source('print("second")', interpreter=Interpreter(output=second_lines.append))

    assert first_lines == ["first"]
    assert second_lines == ["second"]


def test_default_output_sink_uses_stdout(capsys: pytest.CaptureFixture[str]) -> None:
    result = evaluate_source('print("hello")', interpreter=Interpreter())

    assert result is None
    assert capsys.readouterr().out == "hello\n"


def test_unknown_runtime_value_raises_formatting_error_without_output() -> None:
    lines: list[str] = []

    with pytest.raises(RuntimeFormattingError) as raised:
        evaluate_source("print(print)", interpreter=Interpreter(output=lines.append))

    assert raised.value.value_type.__name__ == "BuiltinFunction"
    assert "0x" not in str(raised.value)
    assert lines == []


def test_full_lexer_parser_interpreter_print_integration() -> None:
    lines: list[str] = []
    source = (
        "#target: 20\n"
        "\n"
        "value: 10\n"
        "result: value * 2\n"
        "\n"
        'print("result:", result)\n'
        'print("matches:", result = target)'
    )

    result = evaluate_source(source, interpreter=Interpreter(output=lines.append))

    assert lines == ["result: 20", "matches: true"]
    assert result is None


def test_if_statement_remains_unsupported_even_with_print_body() -> None:
    with pytest.raises(UnsupportedNodeError) as raised:
        evaluate_source(
            'if true:\n    print("yes")',
            interpreter=Interpreter(output=lambda line: None),
        )

    assert raised.value.node_type.__name__ == "IfStatement"


def test_empty_program_emits_nothing() -> None:
    lines: list[str] = []

    result = evaluate_source("", interpreter=Interpreter(output=lines.append))

    assert result is None
    assert lines == []
