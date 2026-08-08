import asyncio
from dataclasses import FrozenInstanceError

import pytest

from ars.runtime.callables import BuiltinFunction, RuntimeCallable


def test_builtin_function_has_stable_name_and_async_invocation() -> None:
    received: list[tuple[object, ...]] = []

    async def implementation(arguments: tuple[object, ...]) -> object:
        received.append(arguments)
        return "result"

    function = BuiltinFunction(name="example", implementation=implementation)

    result = asyncio.run(function.invoke((1, "two", True)))

    assert isinstance(function, RuntimeCallable)
    assert function.name == "example"
    assert received == [(1, "two", True)]
    assert isinstance(received[0], tuple)
    assert result == "result"


def test_builtin_function_is_an_immutable_runtime_value() -> None:
    async def implementation(arguments: tuple[object, ...]) -> object:
        return None

    function = BuiltinFunction(name="example", implementation=implementation)

    with pytest.raises(FrozenInstanceError):
        function.name = "changed"


def test_plain_python_callable_is_not_an_ars_runtime_callable() -> None:
    assert not isinstance(lambda: None, RuntimeCallable)
