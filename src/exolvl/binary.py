"""Low level binary reading and writing primitives for the exolvl format.

The format is little endian for fixed size integers and floats, uses unsigned
LEB128 for lengths (see :class:`~exolvl.types.primitives.Varint`), and stores
strings as a LEB128 byte length followed by UTF-8 encoded bytes.
"""

from __future__ import annotations

import io
import struct
from typing import Any, BinaryIO, Callable, Iterable, Optional, TypeVar, Union

from .errors import UnexpectedEndOfFile

T = TypeVar("T")
Source = Union[bytes, bytearray, memoryview, BinaryIO]

ReadFn = Callable[["Reader"], T]
WriteFn = Callable[["Writer", T], Any]


class Reader:
    """A small cursor over a binary stream with exolvl-aware helpers."""

    def __init__(self, source: Source) -> None:
        if isinstance(source, (bytes, bytearray, memoryview)):
            self._stream: BinaryIO = io.BytesIO(bytes(source))
        else:
            self._stream = source

    def read_exact(self, size: int) -> bytes:
        data = self._stream.read(size)
        if data is None or len(data) != size:
            raise UnexpectedEndOfFile(size, 0 if data is None else len(data))
        return data

    def read_u8(self) -> int:
        return self.read_exact(1)[0]

    def read_bool(self) -> bool:
        return self.read_u8() != 0

    def read_i32(self) -> int:
        return struct.unpack("<i", self.read_exact(4))[0]

    def read_u32(self) -> int:
        return struct.unpack("<I", self.read_exact(4))[0]

    def read_i64(self) -> int:
        return struct.unpack("<q", self.read_exact(8))[0]

    def read_f32(self) -> float:
        return struct.unpack("<f", self.read_exact(4))[0]

    def read_varint(self) -> int:
        """Read an unsigned LEB128 integer."""
        result = 0
        shift = 0
        while True:
            byte = self.read_u8()
            result |= (byte & 0x7F) << shift
            if not byte & 0x80:
                return result
            shift += 7
            if shift > 63:
                raise ValueError("LEB128 value is too large")

    def read_string(self) -> str:
        length = self.read_varint()
        data = self.read_exact(length)
        try:
            return data.decode("utf-8")
        except UnicodeDecodeError:
            # Older writers stored one byte per character; keep the data readable.
            return data.decode("latin-1")

    def read_byte_vec(self) -> bytes:
        length = self.read_i32()
        if length < 0:
            raise ValueError(f"negative byte vector length: {length}")
        return self.read_exact(length)

    def read_vec(self, read_item: ReadFn[T]) -> list[T]:
        length = self.read_i32()
        if length < 0:
            raise ValueError(f"negative vector length: {length}")
        return [read_item(self) for _ in range(length)]

    def read_option(self, read_item: ReadFn[T]) -> Optional[T]:
        if self.read_bool():
            return read_item(self)
        return None


class Writer:
    """A small growable binary buffer with exolvl-aware helpers."""

    def __init__(self) -> None:
        self._stream = io.BytesIO()

    def write_exact(self, data: bytes) -> None:
        self._stream.write(data)

    def write_u8(self, value: int) -> None:
        self._stream.write(bytes((value & 0xFF,)))

    def write_bool(self, value: bool) -> None:
        self.write_u8(1 if value else 0)

    def write_i32(self, value: int) -> None:
        self._stream.write(struct.pack("<i", value))

    def write_u32(self, value: int) -> None:
        self._stream.write(struct.pack("<I", value))

    def write_i64(self, value: int) -> None:
        self._stream.write(struct.pack("<q", value))

    def write_f32(self, value: float) -> None:
        self._stream.write(struct.pack("<f", value))

    def write_varint(self, value: int) -> None:
        if value < 0:
            raise ValueError("varint cannot be negative")
        while True:
            byte = value & 0x7F
            value >>= 7
            if value:
                self.write_u8(byte | 0x80)
            else:
                self.write_u8(byte)
                return

    def write_string(self, value: str) -> None:
        data = value.encode("utf-8")
        self.write_varint(len(data))
        self._stream.write(data)

    def write_byte_vec(self, value: bytes) -> None:
        self.write_i32(len(value))
        self._stream.write(value)

    def write_vec(self, items: Iterable[T], write_item: WriteFn[T]) -> None:
        items = list(items)
        self.write_i32(len(items))
        for item in items:
            write_item(self, item)

    def write_option(self, value: Optional[T], write_item: WriteFn[T]) -> None:
        self.write_bool(value is not None)
        if value is not None:
            write_item(self, value)

    def getvalue(self) -> bytes:
        return self._stream.getvalue()
