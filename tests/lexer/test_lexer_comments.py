import pytest

from ars.lexer import Lexer, LexerError
from ars.tokens import Token, TokenType


def test_comment_with_newline_emits_only_newline_and_eof() -> None:
    assert Lexer("-- hello\n").tokenize() == [
        Token(TokenType.NEWLINE, "\n", 1, 9),
        Token(TokenType.EOF, None, 2, 1),
    ]


def test_comment_without_final_newline_emits_eof_at_end_of_source() -> None:
    assert Lexer("-- hello").tokenize() == [Token(TokenType.EOF, None, 1, 9)]


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "--\n",
            [
                Token(TokenType.NEWLINE, "\n", 1, 3),
                Token(TokenType.EOF, None, 2, 1),
            ],
        ),
        ("--", [Token(TokenType.EOF, None, 1, 3)]),
    ],
)
def test_empty_comment(source: str, expected: list[Token]) -> None:
    assert Lexer(source).tokenize() == expected


def test_comment_after_leading_whitespace_preserves_newline_position() -> None:
    assert Lexer("    -- hello\n").tokenize() == [
        Token(TokenType.NEWLINE, "\n", 1, 13),
        Token(TokenType.EOF, None, 2, 1),
    ]


def test_multiple_comments_preserve_newline_positions() -> None:
    assert Lexer("-- first\n-- second\n").tokenize() == [
        Token(TokenType.NEWLINE, "\n", 1, 9),
        Token(TokenType.NEWLINE, "\n", 2, 10),
        Token(TokenType.EOF, None, 3, 1),
    ]


@pytest.mark.parametrize(
    "source",
    [
        "-- func test() >= 20 ?? 1..100\n",
        "-- first -- second\n",
        "-- 123 + 456 ??? ...\n",
    ],
)
def test_comment_content_is_ignored(source: str) -> None:
    tokens = Lexer(source).tokenize()

    assert [token.type for token in tokens] == [TokenType.NEWLINE, TokenType.EOF]


def test_comment_followed_by_crlf_emits_one_newline() -> None:
    assert Lexer("-- comment\r\n").tokenize() == [
        Token(TokenType.NEWLINE, "\n", 1, 11),
        Token(TokenType.EOF, None, 2, 1),
    ]


def test_single_minus_remains_unsupported() -> None:
    with pytest.raises(LexerError) as error:
        Lexer("-").tokenize()

    assert error.value.character == "-"
    assert error.value.line == 1
    assert error.value.column == 1
