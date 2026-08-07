import pytest

from ars.lexer import Lexer
from ars.tokens import Token, TokenType


def test_zero_is_an_integer_number() -> None:
    tokens = Lexer("0").tokenize()

    assert tokens == [
        Token(TokenType.NUMBER, 0, 1, 1),
        Token(TokenType.EOF, None, 1, 2),
    ]
    assert type(tokens[0].value) is int


@pytest.mark.parametrize(("source", "value"), [("1", 1), ("443", 443), ("1000", 1000), ("65535", 65535)])
def test_positive_integers_have_integer_values(source: str, value: int) -> None:
    tokens = Lexer(source).tokenize()

    assert tokens[0] == Token(TokenType.NUMBER, value, 1, 1)
    assert type(tokens[0].value) is int
    assert tokens[1] == Token(TokenType.EOF, None, 1, len(source) + 1)


@pytest.mark.parametrize(("source", "value"), [("3.14", 3.14), ("0.5", 0.5), ("92.5", 92.5), ("100.001", 100.001)])
def test_decimal_literals_have_float_values(source: str, value: float) -> None:
    tokens = Lexer(source).tokenize()

    assert tokens[0] == Token(TokenType.NUMBER, value, 1, 1)
    assert type(tokens[0].value) is float
    assert tokens[1] == Token(TokenType.EOF, None, 1, len(source) + 1)


def test_multiple_numeric_literals_preserve_types_and_positions() -> None:
    tokens = Lexer("1 443 3.14 0.5").tokenize()

    assert tokens == [
        Token(TokenType.NUMBER, 1, 1, 1),
        Token(TokenType.NUMBER, 443, 1, 3),
        Token(TokenType.NUMBER, 3.14, 1, 7),
        Token(TokenType.NUMBER, 0.5, 1, 12),
        Token(TokenType.EOF, None, 1, 15),
    ]
    assert [type(token.value) for token in tokens[:-1]] == [int, int, float, float]


def test_numbers_and_newlines_preserve_positions() -> None:
    assert Lexer("10\n20\n3.5").tokenize() == [
        Token(TokenType.NUMBER, 10, 1, 1),
        Token(TokenType.NEWLINE, "\n", 1, 3),
        Token(TokenType.NUMBER, 20, 2, 1),
        Token(TokenType.NEWLINE, "\n", 2, 3),
        Token(TokenType.NUMBER, 3.5, 3, 1),
        Token(TokenType.EOF, None, 3, 4),
    ]


def test_number_after_leading_whitespace() -> None:
    assert Lexer("   443").tokenize() == [
        Token(TokenType.INDENT, None, 1, 1),
        Token(TokenType.NUMBER, 443, 1, 4),
        Token(TokenType.DEDENT, None, 1, 7),
        Token(TokenType.EOF, None, 1, 7),
    ]


def test_number_followed_by_comment_preserves_newline() -> None:
    assert Lexer("443 -- HTTPS\n").tokenize() == [
        Token(TokenType.NUMBER, 443, 1, 1),
        Token(TokenType.NEWLINE, "\n", 1, 13),
        Token(TokenType.EOF, None, 2, 1),
    ]


def test_decimal_followed_by_comment_without_whitespace() -> None:
    assert Lexer("3.14--comment").tokenize() == [
        Token(TokenType.NUMBER, 3.14, 1, 1),
        Token(TokenType.EOF, None, 1, 14),
    ]


def test_integer_and_float_values_remain_distinct() -> None:
    tokens = Lexer("1 1.0").tokenize()

    assert tokens[:2] == [
        Token(TokenType.NUMBER, 1, 1, 1),
        Token(TokenType.NUMBER, 1.0, 1, 3),
    ]
    assert type(tokens[0].value) is int
    assert type(tokens[1].value) is float


def test_leading_zeroes_are_accepted_without_extra_semantics() -> None:
    tokens = Lexer("00 01 0005 00.5").tokenize()

    assert [token.value for token in tokens[:-1]] == [0, 1, 5, 0.5]
    assert [type(token.value) for token in tokens[:-1]] == [int, int, int, float]


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            ".5",
            [
                Token(TokenType.DOT, ".", 1, 1),
                Token(TokenType.NUMBER, 5, 1, 2),
                Token(TokenType.EOF, None, 1, 3),
            ],
        ),
        (
            "1.",
            [
                Token(TokenType.NUMBER, 1, 1, 1),
                Token(TokenType.DOT, ".", 1, 2),
                Token(TokenType.EOF, None, 1, 3),
            ],
        ),
        (
            "1..1000",
            [
                Token(TokenType.NUMBER, 1, 1, 1),
                Token(TokenType.RANGE, "..", 1, 2),
                Token(TokenType.NUMBER, 1000, 1, 4),
                Token(TokenType.EOF, None, 1, 8),
            ],
        ),
        (
            "1.2.3",
            [
                Token(TokenType.NUMBER, 1.2, 1, 1),
                Token(TokenType.DOT, ".", 1, 4),
                Token(TokenType.NUMBER, 3, 1, 5),
                Token(TokenType.EOF, None, 1, 6),
            ],
        ),
    ],
)
def test_dot_adjacent_to_digits_does_not_change_numeric_rules(
    source: str, expected: list[Token]
) -> None:
    assert Lexer(source).tokenize() == expected


def test_minus_remains_separate_from_number() -> None:
    assert Lexer("-10").tokenize() == [
        Token(TokenType.MINUS, "-", 1, 1),
        Token(TokenType.NUMBER, 10, 1, 2),
        Token(TokenType.EOF, None, 1, 4),
    ]


def test_digits_inside_identifier_remain_identifier_content() -> None:
    assert Lexer("node123").tokenize() == [
        Token(TokenType.IDENT, "node123", 1, 1),
        Token(TokenType.EOF, None, 1, 8),
    ]
