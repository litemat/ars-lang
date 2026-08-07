import pytest

from ars.lexer import IndentationLexerError, Lexer
from ars.tokens import Token, TokenType


BASIC_PROGRAM = (
    "#limit: 10\n"
    "\n"
    "func double(value):\n"
    "    return value * 2\n"
    "\n"
    "number: 5\n"
    "result: double(number)\n"
    "\n"
    "if result = limit:\n"
    '    print("match")\n'
    "else:\n"
    "    print('different')\n"
)

INFRASTRUCTURE_PROGRAM = (
    "#timeout: 3s\n"
    "\n"
    "host: 'api.example.com'\n"
    "ports: [22, 80, 443]\n"
    "usage: 92.5%\n"
    "\n"
    "if usage >= 90%:\n"
    '    status: "critical"\n'
    "else:\n"
    '    status: "healthy"\n'
    "\n"
    "selected: null ?? status\n"
)

RANGE_PROGRAM = (
    "for port in 1..10:\n"
    "    print(port)\n"
    "\n"
    "for port in 2..20 by 2:\n"
    "    print(port)\n"
)

COMMENTS_PROGRAM = (
    "-- configuration\n"
    "\n"
    "#timeout: 5s\n"
    "\n"
    "if true:\n"
    "    -- comment inside block\n"
    "    value: 10\n"
    "\n"
    "    -- another comment\n"
    "    value: value + 1\n"
    "\n"
    "-- final comment\n"
)

GROUPING_PROGRAM = (
    "ports: [\n"
    "    22,\n"
    "    80,\n"
    "    443\n"
    "]\n"
    "\n"
    "print(\n"
    '    "ports",\n'
    "    ports\n"
    ")\n"
    "\n"
    "if true:\n"
    '    print("ready")\n'
)

STRINGS_PROGRAM = (
    'a: "-- not a comment"\n'
    'b: "1..1000"\n'
    'c: "value >= 90%"\n'
    'd: "#constant"\n'
    'e: "[1, 2, 3]"\n'
    'f: "hello\\nworld"\n'
)

LONGEST_MATCH_PROGRAM = (
    "a: 1..100\n"
    "b: value >= 10\n"
    "c: value <= 20\n"
    "d: value != 15\n"
    "e: value ?? null\n"
    "f: 80 % 3\n"
    "g: 80%\n"
    "-- - .. >= <= != ?? %\n"
)

INTEGRATION_PROGRAMS = (
    pytest.param(BASIC_PROGRAM, id="basic"),
    pytest.param(INFRASTRUCTURE_PROGRAM, id="infrastructure"),
    pytest.param(RANGE_PROGRAM, id="ranges"),
    pytest.param(COMMENTS_PROGRAM, id="comments"),
    pytest.param(GROUPING_PROGRAM, id="grouping"),
    pytest.param(STRINGS_PROGRAM, id="strings"),
    pytest.param(LONGEST_MATCH_PROGRAM, id="longest-match"),
)


def token_types(tokens: list[Token]) -> list[TokenType]:
    return [token.type for token in tokens]


def token_pairs(tokens: list[Token]) -> list[tuple[TokenType, object]]:
    return [(token.type, token.value) for token in tokens]


def assert_contiguous_pairs(
    tokens: list[Token], expected: list[tuple[TokenType, object]]
) -> None:
    pairs = token_pairs(tokens)
    assert any(
        pairs[index : index + len(expected)] == expected
        for index in range(len(pairs) - len(expected) + 1)
    )


def test_basic_program_preserves_statement_and_block_structure() -> None:
    tokens = Lexer(BASIC_PROGRAM).tokenize()

    assert token_pairs(tokens[:5]) == [
        (TokenType.CONSTANT_IDENT, "limit"),
        (TokenType.COLON, ":"),
        (TokenType.NUMBER, 10),
        (TokenType.NEWLINE, "\n"),
        (TokenType.NEWLINE, "\n"),
    ]
    assert_contiguous_pairs(
        tokens,
        [
            (TokenType.FUNC, "func"),
            (TokenType.IDENT, "double"),
            (TokenType.LPAREN, "("),
            (TokenType.IDENT, "value"),
            (TokenType.RPAREN, ")"),
            (TokenType.COLON, ":"),
            (TokenType.NEWLINE, "\n"),
            (TokenType.INDENT, None),
            (TokenType.RETURN, "return"),
            (TokenType.IDENT, "value"),
            (TokenType.STAR, "*"),
            (TokenType.NUMBER, 2),
            (TokenType.NEWLINE, "\n"),
        ],
    )
    assert_contiguous_pairs(
        tokens,
        [
            (TokenType.IF, "if"),
            (TokenType.IDENT, "result"),
            (TokenType.EQ, "="),
            (TokenType.IDENT, "limit"),
            (TokenType.COLON, ":"),
        ],
    )
    assert [
        token.type
        for token in tokens
        if token.type in (TokenType.INDENT, TokenType.DEDENT)
    ] == [
        TokenType.INDENT,
        TokenType.DEDENT,
        TokenType.INDENT,
        TokenType.DEDENT,
        TokenType.INDENT,
        TokenType.DEDENT,
    ]
    assert Token(TokenType.NUMBER, 5, 6, 9) in tokens


