"""Small language-owned runtime values for ARS 0.0.1."""

from dataclasses import dataclass


class RuntimeFormattingError(RuntimeError):
    """Raised when no stable ARS-facing format exists for a runtime value."""

    def __init__(self, value: object) -> None:
        self.value_type = type(value)
        super().__init__(
            f"Cannot format ARS runtime value of type {self.value_type.__name__}"
        )


@dataclass(frozen=True, slots=True)
class DurationValue:
    """A duration retaining its exact lexical representation."""

    text: str


@dataclass(frozen=True, slots=True)
class PercentageValue:
    """A percentage retaining its exact lexical representation."""

    text: str


@dataclass(frozen=True, slots=True)
class RangeValue:
    """An immutable, inclusive ARS range description without iteration."""

    start: object
    end: object
    step: object | None = None


def format_runtime_value(value: object) -> str:
    """Format a supported runtime value with deterministic ARS spelling."""

    if value is None:
        return "null"
    if type(value) is bool:
        return "true" if value else "false"
    if type(value) in (int, float):
        return str(value)
    if type(value) is str:
        return value
    if isinstance(value, DurationValue):
        return value.text
    if isinstance(value, PercentageValue):
        return value.text
    if isinstance(value, RangeValue):
        start = format_runtime_value(value.start)
        end = format_runtime_value(value.end)
        formatted = f"{start}..{end}"
        if value.step is not None:
            formatted += f" by {format_runtime_value(value.step)}"
        return formatted
    raise RuntimeFormattingError(value)
