"""ARS-owned asynchronous runtime callable values."""

from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable
from dataclasses import dataclass


class RuntimeCallable(ABC):
    """Explicit boundary for values that ARS may invoke."""

    __slots__ = ()

    @abstractmethod
    async def invoke(self, arguments: tuple[object, ...]) -> object:
        """Invoke the runtime value with evaluated positional arguments."""


BuiltinImplementation = Callable[[tuple[object, ...]], Awaitable[object]]


@dataclass(frozen=True, slots=True)
class BuiltinFunction(RuntimeCallable):
    """A named ARS built-in backed by an asynchronous implementation."""

    name: str
    implementation: BuiltinImplementation

    async def invoke(self, arguments: tuple[object, ...]) -> object:
        return await self.implementation(arguments)
