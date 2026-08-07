import pytest

from ars.lexer import Lexer, LexerError
from ars.tokens import Token, TokenType


def test_empty_source_emits_eof() -> None:
    assert Lexer("").tokenize() == [Token(TokenType.EOF, None, 1, 1)]


def test_one_newline_emits_newline_and_eof_with_positions() -> None:
    assert Lexer("\n").tokenize() == [
        Token(TokenType.NEWLINE, "\n", 1, 1),
        Token(TokenType.EOF, None, 2, 1),
    ]


def test_multiple_newlines_are_not_collapsed() -> None:
    assert Lexer("\n\n\n").tokenize() == [
        Token(TokenType.NEWLINE, "\n", 1, 1),
        Token(TokenType.NEWLINE, "\n", 2, 1),
        Token(TokenType.NEWLINE, "\n", 3, 1),
        Token(TokenType.EOF, None, 4, 1),
    ]


def test_horizontal_whitespace_is_skipped() -> None:
    assert Lexer("    \t   ").tokenize() == [Token(TokenType.EOF, None, 1, 9)]


def test_whitespace_around_newline_updates_positions() -> None:
    assert Lexer("   \n    ").tokenize() == [
        Token(TokenType.NEWLINE, "\n", 1, 4),
        Token(TokenType.EOF, None, 2, 5),
    ]


def test_crlf_emits_one_normalized_newline() -> None:
    assert Lexer("\r\n").tokenize() == [
        Token(TokenType.NEWLINE, "\n", 1, 1),
        Token(TokenType.EOF, None, 2, 1),
    ]


def test_mixed_line_endings_and_tabs_retain_positions() -> None:
    assert Lexer(" \r\n\t\n").tokenize() == [
        Token(TokenType.NEWLINE, "\n", 1, 2),
        Token(TokenType.NEWLINE, "\n", 2, 2),
        Token(TokenType.EOF, None, 3, 1),
    ]


def test_unsupported_character_raises_lexer_error_at_its_position() -> None:
    with pytest.raises(LexerError) as error:
        Lexer(" \n x").tokenize()

    assert error.value.character == "x"
    assert error.value.line == 2
    assert error.value.column == 2
    assert str(error.value) == "Unsupported character 'x' at line 2, column 2"


def test_bare_carriage_return_is_not_silently_skipped() -> None:
    with pytest.raises(LexerError) as error:
        Lexer("\r").tokenize()

    assert error.value.character == "\r"
    assert error.value.line == 1
    assert error.value.column == 1
