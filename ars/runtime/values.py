"""Small language-owned runtime values for ARS 0.0.1."""

from dataclasses import dataclass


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
