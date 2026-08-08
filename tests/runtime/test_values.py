from dataclasses import FrozenInstanceError

import pytest

from ars.runtime.values import DurationValue, PercentageValue, RangeValue


@pytest.mark.parametrize(
    ("value", "payload"),
    [
        (DurationValue("250ms"), "250ms"),
        (PercentageValue("92.5%"), "92.5%"),
    ],
)
def test_lexical_runtime_values_preserve_exact_text(
    value: DurationValue | PercentageValue,
    payload: str,
) -> None:
    assert value.text == payload
    assert not isinstance(value, str)


def test_range_value_preserves_ars_endpoints_and_optional_step() -> None:
    without_step = RangeValue(start=1, end=10)
    with_step = RangeValue(start=1, end=10, step=2)

    assert without_step == RangeValue(start=1, end=10, step=None)
    assert with_step == RangeValue(start=1, end=10, step=2)
    assert not isinstance(with_step, (range, list))


@pytest.mark.parametrize(
    ("value", "field", "replacement"),
    [
        (DurationValue("3s"), "text", "5s"),
        (PercentageValue("80%"), "text", "90%"),
        (RangeValue(start=1, end=10, step=2), "step", 3),
    ],
)
def test_language_owned_runtime_values_are_immutable(
    value: object,
    field: str,
    replacement: object,
) -> None:
    with pytest.raises(FrozenInstanceError):
        setattr(value, field, replacement)


def test_runtime_values_have_structural_equality() -> None:
    assert DurationValue("3s") == DurationValue("3s")
    assert DurationValue("3s") != DurationValue("5s")
    assert PercentageValue("80%") == PercentageValue("80%")
    assert RangeValue(1, 10, 2) == RangeValue(1, 10, 2)
