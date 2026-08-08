"""Foundational Abstract Syntax Tree nodes for ARS 0.0.1."""

from dataclasses import dataclass
from enum import Enum


@dataclass(frozen=True, slots=True, kw_only=True)
class Node:
    """Base ARS syntax node with its 1-based starting source position."""

    line: int
    column: int


@dataclass(frozen=True, slots=True, kw_only=True)
class Statement(Node):
    """Base category for nodes that can appear in a Program."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Expression(Node):
    """Base category for ARS expression nodes."""


@dataclass(frozen=True, slots=True, kw_only=True)
class AssignmentStatement(Statement):
    """A simple ARS name binding with an unevaluated value expression."""

    name: str
    value: Expression


@dataclass(frozen=True, slots=True, kw_only=True)
class ConstantDeclaration(Statement):
    """An ARS constant declaration with an unevaluated value expression."""

    name: str
    value: Expression


@dataclass(frozen=True, slots=True, kw_only=True)
class ExpressionStatement(Statement):
    """An ARS expression used in statement position."""

    expression: Expression


@dataclass(frozen=True, slots=True, kw_only=True)
class MemberExpression(Expression):
    """An ARS member access with an unevaluated receiver."""

    object: Expression
    member: str


@dataclass(frozen=True, slots=True, kw_only=True)
class CallExpression(Expression):
    """An ARS call with an unevaluated callee and positional arguments."""

    callee: Expression
    arguments: tuple[Expression, ...] = ()


class UnaryOperator(Enum):
    """Operators supported by ARS unary expressions."""

    PLUS = "+"
    MINUS = "-"
    NOT = "not"


@dataclass(frozen=True, slots=True, kw_only=True)
class UnaryExpression(Expression):
    """An ARS prefix operation and its unevaluated operand."""

    operator: UnaryOperator
    operand: Expression


class BinaryOperator(Enum):
    """Operators supported by ARS binary expressions."""

    ADD = "+"
    SUBTRACT = "-"
    MULTIPLY = "*"
    DIVIDE = "/"
    MODULO = "%"
    EQUAL = "="
    NOT_EQUAL = "!="
    LESS = "<"
    LESS_EQUAL = "<="
    GREATER = ">"
    GREATER_EQUAL = ">="
    IS = "is"
    IN = "in"
    AND = "and"
    OR = "or"


@dataclass(frozen=True, slots=True, kw_only=True)
class BinaryExpression(Expression):
    """An ARS binary operation with unevaluated operands."""

    left: Expression
    operator: BinaryOperator
    right: Expression


@dataclass(frozen=True, slots=True, kw_only=True)
class NullCoalesceExpression(Expression):
    """An ARS null-coalescing expression with unevaluated operands."""

    left: Expression
    right: Expression


@dataclass(frozen=True, slots=True, kw_only=True)
class RangeExpression(Expression):
    """An ARS inclusive range expression with an optional source step."""

    start: Expression
    end: Expression
    step: Expression | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class Block(Node):
    """An ordered indentation-delimited ARS statement suite."""

    statements: tuple[Statement, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class ElifClause(Node):
    """A conditional branch structurally owned by an IfStatement."""

    condition: Expression
    body: Block


@dataclass(frozen=True, slots=True, kw_only=True)
class IfStatement(Statement):
    """An ARS conditional statement with ordered optional branches."""

    condition: Expression
    then_block: Block
    elif_clauses: tuple[ElifClause, ...] = ()
    else_block: Block | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class Program(Node):
    """Root AST node containing top-level statements in source order."""

    statements: tuple[Statement, ...] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class Identifier(Expression):
    """An ARS identifier with its exact source spelling."""

    name: str


@dataclass(frozen=True, slots=True, kw_only=True)
class Literal(Expression):
    """Base category for distinct ARS literal forms."""


@dataclass(frozen=True, slots=True, kw_only=True)
class NumberLiteral(Literal):
    """An integer or decimal numeric literal."""

    value: int | float


@dataclass(frozen=True, slots=True, kw_only=True)
class StringLiteral(Literal):
    """A string literal whose escapes have already been decoded."""

    value: str


@dataclass(frozen=True, slots=True, kw_only=True)
class BooleanLiteral(Literal):
    """A true or false literal."""

    value: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class NullLiteral(Literal):
    """The ARS null literal."""

    value: None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class DurationLiteral(Literal):
    """A duration literal retaining its lexical representation."""

    value: str


@dataclass(frozen=True, slots=True, kw_only=True)
class PercentageLiteral(Literal):
    """A percentage literal retaining its lexical representation."""

    value: str
