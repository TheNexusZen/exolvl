"""Basic value types shared by the exolvl format."""

from __future__ import annotations

import uuid as _uuid
from dataclasses import dataclass
from datetime import timedelta
from enum import Enum
from typing import Any, NewType

from ..binary import Reader, Writer
from ..errors import InvalidTheme, InvalidUuid


class Varint(int):
    """An unsigned LEB128 integer.

    This is a thin subclass of :class:`int` so values can be used directly,
    while still documenting the on-disk encoding.
    """

    @classmethod
    def read(cls, reader: Reader) -> "Varint":
        return cls(reader.read_varint())

    def write(self, writer: Writer) -> None:
        writer.write_varint(int(self))


# Newtype aliases for the different id kinds used by the format.
EntityId = NewType("EntityId", int)
TileId = NewType("TileId", int)
PrefabId = NewType("PrefabId", int)
PatternId = NewType("PatternId", int)
BrushId = NewType("BrushId", int)
LayerId = NewType("LayerId", int)
ScriptId = NewType("ScriptId", int)
VariableId = NewType("VariableId", int)
ParameterId = NewType("ParameterId", int)


@dataclass
class Vec2:
    """A two dimensional vector of 32 bit floats."""

    x: float = 0.0
    y: float = 0.0

    @classmethod
    def read(cls, reader: Reader) -> "Vec2":
        return cls(reader.read_f32(), reader.read_f32())

    def write(self, writer: Writer) -> None:
        writer.write_f32(self.x)
        writer.write_f32(self.y)


@dataclass
class Color:
    """An RGBA colour made of four 32 bit floats."""

    r: float = 0.0
    g: float = 0.0
    b: float = 0.0
    a: float = 0.0

    @classmethod
    def read(cls, reader: Reader) -> "Color":
        return cls(reader.read_f32(), reader.read_f32(), reader.read_f32(), reader.read_f32())

    def write(self, writer: Writer) -> None:
        writer.write_f32(self.r)
        writer.write_f32(self.g)
        writer.write_f32(self.b)
        writer.write_f32(self.a)


class Theme(Enum):
    """The background theme of a level."""

    MOUNTAINS = "mountains"
    HALLOWEEN = "halloween"
    CHRISTMAS = "christmas"
    CUSTOM = "custom"

    @classmethod
    def read(cls, reader: Reader) -> "Theme":
        value = reader.read_string()
        try:
            return cls(value)
        except ValueError as exc:
            raise InvalidTheme(value) from exc

    def write(self, writer: Writer) -> None:
        writer.write_string(self.value)


@dataclass
class Image:
    """Raw image bytes (usually a PNG) stored inside a pattern or prefab."""

    data: bytes = b""

    @classmethod
    def read(cls, reader: Reader) -> "Image":
        return cls(reader.read_byte_vec())

    def write(self, writer: Writer) -> None:
        writer.write_byte_vec(self.data)

    def __bytes__(self) -> bytes:
        return self.data

    def to_pil(self) -> Any:
        """Decode the image with Pillow (optional dependency)."""
        try:
            from PIL import Image as _PILImage
        except ImportError as exc:  # pragma: no cover - optional dependency
            raise ImportError("Pillow is required for image support") from exc
        from io import BytesIO

        return _PILImage.open(BytesIO(self.data))

    @classmethod
    def from_pil(cls, image: Any, image_format: str = "PNG") -> "Image":
        """Encode a Pillow image to PNG bytes (or another Pillow format)."""
        from io import BytesIO

        buffer = BytesIO()
        image.save(buffer, format=image_format)
        return cls(buffer.getvalue())


@dataclass
class AuthorReplay:
    """Opaque replay data recorded by the level author."""

    data: bytes = b""

    @classmethod
    def read(cls, reader: Reader) -> "AuthorReplay":
        return cls(reader.read_byte_vec())

    def write(self, writer: Writer) -> None:
        writer.write_byte_vec(self.data)


def read_duration(reader: Reader) -> timedelta:
    """Read a duration stored as a signed number of milliseconds."""
    return timedelta(milliseconds=reader.read_i64())


def write_duration(writer: Writer, value: timedelta) -> None:
    """Write a duration as a signed number of milliseconds."""
    micros = value.days * 86_400_000_000 + value.seconds * 1_000_000 + value.microseconds
    magnitude = abs(micros) // 1000
    writer.write_i64(magnitude if micros >= 0 else -magnitude)


def read_uuid(reader: Reader) -> _uuid.UUID:
    value = reader.read_string()
    try:
        return _uuid.UUID(value)
    except (ValueError, AttributeError) as exc:
        raise InvalidUuid(value) from exc


def write_uuid(writer: Writer, value: _uuid.UUID) -> None:
    writer.write_string(str(value))


def read_i32_list(reader: Reader) -> list[int]:
    return reader.read_vec(lambda r: r.read_i32())


def write_i32_list(writer: Writer, values: list[int]) -> None:
    writer.write_vec(values, lambda w, value: w.write_i32(value))


def read_vec2_list(reader: Reader) -> list[Vec2]:
    return reader.read_vec(Vec2.read)


def write_vec2_list(writer: Writer, values: list[Vec2]) -> None:
    writer.write_vec(values, lambda w, value: value.write(w))


def read_vec2_grid(reader: Reader) -> list[list[Vec2]]:
    return reader.read_vec(read_vec2_list)


def write_vec2_grid(writer: Writer, values: list[list[Vec2]]) -> None:
    writer.write_vec(values, write_vec2_list)


def read_string_list(reader: Reader) -> list[str]:
    return reader.read_vec(lambda r: r.read_string())


def write_string_list(writer: Writer, values: list[str]) -> None:
    writer.write_vec(values, lambda w, value: w.write_string(value))


def read_duration_list(reader: Reader) -> list[timedelta]:
    return reader.read_vec(read_duration)


def write_duration_list(writer: Writer, values: list[timedelta]) -> None:
    writer.write_vec(values, write_duration)


def read_color_list(reader: Reader) -> list[Color]:
    return reader.read_vec(Color.read)


def write_color_list(writer: Writer, values: list[Color]) -> None:
    writer.write_vec(values, lambda w, value: value.write(w))
