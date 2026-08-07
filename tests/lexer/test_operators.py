import pytest

from ars.lexer import Lexer, LexerError
from ars.tokens import Token, TokenType


def test_single_character_arithmetic_operators_preserve_values_and_positions() -> None:
    assert Lexer("+ - * / %").tokenize() == [
        Token(TokenType.PLUS, "+", 1, 1),
        Token(TokenType.MINUS, "-", 1, 3),
        Token(TokenType.STAR, "*", 1, 5),
        Token(TokenType.SLASH, "/", 1, 7),
        Token(TokenType.MOD, "%", 1, 9),
        Token(TokenType.EOF, None, 1, 10),
    ]


def test_comparison_operators_use_longest_match() -> None:
    assert Lexer("= != < <= > >=").tokenize() == [
        Token(TokenType.EQ, "=", 1, 1),
        Token(TokenType.NE, "!=", 1, 3),
        Token(TokenType.LT, "<", 1, 6),
        Token(TokenType.LTE, "<=", 1, 8),
        Token(TokenType.GT, ">", 1, 11),
        Token(TokenType.GTE, ">=", 1, 13),
        Token(TokenType.EOF, None, 1, 15),
    ]


def test_double_equals_is_two_ars_equality_tokens() -> None:
    assert Lexer("==").tokenize() == [
        Token(TokenType.EQ, "=", 1, 1),
        Token(TokenType.EQ, "=", 1, 2),
        Token(TokenType.EOF, None, 1, 3),
    ]


def test_range_replaces_temporary_dot_dot_tokens() -> None:
    tokens = Lexer("1..1000").tokenize()

    assert tokens == [
        Token(TokenType.NUMBER, 1, 1, 1),
        Token(TokenType.RANGE, "..", 1, 2),
        Token(TokenType.NUMBER, 1000, 1, 4),
        Token(TokenType.EOF, None, 1, 8),
    ]
    assert type(tokens[0].value) is int


def test_stepped_range_is_only_tokenized() -> None:
    assert Lexer("2..1000 by 2").tokenize() == [
        Token(TokenType.NUMBER, 2, 1, 1),
        Token(TokenType.RANGE, "..", 1, 2),
        Token(TokenType.NUMBER, 1000, 1, 4),
        Token(TokenType.BY, "by", 1, 9),
        Token(TokenType.NUMBER, 2, 1, 12),
        Token(TokenType.EOF, None, 1, 13),
    ]


def test_decimal_and_range_remain_distinct() -> None:
    tokens = Lexer("1.5 1..5").tokenize()

    assert tokens == [
        Token(TokenType.NUMBER, 1.5, 1, 1),
        Token(TokenType.NUMBER, 1, 1, 5),
        Token(TokenType.RANGE, "..", 1, 6),
        Token(TokenType.NUMBER, 5, 1, 8),
        Token(TokenType.EOF, None, 1, 9),
    ]
    assert type(tokens[0].value) is float
    assert type(tokens[1].value) is int


def test_dot_and_range_remain_distinct() -> None:
    assert Lexer("response.data 1..5").tokenize() == [
        Token(TokenType.IDENT, "response", 1, 1),
        Token(TokenType.DOT, ".", 1, 9),
        Token(TokenType.IDENT, "data", 1, 10),
        Token(TokenType.NUMBER, 1, 1, 15),
        Token(TokenType.RANGE, "..", 1, 16),
        Token(TokenType.NUMBER, 5, 1, 18),
        Token(TokenType.EOF, None, 1, 19),
    ]


def test_null_coalescing_uses_one_token() -> None:
    assert Lexer("value ?? fallback").tokenize() == [
        Token(TokenType.IDENT, "value", 1, 1),
        Token(TokenType.NULL_COALESCE, "??", 1, 7),
        Token(TokenType.IDENT, "fallback", 1, 10),
        Token(TokenType.EOF, None, 1, 18),
    ]


@pytest.mark.parametrize("source", ["!", "?"])
def test_bare_multi_character_operator_prefix_is_unsupported(source: str) -> None:
    with pytest.raises(LexerError) as error:
        Lexer(source).tokenize()

    assert error.value.character == source
    assert error.value.line == 1
    assert error.value.column == 1


def test_comment_opener_has_priority_over_minus() -> None:
    assert Lexer("-- comment\n- 1").tokenize() == [
        Token(TokenType.NEWLINE, "\n", 1, 11),
        Token(TokenType.MINUS, "-", 2, 1),
        Token(TokenType.NUMBER, 1, 2, 3),
        Token(TokenType.EOF, None, 2, 4),
    ]


def test_triple_minus_starts_with_a_comment_opener() -> None:
    assert Lexer("--- comment\n").tokenize() == [
        Token(TokenType.NEWLINE, "\n", 1, 12),
        Token(TokenType.EOF, None, 2, 1),
    ]


def test_separated_minus_characters_are_operator_tokens() -> None:
    assert Lexer("- -").tokenize() == [
        Token(TokenType.MINUS, "-", 1, 1),
        Token(TokenType.MINUS, "-", 1, 3),
        Token(TokenType.EOF, None, 1, 4),
    ]


def test_percentage_literal_has_priority_over_modulo() -> None:
    assert Lexer("80% 80 % 3").tokenize() == [
        Token(TokenType.PERCENTAGE, "80%", 1, 1),
        Token(TokenType.NUMBER, 80, 1, 5),
        Token(TokenType.MOD, "%", 1, 8),
        Token(TokenType.NUMBER, 3, 1, 10),
        Token(TokenType.EOF, None, 1, 11),
    ]


