import pytest

from ars.ast import (
    AssignmentStatement,
    BinaryExpression,
    BinaryOperator,
    CallExpression,
    ConstantDeclaration,
    ElifClause,
    ExpressionStatement,
    Identifier,
    IfStatement,
    NullCoalesceExpression,
    NumberLiteral,
    Program,
    RangeExpression,
    StringLiteral,
)
from ars.lexer import Lexer
from ars.parser import Parser, ParserError
from ars.tokens import TokenType


def parser_for(source: str) -> Parser:
    return Parser(Lexer(source).tokenize())


def parse_program_complete(source: str) -> Program:
    parser = parser_for(source)
    program = parser.parse_program()
    assert parser.is_at_end() is True
    return program


def parse_single_if(source: str) -> IfStatement:
    program = parse_program_complete(source)
    assert len(program.statements) == 1
    statement = program.statements[0]
    assert isinstance(statement, IfStatement)
    return statement


@pytest.mark.parametrize("suffix", ["", "\n"])
def test_basic_if_uses_keyword_and_indent_positions(suffix: str) -> None:
    statement = parse_single_if("if ready:\n    value: 1" + suffix)

    assert (statement.line, statement.column) == (1, 1)
    assert statement.condition == Identifier(line=1, column=4, name="ready")
    assert (statement.then_block.line, statement.then_block.column) == (2, 1)
    assert statement.then_block.statements == (
        AssignmentStatement(
            line=2,
            column=5,
            name="value",
            value=NumberLiteral(line=2, column=12, value=1),
        ),
    )
    assert statement.elif_clauses == ()
    assert statement.else_block is None


def test_if_else_uses_blocks_without_separate_else_node() -> None:
    statement = parse_single_if(
        "if ready:\n"
        "    value: 1\n"
        "else:\n"
        "    value: 0"
    )

    assert statement.elif_clauses == ()
    assert statement.else_block is not None
    assert statement.else_block.statements[0].value == NumberLiteral(
        line=4,
        column=12,
        value=0,
    )


def test_multiple_elif_clauses_preserve_position_and_source_order() -> None:
    statement = parse_single_if(
        "if a:\n"
        "    value: 1\n"
        "elif b:\n"
        "    value: 2\n"
        "elif c:\n"
        "    value: 3\n"
        "else:\n"
        "    value: 4"
    )

    assert isinstance(statement.elif_clauses, tuple)
    assert tuple(clause.condition.name for clause in statement.elif_clauses) == (
        "b",
        "c",
    )
    assert tuple(
        (clause.line, clause.column) for clause in statement.elif_clauses
    ) == ((3, 1), (5, 1))
    assert tuple(
        clause.body.statements[0].value.value
        for clause in statement.elif_clauses
    ) == (2, 3)
    assert statement.else_block is not None
    assert statement.else_block.statements[0].value.value == 4


def test_complex_condition_uses_existing_expression_precedence() -> None:
    statement = parse_single_if(
        "if response.code = 200 and ready:\n"
        '    print("healthy")'
    )

    condition = statement.condition
    assert isinstance(condition, BinaryExpression)
    assert condition.operator is BinaryOperator.AND
    assert isinstance(condition.left, BinaryExpression)
    assert condition.left.operator is BinaryOperator.EQUAL
    assert isinstance(condition.right, Identifier)
    assert condition.right.name == "ready"
    assert isinstance(statement.then_block.statements[0], ExpressionStatement)


def test_complete_realistic_branch_chain() -> None:
    statement = parse_single_if(
        "if response.code = 200 and ready:\n"
        '    print("healthy")\n'
        "elif response.code >= 500:\n"
        '    print("critical")\n'
        "else:\n"
        '    print("unknown")'
    )

    assert isinstance(statement.condition, BinaryExpression)
    assert len(statement.elif_clauses) == 1
    elif_condition = statement.elif_clauses[0].condition
    assert isinstance(elif_condition, BinaryExpression)
    assert elif_condition.operator is BinaryOperator.GREATER_EQUAL
    assert statement.else_block is not None
    for block in (
        statement.then_block,
        statement.elif_clauses[0].body,
        statement.else_block,
    ):
        assert isinstance(block.statements[0].expression, CallExpression)


