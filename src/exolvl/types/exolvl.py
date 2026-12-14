"""The top level :class:`Exolvl` container."""

from __future__ import annotations

import os
import uuid as _uuid
from dataclasses import dataclass, field
from typing import Optional, Union

from ..binary import Reader, Writer
from ..errors import WrongMagic
from ..gzip import compress as gzip_compress
from ..gzip import extract as gzip_extract
from ..gzip import is_gzip
from .level import LevelData, LocalLevel
from .primitives import AuthorReplay

MAGIC = b"NYA^"


@dataclass(eq=False)
class Exolvl:
    """A complete Exoracer level file."""

    local_level: LocalLevel = field(default_factory=LocalLevel)
    level_data: LevelData = field(default_factory=LevelData)
    author_replay: AuthorReplay = field(default_factory=AuthorReplay)

    @classmethod
    def new(cls, level_id: Optional[_uuid.UUID] = None) -> "Exolvl":
        """Low-level constructor for an empty level.

        Prefer :func:`exolvl.init` or :func:`exopython.init` to create an
        editable level with the builder API.
        """
        if level_id is None:
            level_id = _uuid.uuid4()
        return cls(
            local_level=LocalLevel.default_with_id(level_id),
            level_data=LevelData.default_with_id(level_id),
            author_replay=AuthorReplay(),
        )

    @classmethod
    def read(cls, source: Union[Reader, bytes, bytearray, memoryview]) -> "Exolvl":
        """Read an uncompressed level from a reader or bytes."""
        reader = source if isinstance(source, Reader) else Reader(source)
        magic = reader.read_exact(4)
        if magic != MAGIC:
            raise WrongMagic()
        local_level = LocalLevel.read(reader)
        level_data = LevelData.read(reader, local_level.serialization_version)
        author_replay = AuthorReplay.read(reader)
        return cls(local_level, level_data, author_replay)

    @classmethod
    def from_bytes(cls, data: bytes, compressed: Optional[bool] = None) -> "Exolvl":
        """Read a level from bytes.

        ``compressed`` may be ``True`` (gzip), ``False`` (raw) or ``None`` to
        auto-detect based on the gzip magic number.
        """
        if compressed is None:
            compressed = is_gzip(data)
        if compressed:
            data = gzip_extract(data)
        return cls.read(data)

    @classmethod
    def load(cls, path: Union[str, "os.PathLike[str]"], compressed: Optional[bool] = None) -> "Exolvl":
        """Read a level from a file, auto-detecting gzip compression."""
        with open(path, "rb") as handle:
            return cls.from_bytes(handle.read(), compressed=compressed)

    def write(self, writer: Writer) -> None:
        writer.write_exact(MAGIC)
        self.local_level.write(writer)
        self.level_data.write(writer)
        self.author_replay.write(writer)

    def to_bytes(self, compress: bool = False, level: int = 6) -> bytes:
        """Serialise the level, optionally gzip compressing it."""
        writer = Writer()
        self.write(writer)
        data = writer.getvalue()
        return gzip_compress(data, level=level) if compress else data

    def save(self, path: Union[str, "os.PathLike[str]"], compress: bool = True) -> None:
        """Write the level to a file."""
        with open(path, "wb") as handle:
            handle.write(self.to_bytes(compress=compress))

    def __bytes__(self) -> bytes:
        return self.to_bytes()

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Exolvl):
            return NotImplemented
        return self.to_bytes() == other.to_bytes()
