import pytest

from ars.lexer import Lexer, LexerError
from ars.tokens import Token, TokenType


@pytest.mark.parametrize(
    "source",
    ["500ms", "250ms", "3s", "5m", "24h", "0.5s", "1.5m", "250.5ms"],
)
def test_duration_literals_preserve_exact_spelling(source: str) -> None:
    assert Lexer(source).tokenize() == [
        Token(TokenType.DURATION, source, 1, 1),
        Token(TokenType.EOF, None, 1, len(source) + 1),
    ]


def test_milliseconds_use_longest_suffix_match() -> None:
    tokens = Lexer("500ms").tokenize()

    assert tokens == [
        Token(TokenType.DURATION, "500ms", 1, 1),
        Token(TokenType.EOF, None, 1, 6),
    ]


@pytest.mark.parametrize("source", ["0%", "1%", "80%", "100%", "92.5%", "0.5%"])
def test_percentage_literals_preserve_exact_spelling(source: str) -> None:
    assert Lexer(source).tokenize() == [
        Token(TokenType.PERCENTAGE, source, 1, 1),
        Token(TokenType.EOF, None, 1, len(source) + 1),
    ]


def test_literal_spelling_is_not_reconstructed_from_numeric_value() -> None:
    assert Lexer("1.0s 80.0%").tokenize() == [
        Token(TokenType.DURATION, "1.0s", 1, 1),
        Token(TokenType.PERCENTAGE, "80.0%", 1, 6),
        Token(TokenType.EOF, None, 1, 11),
    ]


def test_numbers_durations_and_percentages_remain_distinct() -> None:
    assert Lexer("500 500ms 80 80%").tokenize() == [
        Token(TokenType.NUMBER, 500, 1, 1),
        Token(TokenType.DURATION, "500ms", 1, 5),
        Token(TokenType.NUMBER, 80, 1, 11),
        Token(TokenType.PERCENTAGE, "80%", 1, 14),
        Token(TokenType.EOF, None, 1, 17),
    ]


def test_multiple_duration_units_preserve_positions() -> None:
    assert Lexer("500ms 3s 5m 24h").tokenize() == [
        Token(TokenType.DURATION, "500ms", 1, 1),
        Token(TokenType.DURATION, "3s", 1, 7),
        Token(TokenType.DURATION, "5m", 1, 10),
        Token(TokenType.DURATION, "24h", 1, 13),
        Token(TokenType.EOF, None, 1, 16),
    ]


def test_comments_after_duration_and_percentage_preserve_newlines() -> None:
    assert Lexer("500ms--comment\n92.5% -- disk\n").tokenize() == [
        Token(TokenType.DURATION, "500ms", 1, 1),
        Token(TokenType.NEWLINE, "\n", 1, 15),
        Token(TokenType.PERCENTAGE, "92.5%", 2, 1),
        Token(TokenType.NEWLINE, "\n", 2, 14),
        Token(TokenType.EOF, None, 3, 1),
    ]


def test_newlines_and_leading_whitespace_preserve_positions() -> None:
    assert Lexer("500ms\n  92.5%").tokenize() == [
        Token(TokenType.DURATION, "500ms", 1, 1),
        Token(TokenType.NEWLINE, "\n", 1, 6),
        Token(TokenType.PERCENTAGE, "92.5%", 2, 3),
        Token(TokenType.EOF, None, 2, 8),
    ]


@pytest.mark.parametrize(
    ("source", "column"),
    [(".5s", 1), ("1.s", 2), (".5%", 1), ("1.%", 2)],
)
def test_invalid_decimal_forms_do_not_become_suffixed_literals(
    source: str, column: int
) -> None:
    with pytest.raises(LexerError) as error:
        Lexer(source).tokenize()

    assert error.value.character == "."
    assert error.value.line == 1
    assert error.value.column == column


@pytest.mark.parametrize(
    ("source", "identifier"),
    [("500msx", "msx"), ("10seconds", "seconds")],
)
def test_unknown_longer_unit_is_not_partially_recognized(
    source: str, identifier: str
) -> None:
    numeric_length = len(source) - len(identifier)

    assert Lexer(source).tokenize() == [
        Token(TokenType.NUMBER, int(source[:numeric_length]), 1, 1),
        Token(TokenType.IDENT, identifier, 1, numeric_length + 1),
        Token(TokenType.EOF, None, 1, len(source) + 1),
    ]


@pytest.mark.parametrize("source", ["ms", "s", "m", "h", "timeout", "server5"])
def test_duration_units_remain_identifiers_without_number(source: str) -> None:
    assert Lexer(source).tokenize() == [
        Token(TokenType.IDENT, source, 1, 1),
        Token(TokenType.EOF, None, 1, len(source) + 1),
    ]


def test_whitespace_prevents_percentage_literal() -> None:
    with pytest.raises(LexerError) as error:
        Lexer("80 %").tokenize()

    assert error.value.character == "%"
    assert error.value.line == 1
    assert error.value.column == 4


def test_negative_sign_is_not_part_of_suffixed_literal() -> None:
    with pytest.raises(LexerError) as error:
        Lexer("-5s").tokenize()

    assert error.value.character == "-"
    assert error.value.line == 1
    assert error.value.column == 1


def test_range_compatibility_is_preserved() -> None:
    with pytest.raises(LexerError) as error:
        Lexer("1..1000").tokenize()

    assert error.value.character == "."
    assert error.value.line == 1
    assert error.value.column == 2
