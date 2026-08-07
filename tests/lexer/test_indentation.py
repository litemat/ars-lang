import pytest

from ars.lexer import IndentationLexerError, Lexer, LexerError
from ars.tokens import Token, TokenType


def structural_types(source: str) -> list[TokenType]:
    return [
        token.type
        for token in Lexer(source).tokenize()
        if token.type in (TokenType.INDENT, TokenType.DEDENT)
    ]


def test_one_indentation_level_emits_indent_and_dedent_at_line_start() -> None:
    source = "if ready:\n    print('yes')\nprint('done')"

    assert Lexer(source).tokenize() == [
        Token(TokenType.IF, "if", 1, 1),
        Token(TokenType.IDENT, "ready", 1, 4),
        Token(TokenType.COLON, ":", 1, 9),
        Token(TokenType.NEWLINE, "\n", 1, 10),
        Token(TokenType.INDENT, None, 2, 1),
        Token(TokenType.IDENT, "print", 2, 5),
        Token(TokenType.LPAREN, "(", 2, 10),
        Token(TokenType.STRING, "yes", 2, 11),
        Token(TokenType.RPAREN, ")", 2, 16),
        Token(TokenType.NEWLINE, "\n", 2, 17),
        Token(TokenType.DEDENT, None, 3, 1),
        Token(TokenType.IDENT, "print", 3, 1),
        Token(TokenType.LPAREN, "(", 3, 6),
        Token(TokenType.STRING, "done", 3, 7),
        Token(TokenType.RPAREN, ")", 3, 13),
        Token(TokenType.EOF, None, 3, 14),
    ]


def test_nested_indentation_emits_each_transition_in_order() -> None:
    source = (
        "if a:\n"
        "    if b:\n"
        "        print('x')\n"
        "    print('y')\n"
        "print('z')"
    )
    tokens = Lexer(source).tokenize()

    assert structural_types(source) == [
        TokenType.INDENT,
        TokenType.INDENT,
        TokenType.DEDENT,
        TokenType.DEDENT,
    ]
    assert [
        (token.type, token.line, token.column)
        for token in tokens
        if token.type in (TokenType.INDENT, TokenType.DEDENT)
    ] == [
        (TokenType.INDENT, 2, 1),
        (TokenType.INDENT, 3, 1),
        (TokenType.DEDENT, 4, 1),
        (TokenType.DEDENT, 5, 1),
    ]


def test_multiple_dedents_are_emitted_before_next_significant_token() -> None:
    source = (
        "if a:\n"
        "    if b:\n"
        "        if c:\n"
        "            print('x')\n"
        "print('done')"
    )
    tokens = Lexer(source).tokenize()
    print_index = next(
        index
        for index, token in enumerate(tokens)
        if token == Token(TokenType.IDENT, "print", 5, 1)
    )

    assert tokens[print_index - 3 : print_index] == [
        Token(TokenType.DEDENT, None, 5, 1),
        Token(TokenType.DEDENT, None, 5, 1),
        Token(TokenType.DEDENT, None, 5, 1),
    ]


@pytest.mark.parametrize("width", [1, 2, 6])
def test_indentation_width_is_relative_not_fixed(width: int) -> None:
    spaces = " " * width
    source = f"if ready:\n{spaces}print('yes')\nprint('done')"

    assert structural_types(source) == [TokenType.INDENT, TokenType.DEDENT]


def test_unmatched_dedent_reports_actual_and_active_widths() -> None:
    source = (
        "if a:\n"
        "    if b:\n"
        "        print('x')\n"
        "  print('y')"
    )

    with pytest.raises(IndentationLexerError) as error:
        Lexer(source).tokenize()

    assert isinstance(error.value, LexerError)
    assert error.value.character is None
    assert error.value.line == 4
    assert error.value.column == 1
    assert error.value.actual_width == 2
    assert error.value.expected_levels == (0, 4, 8)
    assert str(error.value) == (
        "Unmatched indentation width 2 at line 4, column 1; "
        "expected one of (0, 4, 8)"
    )