@pytest.mark.parametrize(
    ("condition_source", "condition_type"),
    [
        ("10", NumberLiteral),
        ('"hello"', StringLiteral),
        ("1..10", RangeExpression),
        ("value ?? fallback", NullCoalesceExpression),
    ],
)
def test_parser_does_not_type_check_if_condition(
    condition_source: str,
    condition_type: type,
) -> None:
    statement = parse_single_if(
        f"if {condition_source}:\n    value: 1"
    )

    assert isinstance(statement.condition, condition_type)


def test_if_body_reuses_complete_statement_dispatch() -> None:
    statement = parse_single_if(
        "if ready:\n"
        "    #limit: 10\n"
        "    result: target.ping()\n"
        "    print(result)"
    )

    assert tuple(type(item) for item in statement.then_block.statements) == (
        ConstantDeclaration,
        AssignmentStatement,
        ExpressionStatement,
    )
    assert isinstance(statement.then_block.statements[1].value, CallExpression)


def test_nested_if_is_parsed_through_normal_block_statement_recursion() -> None:
    outer = parse_single_if(
        "if outer:\n"
        "    if inner:\n"
        "        value: 1\n"
        "    result: 2"
    )

    assert tuple(type(item) for item in outer.then_block.statements) == (
        IfStatement,
        AssignmentStatement,
    )
    inner = outer.then_block.statements[0]
    assert isinstance(inner, IfStatement)
    assert inner.condition == Identifier(line=2, column=8, name="inner")
    assert inner.else_block is None
    assert outer.then_block.statements[1].name == "result"


def test_nested_else_binds_to_inner_if_by_token_structure() -> None:
    outer = parse_single_if(
        "if outer:\n"
        "    if inner:\n"
        "        value: 1\n"
        "    else:\n"
        "        value: 2"
    )

    inner = outer.then_block.statements[0]
    assert isinstance(inner, IfStatement)
    assert inner.else_block is not None
    assert outer.else_block is None


def test_outer_else_remains_available_after_nested_if_closes() -> None:
    outer = parse_single_if(
        "if outer:\n"
        "    if inner:\n"
        "        value: 1\n"
        "else:\n"
        "    value: 2"
    )

    inner = outer.then_block.statements[0]
    assert isinstance(inner, IfStatement)
    assert inner.else_block is None
    assert outer.else_block is not None


@pytest.mark.parametrize(
    ("next_source", "next_type"),
    [
        ("next: 2", AssignmentStatement),
        ('print("done")', ExpressionStatement),
    ],
)
def test_if_is_self_delimiting_before_next_top_level_statement(
    next_source: str,
    next_type: type,
) -> None:
    source = "if ready:\n    value: 1\n" + next_source
    program = parse_program_complete(source)

    assert tuple(type(item) for item in program.statements) == (
        IfStatement,
        next_type,
    )


def test_parse_statement_leaves_first_token_after_compound_if_current() -> None:
    parser = parser_for("if ready:\n    value: 1\nnext: 2")

    statement = parser.parse_statement()

    assert isinstance(statement, IfStatement)
    assert parser.current().type is TokenType.IDENT
    assert parser.current().value == "next"


def test_blank_and_comment_lines_are_owned_by_reused_branch_blocks() -> None:
    statement = parse_single_if(
        "if ready:\n"
        "    -- explanation\n"
        "\n"
        "    value: 1\n"
        "\n"
        "-- between branches\n"
        "elif fallback:\n"
        "\n"
        "    value: 2"
    )

    assert len(statement.then_block.statements) == 1
    assert len(statement.elif_clauses) == 1
    assert len(statement.elif_clauses[0].body.statements) == 1


def test_realistic_program_preserves_compound_and_simple_statement_order() -> None:
    source = (
        "#healthy_code: 200\n"
        "#critical_code: 500\n"
        "\n"
        "status: response.code\n"
        "\n"
        "if status = healthy_code:\n"
        '    message: "healthy"\n'
        "    print(message)\n"
        "elif status >= critical_code:\n"
        '    message: "critical"\n'
        "    print(message)\n"
        "else:\n"
        '    message: "unknown"\n'
        "    print(message)\n"
        "\n"
        "finished: true"
    )

    program = parse_program_complete(source)

    assert tuple(type(item) for item in program.statements) == (
        ConstantDeclaration,
        ConstantDeclaration,
        AssignmentStatement,
        IfStatement,
        AssignmentStatement,
    )
    conditional = program.statements[3]
    assert isinstance(conditional, IfStatement)
    assert len(conditional.then_block.statements) == 2
    assert len(conditional.elif_clauses) == 1
    assert conditional.else_block is not None