def test_decimal_percentage_remains_one_literal() -> None:
    assert Lexer("92.5%").tokenize() == [
        Token(TokenType.PERCENTAGE, "92.5%", 1, 1),
        Token(TokenType.EOF, None, 1, 6),
    ]


def test_equality_and_assignment_punctuation_remain_distinct() -> None:
    assert Lexer("value = 10 value: 10").tokenize() == [
        Token(TokenType.IDENT, "value", 1, 1),
        Token(TokenType.EQ, "=", 1, 7),
        Token(TokenType.NUMBER, 10, 1, 9),
        Token(TokenType.IDENT, "value", 1, 12),
        Token(TokenType.COLON, ":", 1, 17),
        Token(TokenType.NUMBER, 10, 1, 19),
        Token(TokenType.EOF, None, 1, 21),
    ]


def test_arithmetic_shaped_source_is_only_tokenized() -> None:
    assert Lexer("result: a + b * 2").tokenize() == [
        Token(TokenType.IDENT, "result", 1, 1),
        Token(TokenType.COLON, ":", 1, 7),
        Token(TokenType.IDENT, "a", 1, 9),
        Token(TokenType.PLUS, "+", 1, 11),
        Token(TokenType.IDENT, "b", 1, 13),
        Token(TokenType.STAR, "*", 1, 15),
        Token(TokenType.NUMBER, 2, 1, 17),
        Token(TokenType.EOF, None, 1, 18),
    ]


@pytest.mark.parametrize("value", ["a >= b ?? 1..10", "1 + 2 * 3", "/tmp/%"])
def test_operators_inside_strings_remain_content(value: str) -> None:
    source = f'"{value}"'

    assert Lexer(source).tokenize() == [
        Token(TokenType.STRING, value, 1, 1),
        Token(TokenType.EOF, None, 1, len(source) + 1),
    ]


def test_operators_inside_comment_are_ignored() -> None:
    source = "-- >= <= != ?? .. + - * / %\n"

    assert Lexer(source).tokenize() == [
        Token(TokenType.NEWLINE, "\n", 1, len(source)),
        Token(TokenType.EOF, None, 2, 1),
    ]


def test_multi_character_operator_positions_point_to_first_character() -> None:
    assert Lexer("  != <= >= .. ??").tokenize() == [
        Token(TokenType.INDENT, None, 1, 1),
        Token(TokenType.NE, "!=", 1, 3),
        Token(TokenType.LTE, "<=", 1, 6),
        Token(TokenType.GTE, ">=", 1, 9),
        Token(TokenType.RANGE, "..", 1, 12),
        Token(TokenType.NULL_COALESCE, "??", 1, 15),
        Token(TokenType.DEDENT, None, 1, 17),
        Token(TokenType.EOF, None, 1, 17),
    ]


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            ">\n=",
            [
                Token(TokenType.GT, ">", 1, 1),
                Token(TokenType.NEWLINE, "\n", 1, 2),
                Token(TokenType.EQ, "=", 2, 1),
                Token(TokenType.EOF, None, 2, 2),
            ],
        ),
        (
            ".\n.",
            [
                Token(TokenType.DOT, ".", 1, 1),
                Token(TokenType.NEWLINE, "\n", 1, 2),
                Token(TokenType.DOT, ".", 2, 1),
                Token(TokenType.EOF, None, 2, 2),
            ],
        ),
    ],
)
def test_multi_character_operators_do_not_cross_newline(
    source: str, expected: list[Token]
) -> None:
    assert Lexer(source).tokenize() == expected


def test_crlf_between_operators_preserves_normalized_newline() -> None:
    assert Lexer("<=\r\n>=").tokenize() == [
        Token(TokenType.LTE, "<=", 1, 1),
        Token(TokenType.NEWLINE, "\n", 1, 3),
        Token(TokenType.GTE, ">=", 2, 1),
        Token(TokenType.EOF, None, 2, 3),
    ]


@pytest.mark.parametrize(("source", "character"), [("&&", "&"), ("||", "|")])
def test_symbolic_logical_operators_remain_unsupported(
    source: str, character: str
) -> None:
    with pytest.raises(LexerError) as error:
        Lexer(source).tokenize()

    assert error.value.character == character
    assert error.value.line == 1
    assert error.value.column == 1


def test_keyword_logical_operators_remain_keywords() -> None:
    assert Lexer("and or not is in").tokenize() == [
        Token(TokenType.AND, "and", 1, 1),
        Token(TokenType.OR, "or", 1, 5),
        Token(TokenType.NOT, "not", 1, 8),
        Token(TokenType.IS, "is", 1, 12),
        Token(TokenType.IN, "in", 1, 15),
        Token(TokenType.EOF, None, 1, 17),
    ]


def test_lexer_does_not_validate_operator_semantics() -> None:
    assert Lexer("-10 1 + * 2").tokenize() == [
        Token(TokenType.MINUS, "-", 1, 1),
        Token(TokenType.NUMBER, 10, 1, 2),
        Token(TokenType.NUMBER, 1, 1, 5),
        Token(TokenType.PLUS, "+", 1, 7),
        Token(TokenType.STAR, "*", 1, 9),
        Token(TokenType.NUMBER, 2, 1, 11),
        Token(TokenType.EOF, None, 1, 12),
    ]


@pytest.mark.parametrize(
    ("source", "token_type", "value"),
    [("**", TokenType.STAR, "*"), ("//", TokenType.SLASH, "/")],
)
def test_unspecified_double_operator_is_two_single_tokens(
    source: str, token_type: TokenType, value: str
) -> None:
    assert Lexer(source).tokenize() == [
        Token(token_type, value, 1, 1),
        Token(token_type, value, 1, 2),
        Token(TokenType.EOF, None, 1, 3),
    ]
