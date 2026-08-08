"""Asynchronous execution foundation for ARS AST nodes."""

from ars.ast import Node
from ars.runtime.scope import Scope


class InterpreterError(RuntimeError):
    """Base error raised by the ARS interpreter."""


class UnsupportedNodeError(InterpreterError):
    """Raised when evaluation semantics do not exist for an AST node."""

    def __init__(self, node: Node) -> None:
        self.node_type = type(node)
        super().__init__(f"Unsupported AST node: {self.node_type.__name__}")


class Interpreter:
    """Own an isolated global scope and asynchronously evaluate ARS AST."""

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
        """Dispatch evaluation for a node within an already selected scope."""

        raise UnsupportedNodeError(node)