@pytest.mark.parametrize(
    ("source", "expected", "actual", "line", "column"),
    [
        ("if:\n    value: 1", "expression", TokenType.COLON, 1, 3),
        ("if ready\n    value: 1", TokenType.COLON, TokenType.NEWLINE, 1, 9),
        (
            "if a:\n    value: 1\nelif:\n    value: 2",
            "expression",
            TokenType.COLON,
            3,
            5,
        ),
        (
            "if a:\n    value: 1\nelif b\n    value: 2",
            TokenType.COLON,
            TokenType.NEWLINE,
            3,
            7,
        ),
        (
            "if a:\n    value: 1\nelse\n    value: 2",
            TokenType.COLON,
            TokenType.NEWLINE,
            3,
            5,
        ),
        (
            "if ready:\nvalue: 1",
            TokenType.INDENT,
            TokenType.IDENT,
            2,
            1,
        ),
        (
            "if a:\n    value: 1\nelif b:\nvalue: 2",
            TokenType.INDENT,
            TokenType.IDENT,
            4,
            1,
        ),
        (
            "if a:\n    value: 1\nelse:\nvalue: 2",
            TokenType.INDENT,
            TokenType.IDENT,
            4,
            1,
        ),
        (
            "if ready: value: 1",
            TokenType.NEWLINE,
            TokenType.IDENT,
            1,
            11,
        ),
    ],
)
def test_malformed_branch_reports_positioned_parser_error(
    source: str,
    expected: TokenType | str,
    actual: TokenType,
    line: int,
    column: int,
) -> None:
    parser = parser_for(source)

    with pytest.raises(ParserError) as error:
        parser.parse_program()

    assert error.value.expected == expected
    assert error.value.actual is actual
    assert (error.value.line, error.value.column) == (line, column)
    assert parser.current().type is actual


@pytest.mark.parametrize(
    ("source", "actual"),
    [
        ("elif ready:\n    value: 1", TokenType.ELIF),
        ("else:\n    value: 1", TokenType.ELSE),
    ],
)
def test_standalone_branch_keyword_is_not_a_statement(
    source: str,
    actual: TokenType,
) -> None:
    parser = parser_for(source)

    with pytest.raises(ParserError) as error:
        parser.parse_program()

    assert error.value.expected == "expression"
    assert error.value.actual is actual
    assert (error.value.line, error.value.column) == (1, 1)


@pytest.mark.parametrize(
    ("source", "actual", "line"),
    [
        (
            "if a:\n    value: 1\nelse:\n    value: 2\nelse:\n    value: 3",
            TokenType.ELSE,
            5,
        ),
        (
            "if a:\n    value: 1\nelse:\n    value: 2\nelif b:\n    value: 3",
            TokenType.ELIF,
            5,
        ),
    ],
)
def test_branch_after_completed_else_is_rejected_at_program_level(
    source: str,
    actual: TokenType,
    line: int,
) -> None:
    parser = parser_for(source)

    with pytest.raises(ParserError) as error:
        parser.parse_program()

    assert error.value.expected == "expression"
    assert error.value.actual is actual
    assert (error.value.line, error.value.column) == (line, 1)


def test_else_rejects_condition_text() -> None:
    parser = parser_for(
        "if ready:\n"
        "    value: 1\n"
        "else fallback:\n"
        "    value: 2"
    )

    with pytest.raises(ParserError) as error:
        parser.parse_program()

    assert error.value.expected is TokenType.COLON
    assert error.value.actual is TokenType.IDENT
    assert (error.value.line, error.value.column) == (3, 6)


@pytest.mark.parametrize(
    "source",
    [
        "value: 10 20",
        'print("x") value',
        "values[0]",
    ],
)
def test_simple_statement_boundary_remains_strict(source: str) -> None:
    parser = parser_for(source)

    with pytest.raises(ParserError) as error:
        parser.parse_program()

    assert error.value.expected == "NEWLINE, DEDENT, or EOF"
