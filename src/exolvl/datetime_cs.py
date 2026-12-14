"""Conversion between .NET ``DateTime`` binary values and Python datetimes.

Exoracer stores timestamps using the .NET ``DateTime.ToBinary`` format: a
signed 64 bit integer whose top two bits hold the ``DateTimeKind`` and whose
lower 62 bits hold the number of 100 nanosecond ticks since 0001-01-01 UTC.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Union

from .binary import Reader, Writer

MIN_DATETIME = datetime(1, 1, 1, tzinfo=timezone.utc)
MIN_NAIVE = datetime(1, 1, 1)
_TICK_MASK = 0x3FFFFFFFFFFFFFFF
_KIND_SHIFT = 62

DatetimeLike = Union["CsDateTime", datetime]


def _delta_to_microseconds(delta: timedelta) -> int:
    return delta.days * 86_400_000_000 + delta.seconds * 1_000_000 + delta.microseconds


@dataclass(frozen=True)
class CsDateTime:
    """A timestamp with the extra 100ns precision used by the format.

    ``dt`` is always an aware UTC :class:`datetime.datetime`. ``remainder``
    stores the leftover 100ns ticks (0-9) that a microsecond-resolution
    datetime cannot represent, so values round-trip byte for byte.
    """

    dt: datetime
    kind: int = 1
    remainder: int = 0

    def __post_init__(self) -> None:
        if self.dt.tzinfo is None:
            raise ValueError("CsDateTime requires a timezone-aware datetime")
        if not 0 <= self.remainder <= 9:
            raise ValueError("remainder must be between 0 and 9 ticks")
        object.__setattr__(self, "dt", self.dt.astimezone(timezone.utc))

    @classmethod
    def from_datetime(cls, value: datetime, kind: int = 1) -> "CsDateTime":
        """Create a timestamp from an aware (or naive, treated as UTC) datetime."""
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return cls(value, kind=kind)

    @classmethod
    def now(cls, kind: int = 1) -> "CsDateTime":
        return cls(datetime.now(timezone.utc), kind=kind)

    @classmethod
    def from_unix(cls, seconds: float, kind: int = 1) -> "CsDateTime":
        return cls(datetime.fromtimestamp(seconds, tz=timezone.utc), kind=kind)

    @classmethod
    def from_ticks(cls, ticks: int, kind: int = 1) -> "CsDateTime":
        """Build a UTC timestamp from 100ns ticks since 0001-01-01."""
        micro, remainder = divmod(ticks, 10)
        dt = MIN_DATETIME + timedelta(microseconds=micro)
        return cls(dt, kind=kind, remainder=remainder)

    def to_ticks(self) -> int:
        """Return the 100ns tick count for the UTC instant."""
        return _delta_to_microseconds(self.dt - MIN_DATETIME) * 10 + self.remainder

    def to_unix(self) -> float:
        return self.dt.timestamp()

    def __str__(self) -> str:
        return self.dt.isoformat()


def _to_signed_64(value: int) -> int:
    value &= 0xFFFFFFFFFFFFFFFF
    return value - 0x10000000000000000 if value >= 0x8000000000000000 else value


def read_datetime(reader: Reader) -> CsDateTime:
    raw = reader.read_i64()
    unsigned = raw & 0xFFFFFFFFFFFFFFFF
    kind = (unsigned >> _KIND_SHIFT) & 0x3
    ticks = unsigned & _TICK_MASK

    if kind in (0, 1):
        return CsDateTime.from_ticks(ticks, kind=kind)

    # kind == 2 (local): the stored ticks are local wall-clock time.
    naive = MIN_NAIVE + timedelta(microseconds=ticks // 10)
    local = naive.astimezone()
    return CsDateTime(local, kind=kind, remainder=ticks % 10)


def write_datetime(writer: Writer, value: DatetimeLike) -> None:
    if not isinstance(value, CsDateTime):
        value = CsDateTime.from_datetime(value)

    if value.kind == 2:
        local = value.dt.astimezone().replace(tzinfo=None)
        ticks = _delta_to_microseconds(local - MIN_NAIVE) * 10 + value.remainder
    else:
        ticks = value.to_ticks()

    raw = (ticks & _TICK_MASK) | ((value.kind & 0x3) << _KIND_SHIFT)
    writer.write_i64(_to_signed_64(raw))
