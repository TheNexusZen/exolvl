"""exopython - a Tkinter-style builder for Exoracer levels.

Quick start::

    import exopython as exo
    from exopython import scripts as exoscript, variables as exovar

    lvl = exo.init("Moving Platform")
    platform = exo.CreateObj("terrain", (0, 2)).settings({"Box": (6, 1)}).pack()
    lvl.export("moving_platform.exolvl")
"""

from __future__ import annotations

from typing import Any

import exolvl as _exolvl
from exolvl import *  # noqa: F401,F403
from exolvl import Level, ObjectBuilder

from . import legacy, scripts, stdlib, variables
from ._context import get_level, set_level

exolegacy = legacy
exoscript = scripts
exovar = variables

__version__ = _exolvl.__version__


def init(
    title_or_settings: Any = None,
    settings: Any = None,
    **kwargs: Any,
) -> Level:
    """Create a level and make it the current level.

    ``exo.init("Moving Platform", {"laps": 3})``, ``exo.init("Moving
    Platform")`` and ``exo.init(settings={"laps": 3})`` are all accepted.
    """
    level = Level.init(title_or_settings, settings, **kwargs)
    set_level(level)
    scripts.reset_functions()
    return level


def load(path: Any, compressed: Any = None) -> Level:
    """Load a level and make it the current level."""
    level = Level.load(path, compressed=compressed)
    set_level(level)
    scripts.reset_functions()
    return level


def loads(data: bytes, compressed: Any = None) -> Level:
    """Load a level from bytes and make it the current level."""
    level = Level.from_bytes(data, compressed=compressed)
    set_level(level)
    scripts.reset_functions()
    return level


def current_level() -> Level:
    """Return the current level, raising if none has been created or loaded."""
    return get_level(required=True)


def CreateObj(kind: Any, position: Any, **kwargs: Any) -> ObjectBuilder:
    """Create an object on the current level; finish it with ``.pack()``."""
    return current_level().CreateObj(kind, position, **kwargs)


create_obj = CreateObj


def settings(settings: Any = None, **kwargs: Any) -> Level:
    """Edit the current level's settings."""
    return current_level().settings(settings, **kwargs)


def export(path: Any, compress: bool = True, obfuscate: bool = False) -> None:
    """Export the current level to *path*."""
    current_level().export(path, compress=compress, obfuscate=obfuscate)


__all__ = sorted(
    set(
        list(_exolvl.__all__)
        + [
            "CreateObj",
            "create_obj",
            "current_level",
            "exolegacy",
            "exoscript",
            "exovar",
            "export",
            "init",
            "legacy",
            "load",
            "loads",
            "scripts",
            "settings",
            "stdlib",
            "variables",
        ]
    )
)
