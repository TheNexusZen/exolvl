"""Legacy (old editor) script builders.

The current ``.exolvl`` format stores legacy scripts as opaque ids, so these
helpers build standalone :class:`Script` values for older data rather than
attaching them to a level.

The legacy editor has a smaller feature set than the newer editor. NovaScript,
NovaValue, global variables and the newer actions are not available through
this module; use :mod:`exolvl.exoscript` and :mod:`exolvl.exovar` for those.

Example::

    from exolvl import exolegacy

    script = exolegacy.LegacyScript("old")
    script.action("Wait", duration=1)
    script.action(exolegacy.OldActionType.Move, wait=True)
    result = script.pack()
"""

from __future__ import annotations

import uuid as _uuid
from typing import Any

from .builder import _to_csdatetime, _to_uuid
from .datetime_cs import CsDateTime
from .types.old_script import OldAction, OldActionProperty, OldActionType, Script

__all__ = [
    "LegacyScript",
    "Script",
    "OldAction",
    "OldActionProperty",
    "OldActionType",
]


class LegacyScript:
    """A chainable builder for a legacy script."""

    def __init__(
        self,
        name: str = "script",
        *,
        script_id: Any = None,
        creation_date: Any = None,
    ) -> None:
        self.script = Script(
            script_id=_uuid.UUID(int=0) if script_id is None else _to_uuid(script_id),
            name=str(name),
            creation_date=CsDateTime.now() if creation_date is None else _to_csdatetime(creation_date),
        )

    def action(self, action_type: Any, wait: bool = False, **properties: Any) -> "LegacyScript":
        """Append an action. Properties become name/value strings."""
        if isinstance(action_type, str):
            wanted = action_type.strip().lower()
            for member in OldActionType:
                if member.name.lower() == wanted:
                    resolved = member
                    break
            else:
                raise ValueError(f"unknown legacy action: {action_type!r}")
        else:
            resolved = OldActionType(int(action_type))
        self.script.actions.append(
            OldAction(
                resolved,
                bool(wait),
                [OldActionProperty(str(key), str(value)) for key, value in properties.items()],
            )
        )
        return self

    def pack(self) -> Script:
        """Return the finished :class:`Script`."""
        return self.script
