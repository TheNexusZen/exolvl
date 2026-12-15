"""Helpers for the author replay byte vector stored in a level."""

from __future__ import annotations

from dataclasses import dataclass, field

from .binary import Reader, Writer
from .types.primitives import Vec2

_FRAME_SIZE = 21


@dataclass
class ReplayFrame:
    """A single author-replay frame."""

    time: float
    position: Vec2 = field(default_factory=lambda: Vec2(0.0, 0.0))
    velocity: Vec2 = field(default_factory=lambda: Vec2(0.0, 0.0))
    input_flags: int = 0

    def write(self, writer: Writer) -> None:
        writer.write_f32(self.time)
        writer.write_f32(self.position.x)
        writer.write_f32(self.position.y)
        writer.write_f32(self.velocity.x)
        writer.write_f32(self.velocity.y)
        writer.write_u8(self.input_flags)

    @classmethod
    def read(cls, reader: Reader) -> "ReplayFrame":
        return cls(
            time=reader.read_f32(),
            position=Vec2(reader.read_f32(), reader.read_f32()),
            velocity=Vec2(reader.read_f32(), reader.read_f32()),
            input_flags=reader.read_u8(),
        )


@dataclass
class ParsedReplay:
    """A parsed author replay with a preserved raw tail for unknown data."""

    version: int = 1
    total_time_ms: int = 0
    frames: list[ReplayFrame] = field(default_factory=list)
    raw_tail: bytes = b""

    def to_bytes(self) -> bytes:
        if not self.frames and self.version == 0:
            return self.raw_tail
        writer = Writer()
        writer.write_i32(self.version)
        writer.write_i64(self.total_time_ms)
        writer.write_vec(self.frames, lambda w, frame: frame.write(w))
        if self.raw_tail:
            writer.write_exact(self.raw_tail)
        return writer.getvalue()

    @classmethod
    def from_bytes(cls, data: bytes) -> "ParsedReplay":
        if not data:
            return cls(version=0, raw_tail=b"")
        if len(data) >= 16:
            reader = Reader(data)
            version = reader.read_i32()
            total_ms = reader.read_i64()
            count = reader.read_i32()
            if 0 <= count <= 1_000_000 and 16 + count * _FRAME_SIZE <= len(data):
                frames = [ReplayFrame.read(reader) for _ in range(count)]
                tail = data[16 + count * _FRAME_SIZE :]
                return cls(
                    version=version,
                    total_time_ms=total_ms,
                    frames=frames,
                    raw_tail=tail,
                )
        return cls(version=0, total_time_ms=0, frames=[], raw_tail=data)

    def add_frame(
        self,
        time: float,
        position: tuple[float, float] = (0.0, 0.0),
        velocity: tuple[float, float] = (0.0, 0.0),
        *,
        jump_pressed: bool = False,
        left_pressed: bool = False,
        right_pressed: bool = False,
    ) -> "ParsedReplay":
        flags = (
            (int(bool(jump_pressed)) << 0)
            | (int(bool(left_pressed)) << 1)
            | (int(bool(right_pressed)) << 2)
        )
        self.frames.append(
            ReplayFrame(
                time=float(time),
                position=Vec2(float(position[0]), float(position[1])),
                velocity=Vec2(float(velocity[0]), float(velocity[1])),
                input_flags=flags,
            )
        )
        self.total_time_ms = max(self.total_time_ms, int(round(float(time) * 1000)))
        return self


__all__ = ["ParsedReplay", "ReplayFrame"]
