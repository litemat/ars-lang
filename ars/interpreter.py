"""Asynchronous evaluation of the implemented ARS 0.0.1 core."""

from ars.ast import (
    AssignmentStatement,
    BinaryExpression,
    BinaryOperator,
    BooleanLiteral,
    ConstantDeclaration,
    DurationLiteral,
    ExpressionStatement,
    Identifier,
    Node,
    NullCoalesceExpression,
    NullLiteral,
    NumberLiteral,
    PercentageLiteral,
    Program,
    RangeExpression,
    StringLiteral,
    UnaryExpression,
    UnaryOperator,
)
from ars.runtime.scope import Scope, UndefinedNameError
from ars.runtime.values import DurationValue, PercentageValue, RangeValue


class InterpreterError(RuntimeError):
    """Base error raised by the ARS interpreter."""


class UnsupportedNodeError(InterpreterError):
    """Raised when evaluation semantics do not exist for an AST node."""

    def __init__(self, node: Node) -> None:
        self.node_type = type(node)
        super().__init__(f"Unsupported AST node: {self.node_type.__name__}")


class EvaluationError(InterpreterError):
    """Base error for invalid implemented ARS evaluation operations."""


class InvalidOperandError(EvaluationError):
    """Raised when an implemented operator receives invalid operands."""

    def __init__(
        self,
        operator: UnaryOperator | BinaryOperator,
        *operands: object,
    ) -> None:
        self.operator = operator
        self.operand_types = tuple(type(operand) for operand in operands)
        type_names = ", ".join(type_.__name__ for type_ in self.operand_types)
        super().__init__(
            f"Invalid operand type(s) for {operator.value!r}: {type_names}"
        )


class DivisionByZeroError(EvaluationError):
    """Raised for division or modulo by numeric zero."""

    def __init__(self, operator: BinaryOperator) -> None:
        self.operator = operator
        super().__init__(f"Division by zero for operator {operator.value!r}")


class UnsupportedOperatorError(EvaluationError):
    """Raised when an AST operator has no defined runtime semantics yet."""

    def __init__(self, operator: UnaryOperator | BinaryOperator) -> None:
        self.operator = operator
        super().__init__(f"Unsupported runtime operator: {operator.value!r}")