@pytest.mark.parametrize("blank_lines", [1, 3])
def test_blank_lines_do_not_change_indentation_stack(blank_lines: int) -> None:
    source = (
        "if ready:\n"
        "    print('a')\n"
        + "\n" * blank_lines
        + "    print('b')\n"
        "print('done')"
    )

    assert structural_types(source) == [TokenType.INDENT, TokenType.DEDENT]
    assert sum(
        token.type is TokenType.NEWLINE for token in Lexer(source).tokenize()
    ) == blank_lines + 3


def test_deeply_indented_comment_only_line_does_not_create_indent() -> None:
    source = (
        "if ready:\n"
        "    print('a')\n"
        "        -- comment only\n"
        "    print('b')\n"
        "print('done')"
    )

    assert structural_types(source) == [TokenType.INDENT, TokenType.DEDENT]


def test_lower_indented_comment_does_not_close_block() -> None:
    source = (
        "if ready:\n"
        "    print('a')\n"
        "-- comment only\n"
        "    print('b')\n"
        "print('done')"
    )
    tokens = Lexer(source).tokenize()

    assert structural_types(source) == [TokenType.INDENT, TokenType.DEDENT]
    assert [
        token for token in tokens if token.type is TokenType.DEDENT
    ] == [Token(TokenType.DEDENT, None, 5, 1)]


def test_comment_at_eof_does_not_prevent_final_dedent() -> None:
    source = "if ready:\n    print('a')\n    -- final comment"
    tokens = Lexer(source).tokenize()

    assert tokens[-2:] == [
        Token(TokenType.DEDENT, None, 3, 21),
        Token(TokenType.EOF, None, 3, 21),
    ]


@pytest.mark.parametrize(
    ("suffix", "line", "column"),
    [("", 2, 17), ("\n", 3, 1), ("\n\n", 4, 1)],
)
def test_eof_closes_indentation_with_or_without_trailing_newlines(
    suffix: str, line: int, column: int
) -> None:
    source = "if ready:\n    print('yes')" + suffix
    tokens = Lexer(source).tokenize()

    assert tokens[-2:] == [
        Token(TokenType.DEDENT, None, line, column),
        Token(TokenType.EOF, None, line, column),
    ]


def test_crlf_indentation_matches_lf_semantics() -> None:
    source = "if ready:\r\n    print('yes')\r\nprint('done')"
    tokens = Lexer(source).tokenize()

    assert structural_types(source) == [TokenType.INDENT, TokenType.DEDENT]
    assert [
        token for token in tokens if token.type is TokenType.NEWLINE
    ] == [
        Token(TokenType.NEWLINE, "\n", 1, 10),
        Token(TokenType.NEWLINE, "\n", 2, 17),
    ]


@pytest.mark.parametrize(
    ("source", "column"),
    [("\tprint('x')", 1), ("  \tprint('x')", 3)],
)
def test_tab_in_significant_indentation_prefix_is_rejected(
    source: str, column: int
) -> None:
    with pytest.raises(IndentationLexerError) as error:
        Lexer(source).tokenize()

    assert error.value.character == "\t"
    assert error.value.line == 1
    assert error.value.column == column
    assert error.value.actual_width is None
    assert error.value.expected_levels == (0,)


def test_tab_on_comment_only_line_is_not_block_indentation() -> None:
    assert Lexer("\t-- comment\n").tokenize() == [
        Token(TokenType.NEWLINE, "\n", 1, 12),
        Token(TokenType.EOF, None, 2, 1),
    ]


def test_tab_after_content_retains_horizontal_whitespace_behavior() -> None:
    assert Lexer("value\t=\t10").tokenize() == [
        Token(TokenType.IDENT, "value", 1, 1),
        Token(TokenType.EQ, "=", 1, 7),
        Token(TokenType.NUMBER, 10, 1, 9),
        Token(TokenType.EOF, None, 1, 11),
    ]


