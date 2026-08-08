"""Lexical scope primitives for the ARS runtime."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Binding:
    """One runtime name binding and its reassignment metadata."""

    value: object
    constant: bool = False


class ScopeError(RuntimeError):
    """Base error for lexical scope operations."""

    def __init__(self, name: str, message: str) -> None:
        self.name = name
        super().__init__(message)


class UndefinedNameError(ScopeError):
    """Raised when a name cannot be found in a lexical scope chain."""

    def __init__(self, name: str) -> None:
        super().__init__(name, f"Undefined name: {name!r}")


class DuplicateBindingError(ScopeError):
    """Raised when a local definition would replace an existing one."""

    def __init__(self, name: str) -> None:
        super().__init__(name, f"Duplicate local binding: {name!r}")


class ConstantReassignmentError(ScopeError):
    """Raised when rebinding a constant runtime name is attempted."""

    def __init__(self, name: str) -> None:
        super().__init__(name, f"Cannot reassign constant: {name!r}")


class Scope:
    """A lexical scope with local bindings and an optional parent."""

    __slots__ = ("_bindings", "parent")

    def __init__(self, parent: Scope | None = None) -> None:
        self.parent = parent
        self._bindings: dict[str, Binding] = {}

    def child(self) -> Scope:
        """Create an empty lexical child without copying bindings."""

        return Scope(parent=self)

    def define(
        self,
        name: str,
        value: object,
        *,
        constant: bool = False,
    ) -> None:
        """Define a new binding in this scope only."""

        if name in self._bindings:
            raise DuplicateBindingError(name)
        self._bindings[name] = Binding(value=value, constant=constant)

    def resolve_binding(self, name: str) -> Binding:
        """Resolve the nearest binding in the lexical scope chain."""

        owner = self._resolve_scope(name)
        return owner._bindings[name]

    def get(self, name: str) -> object:
        """Return the value of the nearest lexical binding."""

        return self.resolve_binding(name).value

    def rebind(self, name: str, value: object) -> None:
        """Replace the nearest existing mutable binding."""

        owner = self._resolve_scope(name)
        binding = owner._bindings[name]
        if binding.constant:
            raise ConstantReassignmentError(name)
        owner._bindings[name] = Binding(value=value, constant=False)

    def _resolve_scope(self, name: str) -> Scope:
        scope: Scope | None = self
        while scope is not None:
            if name in scope._bindings:
                return scope
            scope = scope.parent
        raise UndefinedNameError(name)
