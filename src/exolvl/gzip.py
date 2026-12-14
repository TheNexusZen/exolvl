"""gzip helpers.

Regular ``.exolvl`` files are gzip compressed by the game. These helpers let
you decompress them before parsing and compress them again afterwards.
"""

from __future__ import annotations

import gzip as _gzip

from .errors import ExolvlError

GZIP_MAGIC = b"\x1f\x8b"


class GzipError(ExolvlError):
    """The data is not valid gzip data."""


def extract(data: bytes) -> bytes:
    """Decompress gzip data."""
    try:
        return _gzip.decompress(data)
    except (OSError, EOFError) as exc:  # pragma: no cover - depends on zlib
        raise GzipError(f"could not decompress gzip data: {exc}") from exc


def compress(data: bytes, level: int = 6) -> bytes:
    """Compress data using gzip.

    ``mtime`` is fixed to 0 so that the output is deterministic.
    """
    return _gzip.compress(data, compresslevel=level, mtime=0)


def is_gzip(data: bytes) -> bool:
    """Return ``True`` if *data* starts with the gzip magic number."""
    return data[:2] == GZIP_MAGIC
