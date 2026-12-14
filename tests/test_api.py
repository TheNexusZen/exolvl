"""Public API behaviour."""

from __future__ import annotations

import uuid

import pytest

import exolvl


def test_new_level_defaults() -> None:
    level = exolvl.Exolvl.new(uuid.UUID("12345678-1234-5678-1234-567812345678"))
    assert level.local_level.level_name == "New level"
    assert level.local_level.serialization_version == 23
    assert level.local_level.level_id == level.level_data.level_id
    assert level.level_data.gravity == exolvl.Vec2(0.0, -75.0)
    assert level.level_data.color_palette == []


def test_new_level_roundtrip() -> None:
    level = exolvl.Exolvl.new()
    data = level.to_bytes()
    assert exolvl.Exolvl.read(data) == level


def test_save_and_load(tmp_path) -> None:
    level = exolvl.Exolvl.new()
    path = tmp_path / "level.exolvl"
    level.save(path)
    assert exolvl.load(path) == level
    level.save(path, compress=False)
    assert exolvl.load(path, compressed=False) == level


def test_loads() -> None:
    level = exolvl.Exolvl.new()
    assert exolvl.loads(level.to_bytes(compress=True)) == level


def test_wrong_magic() -> None:
    with pytest.raises(exolvl.WrongMagic):
        exolvl.Exolvl.read(b"NOPE" + b"\x00" * 32)


def test_truncated_data() -> None:
    with pytest.raises(exolvl.UnexpectedEndOfFile):
        exolvl.Exolvl.read(b"NYA^")


def test_invalid_theme() -> None:
    from exolvl.binary import Reader

    with pytest.raises(exolvl.InvalidTheme):
        exolvl.Theme.read(Reader(b"\x03abc"))


def test_invalid_object_property() -> None:
    from exolvl.binary import Reader

    with pytest.raises(exolvl.InvalidObjectPropertyType):
        exolvl.ObjectProperty.read(Reader(b"\x1d\x00\x00\x00"))


def test_invalid_action_type() -> None:
    from exolvl.binary import Reader

    with pytest.raises(exolvl.InvalidActionType):
        exolvl.ActionType.read(Reader(b"\xff\x00\x00\x00"))


def test_cli_info(tmp_path, capsys) -> None:
    from exolvl.__main__ import main

    level = exolvl.Exolvl.new()
    path = tmp_path / "level.exolvl"
    level.save(path)
    assert main(["info", str(path)]) == 0
    output = capsys.readouterr().out
    assert "New level" in output
    assert "objects:" in output