def test_infrastructure_program_combines_domain_literals_and_operators() -> None:
    tokens = Lexer(INFRASTRUCTURE_PROGRAM).tokenize()

    assert_contiguous_pairs(
        tokens,
        [
            (TokenType.CONSTANT_IDENT, "timeout"),
            (TokenType.COLON, ":"),
            (TokenType.DURATION, "3s"),
        ],
    )
    assert_contiguous_pairs(
        tokens,
        [
            (TokenType.IDENT, "ports"),
            (TokenType.COLON, ":"),
            (TokenType.LBRACKET, "["),
            (TokenType.NUMBER, 22),
            (TokenType.COMMA, ","),
            (TokenType.NUMBER, 80),
            (TokenType.COMMA, ","),
            (TokenType.NUMBER, 443),
            (TokenType.RBRACKET, "]"),
        ],
    )
    assert_contiguous_pairs(
        tokens,
        [
            (TokenType.IF, "if"),
            (TokenType.IDENT, "usage"),
            (TokenType.GTE, ">="),
            (TokenType.PERCENTAGE, "90%"),
            (TokenType.COLON, ":"),
        ],
    )
    assert_contiguous_pairs(
        tokens,
        [
            (TokenType.IDENT, "selected"),
            (TokenType.COLON, ":"),
            (TokenType.NULL, None),
            (TokenType.NULL_COALESCE, "??"),
            (TokenType.IDENT, "status"),
        ],
    )
    assert [
        token.value for token in tokens if token.type is TokenType.STRING
    ] == ["api.example.com", "critical", "healthy"]
    assert token_types(tokens).count(TokenType.INDENT) == 2
    assert token_types(tokens).count(TokenType.DEDENT) == 2


def test_range_program_combines_ranges_steps_and_loop_blocks() -> None:
    tokens = Lexer(RANGE_PROGRAM).tokenize()
    types = token_types(tokens)

    assert types.count(TokenType.FOR) == 2
    assert types.count(TokenType.IN) == 2
    assert types.count(TokenType.RANGE) == 2
    assert types.count(TokenType.BY) == 1
    assert types.count(TokenType.INDENT) == 2
    assert types.count(TokenType.DEDENT) == 2
    assert_contiguous_pairs(
        tokens,
        [
            (TokenType.NUMBER, 2),
            (TokenType.RANGE, ".."),
            (TokenType.NUMBER, 20),
            (TokenType.BY, "by"),
            (TokenType.NUMBER, 2),
            (TokenType.COLON, ":"),
        ],
    )


def test_comments_and_blank_lines_leave_one_real_block() -> None:
    tokens = Lexer(COMMENTS_PROGRAM).tokenize()
    types = token_types(tokens)

    assert types.count(TokenType.MINUS) == 0
    assert types.count(TokenType.INDENT) == 1
    assert types.count(TokenType.DEDENT) == 1
    assert types.count(TokenType.NEWLINE) == COMMENTS_PROGRAM.count("\n")
    assert tokens[-2:] == [
        Token(TokenType.DEDENT, None, 13, 1),
        Token(TokenType.EOF, None, 13, 1),
    ]


def test_grouping_suppresses_only_group_internal_indentation() -> None:
    tokens = Lexer(GROUPING_PROGRAM).tokenize()

    assert [
        token
        for token in tokens
        if token.type in (TokenType.INDENT, TokenType.DEDENT)
    ] == [
        Token(TokenType.INDENT, None, 13, 1),
        Token(TokenType.DEDENT, None, 14, 1),
    ]
    assert token_types(tokens).count(TokenType.NEWLINE) == GROUPING_PROGRAM.count(
        "\n"
    )


def test_grouping_suppression_does_not_disable_leading_tab_error() -> None:
    source = "ports: [\n\t22\n]"

    with pytest.raises(IndentationLexerError) as error:
        Lexer(source).tokenize()

    assert error.value.character == "\t"
    assert error.value.line == 2
    assert error.value.column == 1


def test_strings_isolate_source_like_contents_from_other_scanners() -> None:
    tokens = Lexer(STRINGS_PROGRAM).tokenize()

    assert token_types(tokens) == [
        token_type
        for _ in range(6)
        for token_type in (
            TokenType.IDENT,
            TokenType.COLON,
            TokenType.STRING,
            TokenType.NEWLINE,
        )
    ] + [TokenType.EOF]
    assert [
        token.value for token in tokens if token.type is TokenType.STRING
    ] == [
        "-- not a comment",
        "1..1000",
        "value >= 90%",
        "#constant",
        "[1, 2, 3]",
        "hello\nworld",
    ]
    assert token_types(tokens).count(TokenType.NEWLINE) == STRINGS_PROGRAM.count(
        "\n"
    )


