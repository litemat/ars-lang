"""Token cursor and Pratt expression parsing for ARS."""

from collections.abc import Sequence

from ars.ast import (
    AssignmentStatement,
    BinaryExpression,
    BinaryOperator,
    Block,
    BooleanLiteral,
    CallExpression,
    ConstantDeclaration,
    DurationLiteral,
    ElifClause,
    Expression,
    ExpressionStatement,
    Identifier,
    IfStatement,
    MemberExpression,
    NullCoalesceExpression,
    NullLiteral,
    NumberLiteral,
    PercentageLiteral,
    Program,
    RangeExpression,
    StringLiteral,
    Statement,
    UnaryExpression,
    UnaryOperator,
)
from ars.tokens import Token, TokenType


_PREFIX_BINDING_POWER = 100
_RANGE_BINDING_POWER = 7
_NULL_COALESCE_BINDING_POWER = 0
_UNARY_OPERATORS = {
    TokenType.PLUS: UnaryOperator.PLUS,
    TokenType.MINUS: UnaryOperator.MINUS,
    TokenType.NOT: UnaryOperator.NOT,
}
_INFIX_OPERATORS = {
    TokenType.STAR: (BinaryOperator.MULTIPLY, 20),
    TokenType.SLASH: (BinaryOperator.DIVIDE, 20),
    TokenType.MOD: (BinaryOperator.MODULO, 20),
    TokenType.PLUS: (BinaryOperator.ADD, 10),
    TokenType.MINUS: (BinaryOperator.SUBTRACT, 10),
    TokenType.EQ: (BinaryOperator.EQUAL, 5),
    TokenType.NE: (BinaryOperator.NOT_EQUAL, 5),
    TokenType.LT: (BinaryOperator.LESS, 5),
    TokenType.LTE: (BinaryOperator.LESS_EQUAL, 5),
    TokenType.GT: (BinaryOperator.GREATER, 5),
    TokenType.GTE: (BinaryOperator.GREATER_EQUAL, 5),
    TokenType.IS: (BinaryOperator.IS, 5),
    TokenType.IN: (BinaryOperator.IN, 5),
    TokenType.AND: (BinaryOperator.AND, 3),
    TokenType.OR: (BinaryOperator.OR, 1),
}


class ParserError(Exception):
    """A required parser token was not present at the current position."""

    def __init__(
        self,
        token: Token,
        expected: TokenType | str,
        message: str | None = None,
    ) -> None:
        self.token = token
        self.expected = expected
        self.actual = token.type
        self.line = token.line
        self.column = token.column
        expected_name = (
            expected.name if isinstance(expected, TokenType) else expected
        )
        self.message = message or (
            f"Expected {expected_name}, found {token.type.name}"
        )
        super().__init__(
            f"{self.message} at line {self.line}, column {self.column}"
        )


