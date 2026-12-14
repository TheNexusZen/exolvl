"""High-level global variable builders.

Example::

    from exolvl import exovar

    exovar.Var("score", "int", 0, level=level).pack()
"""

from __future__ import annotations

from typing import Any, Optional

from .exoscript import _next_id, _static_type, nova
from .types.script import NovaValue, StaticType, Variable

__all__ = ["Var", "new", "Variable", "StaticType", "NovaValue"]


class Var:
    """A chainable builder for a global NovaScript variable."""

    def __init__(
        self,
        name: str,
        static_type: Any = "int",
        initial: Any = 0,
        level: Any = None,
        *,
        variable_id: Optional[int] = None,
    ) -> None:
        self._level = level
        if variable_id is None:
            if level is not None:
                variable_id = _next_id(variable.variable_id for variable in level.level_data.global_variables)
            else:
                variable_id = 0
        self.variable = Variable(
            int(variable_id),
            str(name),
            _static_type(static_type),
            b"\x00\x00\x00\x00",
            nova(initial),
        )
        self._packed = False

    def pack(self, level: Any = None) -> Variable:
        """Add the variable to a level and return the :class:`Variable`."""
        if self._packed:
            raise RuntimeError("variable is already packed")
        target = level if level is not None else self._level
        if target is None:
            raise ValueError("no level provided; pass level=... to Var() or pack()")
        target.level_data.global_variables.append(self.variable)
        self._packed = True
        return self.variable


def new(
    name: str,
    static_type: Any = "int",
    initial: Any = 0,
    *,
    variable_id: int = 0,
) -> Variable:
    """Create a standalone :class:`Variable` without adding it to a level."""
    return Variable(
        int(variable_id),
        str(name),
        _static_type(static_type),
        b"\x00\x00\x00\x00",
        nova(initial),
    )
