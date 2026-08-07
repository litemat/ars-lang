import pytest

from ars.lexer import Lexer, LexerError
from ars.tokens import Token, TokenType


def test_basic_constant_identifier() -> None:
    assert Lexer("#timeout").tokenize() == [
        Token(TokenType.CONSTANT_IDENT, "timeout", 1, 1),
        Token(TokenType.EOF, None, 1, 9),
    ]


def test_constant_identifier_after_leading_whitespace() -> None:
    assert Lexer("   #timeout").tokenize() == [
        Token(TokenType.INDENT, None, 1, 1),
        Token(TokenType.CONSTANT_IDENT, "timeout", 1, 4),
        Token(TokenType.DEDENT, None, 1, 12),
        Token(TokenType.EOF, None, 1, 12),
    ]


@pytest.mark.parametrize(
    "source",
    ["#_private", "#default_timeout", "#_", "#node1", "#server123", "#http2", "#HTTP2"],
)
def test_constant_identifier_forms(source: str) -> None:
    assert Lexer(source).tokenize() == [
        Token(TokenType.CONSTANT_IDENT, source[1:], 1, 1),
        Token(TokenType.EOF, None, 1, len(source) + 1),
    ]


def test_multiple_constant_identifiers_preserve_positions() -> None:
    assert Lexer("#timeout #servers #host").tokenize() == [
        Token(TokenType.CONSTANT_IDENT, "timeout", 1, 1),
        Token(TokenType.CONSTANT_IDENT, "servers", 1, 10),
        Token(TokenType.CONSTANT_IDENT, "host", 1, 19),
        Token(TokenType.EOF, None, 1, 24),
    ]


def test_constant_identifiers_and_newline_preserve_positions() -> None:
    assert Lexer("#timeout\n  #servers").tokenize() == [
        Token(TokenType.CONSTANT_IDENT, "timeout", 1, 1),
        Token(TokenType.NEWLINE, "\n", 1, 9),
        Token(TokenType.INDENT, None, 2, 1),
        Token(TokenType.CONSTANT_IDENT, "servers", 2, 3),
        Token(TokenType.DEDENT, None, 2, 11),
        Token(TokenType.EOF, None, 2, 11),
    ]


def test_constant_and_normal_identifier_remain_distinct() -> None:
    assert Lexer("#timeout timeout").tokenize() == [
        Token(TokenType.CONSTANT_IDENT, "timeout", 1, 1),
        Token(TokenType.IDENT, "timeout", 1, 10),
        Token(TokenType.EOF, None, 1, 17),
    ]


def test_comment_after_constant_identifier_preserves_newline() -> None:
    assert Lexer("#timeout -- comment\n").tokenize() == [
        Token(TokenType.CONSTANT_IDENT, "timeout", 1, 1),
        Token(TokenType.NEWLINE, "\n", 1, 20),
        Token(TokenType.EOF, None, 2, 1),
    ]


def test_comment_without_whitespace_after_constant_identifier() -> None:
    assert Lexer("#timeout--comment").tokenize() == [
        Token(TokenType.CONSTANT_IDENT, "timeout", 1, 1),
        Token(TokenType.EOF, None, 1, 18),
    ]


def test_keyword_shaped_names_are_constant_identifiers() -> None:
    assert Lexer("#if #true #return").tokenize() == [
        Token(TokenType.CONSTANT_IDENT, "if", 1, 1),
        Token(TokenType.CONSTANT_IDENT, "true", 1, 5),
        Token(TokenType.CONSTANT_IDENT, "return", 1, 11),
        Token(TokenType.EOF, None, 1, 18),
    ]


@pytest.mark.parametrize("source", ["#", "#123", "# timeout", "#-", "#?"])
def test_invalid_constant_identifier_start_raises_lexer_error(source: str) -> None:
    with pytest.raises(LexerError) as error:
        Lexer(source).tokenize()

    assert error.value.character == "#"
    assert error.value.line == 1
    assert error.value.column == 1
