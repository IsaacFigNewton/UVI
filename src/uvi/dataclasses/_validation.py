"""Validation helpers shared by the dataclasses that load JSON entries."""
from dataclasses import field, fields
from typing import Any


def check_type(owner: str, name: str, value: Any, expected: type, optional: bool = False) -> None:
    """Raise TypeError unless value is an instance of expected (or None, when optional)."""
    if value is None and optional:
        return
    # bool is a subclass of int; don't let True pass as an index
    if not isinstance(value, expected) or (expected is int and isinstance(value, bool)):
        raise TypeError(f"{owner}.{name}: expected {expected.__name__}"
                        f"{' or null' if optional else ''}, got {value!r}")


def check_keys(owner: str, data: Any, cls: type) -> None:
    """Raise unless data is a dict with no unknown keys and every required field of cls."""
    if not isinstance(data, dict):
        raise TypeError(f"{owner}: expected an object, got {data!r}")
    allowed = {f.name for f in fields(cls)}
    unknown = set(data) - allowed
    if unknown:
        raise ValueError(f"{owner}: unknown keys {sorted(unknown)}")
    missing = {f.name for f in fields(cls) if f.metadata.get("required")} - set(data)
    if missing:
        raise ValueError(f"{owner}: missing keys {sorted(missing)}")


def required(**kwargs):
    """A dataclass field that must be present in the JSON entry (its value may still be null)."""
    return field(metadata={"required": True}, **kwargs)
