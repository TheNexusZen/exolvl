"""Tests for the author-replay parser."""

from __future__ import annotations

from exolvl import ParsedReplay, ReplayFrame, Vec2
from exolvl.binary import Reader, Writer


def test_empty_replay_roundtrip() -> None:
    replay = ParsedReplay.from_bytes(b"")
    assert replay.to_bytes() == b""


def test_replay_frames_roundtrip() -> None:
    replay = ParsedReplay.from_bytes(b"")
    replay.add_frame(
        0.5,
        (1.0, 2.0),
        (3.0, 4.0),
        jump_pressed=True,
        left_pressed=True,
    )
    data = replay.to_bytes()
    parsed = ParsedReplay.from_bytes(data)
    assert parsed.to_bytes() == data
    assert parsed.total_time_ms == 500
    assert len(parsed.frames) == 1
    frame = parsed.frames[0]
    assert frame.time == 0.5
    assert frame.position == Vec2(1.0, 2.0)
    assert frame.velocity == Vec2(3.0, 4.0)
    assert frame.input_flags == 0b11


def test_unknown_replay_tail_is_preserved() -> None:
    payload = b"not-a-known-replay-format"
    replay = ParsedReplay.from_bytes(payload)
    assert replay.version == 0
    assert replay.to_bytes() == payload


def test_replay_frame_binary_roundtrip() -> None:
    frame = ReplayFrame(1.25, Vec2(-1.0, 2.0), Vec2(3.0, -4.0), 0b101)
    writer = Writer()
    frame.write(writer)
    parsed = ReplayFrame.read(Reader(writer.getvalue()))
    assert parsed == frame