def test_first_significant_line_may_begin_indented() -> None:
    assert Lexer("    print('hello')").tokenize() == [
        Token(TokenType.INDENT, None, 1, 1),
        Token(TokenType.IDENT, "print", 1, 5),
        Token(TokenType.LPAREN, "(", 1, 10),
        Token(TokenType.STRING, "hello", 1, 11),
        Token(TokenType.RPAREN, ")", 1, 18),
        Token(TokenType.DEDENT, None, 1, 19),
        Token(TokenType.EOF, None, 1, 19),
    ]


@pytest.mark.parametrize(
    ("source", "newline_count"),
    [
        ("ports: [\n    22,\n    80,\n    443\n]", 4),
        ("print(\n    'one',\n    'two'\n)", 3),
        ("data: {\n    'one',\n    'two'\n}", 3),
    ],
)
def test_grouping_suppresses_indent_and_dedent(
    source: str, newline_count: int
) -> None:
    tokens = Lexer(source).tokenize()

    assert structural_types(source) == []
    assert sum(
        token.type is TokenType.NEWLINE for token in tokens
    ) == newline_count


def test_real_block_after_multiline_grouping_still_indents() -> None:
    source = (
        "ports: [\n"
        "    22,\n"
        "    80\n"
        "]\n"
        "\n"
        "if ready:\n"
        "    print('yes')"
    )

    assert structural_types(source) == [TokenType.INDENT, TokenType.DEDENT]


def test_nested_grouping_suppresses_indentation_at_every_depth() -> None:
    source = "data: [\n    {\n        'x'\n    }\n]"

    assert structural_types(source) == []


@pytest.mark.parametrize(
    "source",
    [
        '"([{"\n    next',
        "-- ([{ comment\n    next",
    ],
)
def test_group_symbols_inside_string_or_comment_do_not_change_depth(
    source: str,
) -> None:
    assert structural_types(source) == [TokenType.INDENT, TokenType.DEDENT]


@pytest.mark.parametrize(
    "source",
    [
        '[\n    ")]}"\n    1\n]',
        "[\n    -- )]} comment\n    1\n]",
    ],
)
def test_group_closers_inside_string_or_comment_do_not_end_grouping(
    source: str,
) -> None:
    assert structural_types(source) == []


def test_indentation_resumes_after_grouping_closes() -> None:
    source = "[\n  1\n]\n  value"
    tokens = Lexer(source).tokenize()

    assert [
        token
        for token in tokens
        if token.type in (TokenType.INDENT, TokenType.DEDENT)
    ] == [
        Token(TokenType.INDENT, None, 4, 1),
        Token(TokenType.DEDENT, None, 4, 8),
    ]


def test_unmatched_grouping_delimiter_remains_lexically_valid() -> None:
    assert Lexer("(").tokenize() == [
        Token(TokenType.LPAREN, "(", 1, 1),
        Token(TokenType.EOF, None, 1, 2),
    ]


def test_colon_is_not_required_before_indent() -> None:
    source = "foo\n  bar\nbaz"

    assert structural_types(source) == [TokenType.INDENT, TokenType.DEDENT]


def test_colon_does_not_force_indent() -> None:
    source = "if ready:\nprint('x')"

    assert structural_types(source) == []


def test_blank_and_comment_only_input_does_not_create_indentation() -> None:
    source = "    \n        -- comment\n  \n"

    assert structural_types(source) == []


def test_existing_operators_and_literals_remain_unchanged() -> None:
    source = "1..1000 92.5% value ?? null status >= 500 'hello\\nworld'"
    tokens = Lexer(source).tokenize()

    assert [token.type for token in tokens] == [
        TokenType.NUMBER,
        TokenType.RANGE,
        TokenType.NUMBER,
        TokenType.PERCENTAGE,
        TokenType.IDENT,
        TokenType.NULL_COALESCE,
        TokenType.NULL,
        TokenType.IDENT,
        TokenType.GTE,
        TokenType.NUMBER,
        TokenType.STRING,
        TokenType.EOF,
    ]
    assert tokens[-2].value == "hello\nworld"
