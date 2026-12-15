"""Inspection and asset-extraction helpers for ``.exolvl`` files."""

from __future__ import annotations

import base64
import hashlib
import math
import os
import uuid
from dataclasses import fields, is_dataclass
from datetime import timedelta
from enum import Enum
from pathlib import Path
from typing import Any

from .types.exolvl import Exolvl


def _load_level(source: Any) -> Exolvl:
    if isinstance(source, Exolvl):
        return source
    if isinstance(source, (str, os.PathLike)):
        return Exolvl.load(source)
    if isinstance(source, (bytes, bytearray, memoryview)):
        return Exolvl.from_bytes(bytes(source))
    if hasattr(source, "read"):
        return Exolvl.from_bytes(source.read())
    raise TypeError(f"cannot inspect {type(source).__name__}")


def _jsonable(value: Any, include_data: bool = False) -> Any:
    if is_dataclass(value) and not isinstance(value, type):
        return {
            field.name: _jsonable(getattr(value, field.name), include_data)
            for field in fields(value)
        }
    if isinstance(value, Enum):
        return value.name
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, timedelta):
        return value.total_seconds()
    if isinstance(value, bytes):
        if include_data:
            return base64.b64encode(value).decode("ascii")
        return {
            "bytes": len(value),
            "sha256": hashlib.sha256(value).hexdigest()[:16],
        }
    if isinstance(value, (list, tuple)):
        return [_jsonable(item, include_data) for item in value]
    if isinstance(value, dict):
        return {
            str(key): _jsonable(item, include_data) for key, item in value.items()
        }
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


def inspect_level(source: Any, *, include_data: bool = False) -> dict[str, Any]:
    """Return a JSON-serializable view of a level.

    Large byte fields are summarized by size and SHA-256 prefix unless
    ``include_data=True``, which stores them as base64.
    """
    level = _load_level(source)
    data = level.level_data
    from .obfuscate import is_obfuscated

    return {
        "local_level": _jsonable(level.local_level, include_data),
        "level_data": _jsonable(data, include_data),
        "author_replay": {
            "bytes": len(level.author_replay.data),
            "sha256": hashlib.sha256(level.author_replay.data).hexdigest()[:16],
            "obfuscated": is_obfuscated(level),
        },
        "counts": {
            "objects": len(data.objects),
            "layers": len(data.layers),
            "prefabs": len(data.prefabs),
            "brushes": len(data.brushes),
            "patterns": len(data.patterns),
            "scripts": len(data.nova_scripts),
            "variables": len(data.global_variables),
        },
    }


def extract_assets(source: Any, output_dir: Any) -> list[str]:
    """Write embedded pattern frames and prefab images to *output_dir*."""
    level = _load_level(source)
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    for pattern in level.level_data.patterns:
        for index, frame in enumerate(pattern.pattern_frames):
            if not frame.data:
                continue
            path = directory / f"pattern_{pattern.pattern_id}_f{index}.png"
            path.write_bytes(frame.data)
            written.append(str(path))
    for prefab in level.level_data.prefabs:
        if not prefab.prefab_image_data.data:
            continue
        path = directory / f"prefab_{prefab.prefab_id}.png"
        path.write_bytes(prefab.prefab_image_data.data)
        written.append(str(path))
    return written


__all__ = ["extract_assets", "inspect_level"]