class Parser:
    """Own and navigate an immutable snapshot of an ARS token stream."""

    def __init__(self, tokens: Sequence[Token]) -> None:
        self._tokens = tuple(tokens)
        if not self._tokens:
            raise ValueError("Parser requires at least one token")
        self._index = 0

    def current(self) -> Token:
        """Return the current token without consuming it."""

        return self._tokens[self._index]

    def peek(self, offset: int = 1) -> Token:
        """Return a token at a non-negative offset, bounded by final EOF."""

        if offset < 0:
            raise ValueError("Parser lookahead offset cannot be negative")

        index = self._index + offset
        if index >= len(self._tokens):
            return self._tokens[-1]
        return self._tokens[index]

    def advance(self) -> Token:
        """Return the current token and move at most as far as EOF."""

        token = self.current()
        if not self.is_at_end():
            self._index += 1
        return token

    def check(self, token_type: TokenType) -> bool:
        """Return whether the current token has the requested type."""

        return self.current().type is token_type

    def match(self, *token_types: TokenType) -> bool:
        """Consume one current token if its type is among token_types."""

        if self.current().type not in token_types:
            return False
        self.advance()
        return True

    def expect(
        self,
        token_type: TokenType,
        message: str | None = None,
    ) -> Token:
        """Consume token_type or raise a positioned ParserError."""

        if not self.check(token_type):
            raise ParserError(self.current(), token_type, message)
        return self.advance()

    def is_at_end(self) -> bool:
        """Return whether the current token is the final EOF marker."""

        return self.current().type is TokenType.EOF

    def parse_program(self) -> Program:
        """Parse all supported top-level statements through the final EOF."""

        statements: list[Statement] = []
        self._skip_newlines()

        while not self.is_at_end():
            statements.append(self.parse_statement())
            self._skip_newlines()

        return Program(
            line=1,
            column=1,
            statements=tuple(statements),
        )

    def parse_block(self) -> Block:
        """Parse one required indentation-delimited statement suite."""

        self.expect(
            TokenType.NEWLINE,
            "Expected NEWLINE before block",
        )
        self._skip_newlines()
        indent = self.expect(
            TokenType.INDENT,
            "Expected INDENT to start block",
        )

        if self.check(TokenType.DEDENT) or self.is_at_end():
            raise ParserError(
                self.current(),
                "statement",
                "Expected at least one statement in block",
            )

        statements: list[Statement] = []
        while not self.check(TokenType.DEDENT):
            if self.is_at_end():
                raise ParserError(
                    self.current(),
                    TokenType.DEDENT,
                    "Expected DEDENT after block",
                )

            statements.append(self.parse_statement())
            self._skip_newlines()

        self.expect(TokenType.DEDENT)
        return Block(
            line=indent.line,
            column=indent.column,
            statements=tuple(statements),
        )

    def parse_statement(self) -> Statement:
        """Parse one statement and leave its structural boundary current."""

        if self.check(TokenType.IF):
            return self._parse_if_statement()

        if self.check(TokenType.CONSTANT_IDENT):
            name = self.advance()
            self.expect(TokenType.COLON)
            value = self.parse_expression()
            statement: Statement = ConstantDeclaration(
                line=name.line,
                column=name.column,
                name=name.value,
                value=value,
            )
        elif self.check(TokenType.IDENT) and self.peek().type is TokenType.COLON:
            name = self.advance()
            self.expect(TokenType.COLON)
            value = self.parse_expression()
            statement = AssignmentStatement(
                line=name.line,
                column=name.column,
                name=name.value,
                value=value,
            )
        else:
            expression = self.parse_expression()
            statement = ExpressionStatement(
                line=expression.line,
                column=expression.column,
                expression=expression,
            )

        if self.current().type not in (
            TokenType.NEWLINE,
            TokenType.DEDENT,
            TokenType.EOF,
        ):
            raise ParserError(
                self.current(),
                "NEWLINE, DEDENT, or EOF",
                "Expected NEWLINE, DEDENT, or EOF after statement",
            )
        return statement

    def _parse_if_statement(self) -> IfStatement:
        if_token = self.expect(TokenType.IF)
        condition = self.parse_expression()
        self.expect(TokenType.COLON)
        then_block = self.parse_block()

        elif_clauses: list[ElifClause] = []
        while self.check(TokenType.ELIF):
            elif_token = self.advance()
            elif_condition = self.parse_expression()
            self.expect(TokenType.COLON)
            body = self.parse_block()
            elif_clauses.append(
                ElifClause(
                    line=elif_token.line,
                    column=elif_token.column,
                    condition=elif_condition,
                    body=body,
                )
            )

        else_block = None
        if self.match(TokenType.ELSE):
            self.expect(TokenType.COLON)
            else_block = self.parse_block()

        return IfStatement(
            line=if_token.line,
            column=if_token.column,
            condition=condition,
            then_block=then_block,
            elif_clauses=tuple(elif_clauses),
            else_block=else_block,
        )

    def _skip_newlines(self) -> None:
        while self.match(TokenType.NEWLINE):
            pass

    def parse_primary(self) -> Expression:
        """Consume one supported primary token and return its AST node."""

        token = self.current()

        if token.type is TokenType.IDENT:
            expression: Expression = Identifier(
                line=token.line,
                column=token.column,
                name=token.value,
            )
        elif token.type is TokenType.NUMBER:
            expression = NumberLiteral(
                line=token.line,
                column=token.column,
                value=token.value,
            )
        elif token.type is TokenType.STRING:
            expression = StringLiteral(
                line=token.line,
                column=token.column,
                value=token.value,
            )
        elif token.type in (TokenType.TRUE, TokenType.FALSE):
            expression = BooleanLiteral(
                line=token.line,
                column=token.column,
                value=token.value,
            )
        elif token.type is TokenType.NULL:
            expression = NullLiteral(
                line=token.line,
                column=token.column,
                value=token.value,
            )
        elif token.type is TokenType.DURATION:
            expression = DurationLiteral(
                line=token.line,
                column=token.column,
                value=token.value,
            )
        elif token.type is TokenType.PERCENTAGE:
            expression = PercentageLiteral(
                line=token.line,
                column=token.column,
                value=token.value,
            )
        else:
            raise ParserError(token, "expression")

        self.advance()
        return expression

    def parse_expression(self, min_binding_power: int = 0) -> Expression:
        """Parse one expression using the implemented Pratt operators."""

        left = self._parse_postfix(self._parse_prefix())

        while True:
            if self.check(TokenType.RANGE):
                if _RANGE_BINDING_POWER < min_binding_power:
                    break

                self.advance()
                end = self.parse_expression(_RANGE_BINDING_POWER + 1)
                step = None
                if self.match(TokenType.BY):
                    step = self.parse_expression(_RANGE_BINDING_POWER + 1)

                left = RangeExpression(
                    line=left.line,
                    column=left.column,
                    start=left,
                    end=end,
                    step=step,
                )
                if self.check(TokenType.RANGE):
                    raise ParserError(
                        self.current(),
                        "non-chained range",
                        "Chained range expressions are not supported",
                    )
                continue

            if self.check(TokenType.NULL_COALESCE):
                if _NULL_COALESCE_BINDING_POWER < min_binding_power:
                    break

                self.advance()
                right = self.parse_expression(_NULL_COALESCE_BINDING_POWER)
                left = NullCoalesceExpression(
                    line=left.line,
                    column=left.column,
                    left=left,
                    right=right,
                )
                continue

            infix = _INFIX_OPERATORS.get(self.current().type)
            if infix is None:
                break

            operator, left_binding_power = infix
            if left_binding_power < min_binding_power:
                break

            self.advance()
            right = self.parse_expression(left_binding_power + 1)
            left = BinaryExpression(
                line=left.line,
                column=left.column,
                left=left,
                operator=operator,
                right=right,
            )

        return left

    def _parse_postfix(self, expression: Expression) -> Expression:
        while True:
            if self.check(TokenType.LPAREN):
                expression = self._parse_call(expression)
                continue

            if self.check(TokenType.DOT):
                expression = self._parse_member(expression)
                continue

            return expression

    def _parse_call(self, callee: Expression) -> CallExpression:
        self.expect(TokenType.LPAREN)
        arguments: list[Expression] = []
        self._skip_call_newlines()

        if not self.check(TokenType.RPAREN):
            arguments.append(self.parse_expression())
            self._skip_call_newlines()
            while self.match(TokenType.COMMA):
                self._skip_call_newlines()
                arguments.append(self.parse_expression())
                self._skip_call_newlines()

        self.expect(
            TokenType.RPAREN,
            "Expected ',' or ')' after call argument",
        )
        return CallExpression(
            line=callee.line,
            column=callee.column,
            callee=callee,
            arguments=tuple(arguments),
        )

    def _skip_call_newlines(self) -> None:
        while self.match(TokenType.NEWLINE):
            pass

    def _parse_member(self, receiver: Expression) -> MemberExpression:
        self.expect(TokenType.DOT)
        member = self.expect(
            TokenType.IDENT,
            "Expected member name after '.'",
        )
        return MemberExpression(
            line=receiver.line,
            column=receiver.column,
            object=receiver,
            member=member.value,
        )

    def _parse_prefix(self) -> Expression:
        operator_token = self.current()
        operator = _UNARY_OPERATORS.get(operator_token.type)
        if operator is not None:
            self.advance()
            operand = self.parse_expression(_PREFIX_BINDING_POWER)
            return UnaryExpression(
                line=operator_token.line,
                column=operator_token.column,
                operator=operator,
                operand=operand,
            )

        if self.match(TokenType.LPAREN):
            expression = self.parse_expression()
            self.expect(
                TokenType.RPAREN,
                "Expected ')' after expression",
            )
            return expression

        return self.parse_primary()
