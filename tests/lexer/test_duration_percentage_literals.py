import pytest

from ars.lexer import Lexer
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
        Token(TokenType.INDENT, None, 2, 1),
        Token(TokenType.PERCENTAGE, "92.5%", 2, 3),
        Token(TokenType.DEDENT, None, 2, 8),
        Token(TokenType.EOF, None, 2, 8),
    ]


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            ".5s",
            [
                Token(TokenType.DOT, ".", 1, 1),
                Token(TokenType.DURATION, "5s", 1, 2),
                Token(TokenType.EOF, None, 1, 4),
            ],
        ),
        (
            "1.s",
            [
                Token(TokenType.NUMBER, 1, 1, 1),
                Token(TokenType.DOT, ".", 1, 2),
                Token(TokenType.IDENT, "s", 1, 3),
                Token(TokenType.EOF, None, 1, 4),
            ],
        ),
        (
            ".5%",
            [
                Token(TokenType.DOT, ".", 1, 1),
                Token(TokenType.PERCENTAGE, "5%", 1, 2),
                Token(TokenType.EOF, None, 1, 4),
            ],
        ),
    ],
)
def test_dot_adjacent_to_suffixed_literal_stays_a_separate_token(
    source: str, expected: list[Token]
) -> None:
    assert Lexer(source).tokenize() == expected


def test_trailing_dot_keeps_modulo_separate_from_number() -> None:
    assert Lexer("1.%").tokenize() == [
        Token(TokenType.NUMBER, 1, 1, 1),
        Token(TokenType.DOT, ".", 1, 2),
        Token(TokenType.MOD, "%", 1, 3),
        Token(TokenType.EOF, None, 1, 4),
    ]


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
    assert Lexer("80 %").tokenize() == [
        Token(TokenType.NUMBER, 80, 1, 1),
        Token(TokenType.MOD, "%", 1, 4),
        Token(TokenType.EOF, None, 1, 5),
    ]


def test_minus_is_not_part_of_suffixed_literal() -> None:
    assert Lexer("-5s").tokenize() == [
        Token(TokenType.MINUS, "-", 1, 1),
        Token(TokenType.DURATION, "5s", 1, 2),
        Token(TokenType.EOF, None, 1, 4),
    ]


def test_range_compatibility_is_preserved() -> None:
    assert Lexer("1..1000").tokenize() == [
        Token(TokenType.NUMBER, 1, 1, 1),
        Token(TokenType.RANGE, "..", 1, 2),
        Token(TokenType.NUMBER, 1000, 1, 4),
        Token(TokenType.EOF, None, 1, 8),
    ]
