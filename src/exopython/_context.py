"""Shared current-level context for the exopython DSL."""

from __future__ import annotations

from typing import Any, Optional

_current_level: Optional[Any] = None


def set_level(level: Optional[Any]) -> None:
    global _current_level
    _current_level = level


def get_level(required: bool = False) -> Optional[Any]:
    if _current_level is None and required:
        raise RuntimeError(
            "no current level; call exopython.init(...) or exopython.load(...) first"
        )
    return _current_level
