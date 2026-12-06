"""Input validation shared by the engine and command line."""
from __future__ import annotations

from typing import Any


class InputError(ValueError):
    """Raised when evaluation data violate the documented input contract."""


def number(value: Any, name: str, *, minimum: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InputError(f"{name} must be a number")
    result = float(value)
    if not (result == result and abs(result) != float("inf")):
        raise InputError(f"{name} must be finite")
    if minimum is not None and result < minimum:
        raise InputError(f"{name} must be >= {minimum}")
    return result


def required(mapping: dict[str, Any], key: str) -> Any:
    if key not in mapping:
        raise InputError(f"missing required field: {key}")
    return mapping[key]