class Interpreter:
    """Own a global scope and asynchronously evaluate supported ARS AST."""

    def __init__(self, global_scope: Scope | None = None) -> None:
        self.global_scope = Scope() if global_scope is None else global_scope

    async def evaluate(
        self,
        node: Node,
        scope: Scope | None = None,
    ) -> object:
        """Evaluate an AST node in a supplied scope or the global scope."""

        active_scope = self.global_scope if scope is None else scope
        return await self._evaluate(node, active_scope)

    async def _evaluate(self, node: Node, scope: Scope) -> object:
        """Dispatch a node within an already selected active scope."""

        if isinstance(node, Program):
            return await self._evaluate_program(node, scope)

        if isinstance(node, NumberLiteral):
            return node.value
        if isinstance(node, StringLiteral):
            return node.value
        if isinstance(node, BooleanLiteral):
            return node.value
        if isinstance(node, NullLiteral):
            return None
        if isinstance(node, DurationLiteral):
            return DurationValue(node.value)
        if isinstance(node, PercentageLiteral):
            return PercentageValue(node.value)
        if isinstance(node, Identifier):
            return scope.get(node.name)

        if isinstance(node, UnaryExpression):
            return await self._evaluate_unary(node, scope)
        if isinstance(node, BinaryExpression):
            return await self._evaluate_binary(node, scope)
        if isinstance(node, NullCoalesceExpression):
            return await self._evaluate_null_coalesce(node, scope)
        if isinstance(node, RangeExpression):
            return await self._evaluate_range(node, scope)

        if isinstance(node, AssignmentStatement):
            return await self._evaluate_assignment(node, scope)
        if isinstance(node, ConstantDeclaration):
            return await self._evaluate_constant(node, scope)
        if isinstance(node, ExpressionStatement):
            return await self._evaluate(node.expression, scope)

        raise UnsupportedNodeError(node)

    async def _evaluate_program(self, node: Program, scope: Scope) -> object:
        result: object = None
        for statement in node.statements:
            result = await self._evaluate(statement, scope)
        return result

    async def _evaluate_assignment(
        self,
        node: AssignmentStatement,
        scope: Scope,
    ) -> object:
        value = await self._evaluate(node.value, scope)
        try:
            scope.resolve_binding(node.name)
        except UndefinedNameError:
            scope.define(node.name, value)
        else:
            scope.rebind(node.name, value)
        return value

    async def _evaluate_constant(
        self,
        node: ConstantDeclaration,
        scope: Scope,
    ) -> object:
        value = await self._evaluate(node.value, scope)
        scope.define(node.name, value, constant=True)
        return value

    async def _evaluate_unary(
        self,
        node: UnaryExpression,
        scope: Scope,
    ) -> object:
        operand = await self._evaluate(node.operand, scope)

        if node.operator is UnaryOperator.NOT:
            self._require_boolean(node.operator, operand)
            return not operand

        if node.operator is UnaryOperator.PLUS:
            self._require_numeric(node.operator, operand)
            return +operand
        if node.operator is UnaryOperator.MINUS:
            self._require_numeric(node.operator, operand)
            return -operand

        raise UnsupportedOperatorError(node.operator)

    async def _evaluate_binary(
        self,
        node: BinaryExpression,
        scope: Scope,
    ) -> object:
        operator = node.operator

        if operator in (BinaryOperator.IS, BinaryOperator.IN):
            raise UnsupportedOperatorError(operator)

        if operator is BinaryOperator.AND:
            left = await self._evaluate(node.left, scope)
            self._require_boolean(operator, left)
            if not left:
                return False
            right = await self._evaluate(node.right, scope)
            self._require_boolean(operator, right)
            return right

        if operator is BinaryOperator.OR:
            left = await self._evaluate(node.left, scope)
            self._require_boolean(operator, left)
            if left:
                return True
            right = await self._evaluate(node.right, scope)
            self._require_boolean(operator, right)
            return right

        left = await self._evaluate(node.left, scope)
        right = await self._evaluate(node.right, scope)

        if operator is BinaryOperator.EQUAL:
            return self._values_equal(left, right)
        if operator is BinaryOperator.NOT_EQUAL:
            return not self._values_equal(left, right)

        if operator in (
            BinaryOperator.ADD,
            BinaryOperator.SUBTRACT,
            BinaryOperator.MULTIPLY,
            BinaryOperator.DIVIDE,
            BinaryOperator.MODULO,
        ):
            return self._evaluate_arithmetic(operator, left, right)

        if operator in (
            BinaryOperator.LESS,
            BinaryOperator.LESS_EQUAL,
            BinaryOperator.GREATER,
            BinaryOperator.GREATER_EQUAL,
        ):
            return self._evaluate_ordering(operator, left, right)

        raise UnsupportedOperatorError(operator)

    async def _evaluate_null_coalesce(
        self,
        node: NullCoalesceExpression,
        scope: Scope,
    ) -> object:
        left = await self._evaluate(node.left, scope)
        if left is not None:
            return left
        return await self._evaluate(node.right, scope)

    async def _evaluate_range(
        self,
        node: RangeExpression,
        scope: Scope,
    ) -> RangeValue:
        start = await self._evaluate(node.start, scope)
        end = await self._evaluate(node.end, scope)
        step = (
            None
            if node.step is None
            else await self._evaluate(node.step, scope)
        )
        return RangeValue(start=start, end=end, step=step)

    def _evaluate_arithmetic(
        self,
        operator: BinaryOperator,
        left: object,
        right: object,
    ) -> int | float:
        self._require_numeric(operator, left, right)

        if operator is BinaryOperator.ADD:
            return left + right
        if operator is BinaryOperator.SUBTRACT:
            return left - right
        if operator is BinaryOperator.MULTIPLY:
            return left * right
        if operator in (BinaryOperator.DIVIDE, BinaryOperator.MODULO):
            if right == 0:
                raise DivisionByZeroError(operator)
            if operator is BinaryOperator.DIVIDE:
                return left / right
            return left % right

        raise UnsupportedOperatorError(operator)

    def _evaluate_ordering(
        self,
        operator: BinaryOperator,
        left: object,
        right: object,
    ) -> bool:
        self._require_numeric(operator, left, right)

        if operator is BinaryOperator.LESS:
            return left < right
        if operator is BinaryOperator.LESS_EQUAL:
            return left <= right
        if operator is BinaryOperator.GREATER:
            return left > right
        if operator is BinaryOperator.GREATER_EQUAL:
            return left >= right

        raise UnsupportedOperatorError(operator)

    @staticmethod
    def _is_numeric(value: object) -> bool:
        return type(value) in (int, float)

    @classmethod
    def _require_numeric(
        cls,
        operator: UnaryOperator | BinaryOperator,
        *operands: object,
    ) -> None:
        if not all(cls._is_numeric(operand) for operand in operands):
            raise InvalidOperandError(operator, *operands)

    @staticmethod
    def _require_boolean(
        operator: UnaryOperator | BinaryOperator,
        operand: object,
    ) -> None:
        if type(operand) is not bool:
            raise InvalidOperandError(operator, operand)

    @classmethod
    def _values_equal(cls, left: object, right: object) -> bool:
        if cls._is_numeric(left) and cls._is_numeric(right):
            return left == right
        if type(left) is not type(right):
            return False
        return left == right
