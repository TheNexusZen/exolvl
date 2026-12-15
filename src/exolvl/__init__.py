"""Read and write Exoracer level (``.exolvl``) files.

Quick start::

    import exolvl

    level = exolvl.load("level.exolvl")
    print(level.local_level.level_name)

    level.CreateObj("terrain", (0, -2)).settings({"Box": (40, 2)}).pack()
    level.CreateObj("start", (-15, 0)).pack()
    level.CreateObj("finish", (15, 0)).pack()
    level.export("renamed.exolvl")
"""

from __future__ import annotations

from .binary import Reader, Writer
from .datetime_cs import CsDateTime
from .errors import (
    ExolvlError,
    ImageError,
    InvalidActionType,
    InvalidDynamicType,
    InvalidObjectPropertyType,
    InvalidOldActionType,
    InvalidStaticType,
    InvalidTheme,
    InvalidUuid,
    UnexpectedEndOfFile,
    WrongMagic,
)
from .gzip import GzipError, compress, extract, is_gzip
from .types import (
    ACTION_NAMES,
    MAGIC,
    Action,
    ActionType,
    Activator,
    AuthorReplay,
    Brush,
    BrushGrid,
    BrushId,
    BrushObject,
    CallParameter,
    Color,
    DynamicType,
    EntityId,
    Exolvl,
    FunctionCall,
    Image,
    Layer,
    LayerId,
    LevelData,
    LocalLevel,
    NovaScript,
    NovaValue,
    Object,
    ObjectProperty,
    ObjectPropertyKind,
    OldAction,
    OldActionProperty,
    OldActionType,
    Parameter,
    ParameterId,
    Pattern,
    PatternId,
    Prefab,
    PrefabId,
    Script,
    ScriptId,
    StaticType,
    Theme,
    TileId,
    Varint,
    Variable,
    VariableId,
    Vec2,
)
from .builder import Level, ObjectBuilder
from .replay import ParsedReplay, ReplayFrame
from .decompile import decompile
from . import exolegacy, exoscript, exovar, obfuscate
from .tools import extract_assets, inspect_level

__version__ = "0.1.0"


def init(title_or_settings=None, settings=None, **kwargs) -> Level:
    """Create a new level with optional settings.

    ``exolvl.init("My level", {"laps": 3})``,
    ``exolvl.init({"name": "My level", "laps": 3})`` and
    ``exolvl.init(name="My level", laps=3)`` are all accepted.
    """
    return Level.init(title_or_settings, settings, **kwargs)


def load(path, compressed=None) -> Level:
    """Load a level from a file (auto-detects gzip compression)."""
    return Level.load(path, compressed=compressed)


def loads(data: bytes, compressed=None) -> Level:
    """Load a level from bytes (auto-detects gzip compression)."""
    return Level.from_bytes(data, compressed=compressed)
def save(path, level, compress: bool = True) -> None:
    """Save *level* to *path*."""
    level.save(path, compress=compress)




__all__ = [
    "ACTION_NAMES",
    "Action",
    "ActionType",
    "Activator",
    "AuthorReplay",
    "Brush",
    "BrushGrid",
    "BrushId",
    "BrushObject",
    "CallParameter",
    "Color",
    "CsDateTime",
    "DynamicType",
    "EntityId",
    "decompile",
    "Exolvl",
    "ExolvlError",
    "FunctionCall",
    "GzipError",
    "Image",
    "ImageError",
    "InvalidActionType",
    "InvalidDynamicType",
    "InvalidObjectPropertyType",
    "InvalidOldActionType",
    "InvalidStaticType",
    "InvalidTheme",
    "InvalidUuid",
    "Layer",
    "LayerId",
    "Level",
    "ObjectBuilder",
    "LevelData",
    "LocalLevel",
    "MAGIC",
    "NovaScript",
    "NovaValue",
    "Object",
    "ObjectProperty",
    "ObjectPropertyKind",
    "obfuscate",
    "OldAction",
    "OldActionProperty",
    "OldActionType",
    "Parameter",
    "ParameterId",
    "ParsedReplay",
    "Pattern",
    "PatternId",
    "Prefab",
    "PrefabId",
    "Reader",
    "ReplayFrame",
    "Script",
    "ScriptId",
    "StaticType",
    "Theme",
    "save",
    "TileId",
    "UnexpectedEndOfFile",
    "Varint",
    "Variable",
    "VariableId",
    "Vec2",
    "WrongMagic",
    "Writer",
    "compress",
    "exolegacy",
    "exoscript",
    "exovar",
    "extract",
    "extract_assets",
    "init",
    "inspect_level",
    "is_gzip",
    "load",
    "loads",
]