def test_longest_match_rules_remain_distinct_in_one_program() -> None:
    tokens = Lexer(LONGEST_MATCH_PROGRAM).tokenize()
    operator_types = {
        TokenType.RANGE,
        TokenType.GTE,
        TokenType.LTE,
        TokenType.NE,
        TokenType.NULL_COALESCE,
        TokenType.MOD,
        TokenType.PERCENTAGE,
    }

    assert [
        (token.type, token.value)
        for token in tokens
        if token.type in operator_types
    ] == [
        (TokenType.RANGE, ".."),
        (TokenType.GTE, ">="),
        (TokenType.LTE, "<="),
        (TokenType.NE, "!="),
        (TokenType.NULL_COALESCE, "??"),
        (TokenType.MOD, "%"),
        (TokenType.PERCENTAGE, "80%"),
    ]
    assert Token(TokenType.RANGE, "..", 1, 5) in tokens
    assert Token(TokenType.GTE, ">=", 2, 10) in tokens
    assert Token(TokenType.NULL_COALESCE, "??", 5, 10) in tokens


@pytest.mark.parametrize("source", INTEGRATION_PROGRAMS)
def test_successful_programs_close_structure_and_end_with_one_eof(
    source: str,
) -> None:
    tokens = Lexer(source).tokenize()
    types = token_types(tokens)

    assert types.count(TokenType.EOF) == 1
    assert tokens[-1].type is TokenType.EOF
    assert types.count(TokenType.INDENT) == types.count(TokenType.DEDENT)


def test_representative_positions_use_physical_source_coordinates() -> None:
    source = (
        "if true:\n"
        "    if false:\n"
        '        value: "a\\nb" ?? null\n'
        "    other: 1\n"
        "next: 2"
    )
    tokens = Lexer(source).tokenize()

    assert tokens[0] == Token(TokenType.IF, "if", 1, 1)
    assert [
        token
        for token in tokens
        if token.type in (TokenType.INDENT, TokenType.DEDENT)
    ] == [
        Token(TokenType.INDENT, None, 2, 1),
        Token(TokenType.INDENT, None, 3, 1),
        Token(TokenType.DEDENT, None, 4, 1),
        Token(TokenType.DEDENT, None, 5, 1),
    ]
    assert Token(TokenType.STRING, "a\nb", 3, 16) in tokens
    assert Token(TokenType.NULL_COALESCE, "??", 3, 23) in tokens
    assert Token(TokenType.IDENT, "other", 4, 5) in tokens
    assert Token(TokenType.IDENT, "next", 5, 1) in tokens


def test_crlf_full_program_matches_lf_tokens_and_positions() -> None:
    lf_tokens = Lexer(INFRASTRUCTURE_PROGRAM).tokenize()
    crlf_source = INFRASTRUCTURE_PROGRAM.replace("\n", "\r\n")
    crlf_tokens = Lexer(crlf_source).tokenize()

    assert crlf_tokens == lf_tokens
    assert token_types(crlf_tokens).count(TokenType.NEWLINE) == (
        INFRASTRUCTURE_PROGRAM.count("\n")
    )


def test_new_lexer_instances_are_deterministic() -> None:
    assert Lexer(BASIC_PROGRAM).tokenize() == Lexer(BASIC_PROGRAM).tokenize()


def test_lexer_instances_do_not_share_cursor_indent_or_group_state() -> None:
    complex_lexer = Lexer("if true:\n    values: [\n        1\n    ]")
    plain_lexer = Lexer("value")

    complex_tokens = complex_lexer.tokenize()
    plain_tokens = plain_lexer.tokenize()

    assert token_types(complex_tokens).count(TokenType.INDENT) == 1
    assert token_types(complex_tokens).count(TokenType.DEDENT) == 1
    assert plain_tokens == [
        Token(TokenType.IDENT, "value", 1, 1),
        Token(TokenType.EOF, None, 1, 6),
    ]


@pytest.mark.parametrize(
    ("source", "expected_types"),
    [
        (
            "1 + * 2",
            [
                TokenType.NUMBER,
                TokenType.PLUS,
                TokenType.STAR,
                TokenType.NUMBER,
                TokenType.EOF,
            ],
        ),
        ("if:", [TokenType.IF, TokenType.COLON, TokenType.EOF]),
    ],
)
def test_lexer_does_not_perform_parser_validation(
    source: str, expected_types: list[TokenType]
) -> None:
    assert token_types(Lexer(source).tokenize()) == expected_types
