"""Tests for RSA-backed level obfuscation."""

from __future__ import annotations

import os
import pathlib
import stat

import pytest

import exolvl
import exopython as exo
from exolvl import obfuscate
from exolvl.decompile import decompile
from exopython import _context, scripts as exoscript


@pytest.fixture(autouse=True)
def _restore_context():
    previous_level = _context.get_level()
    previous_functions = dict(exoscript._FUNCTIONS)
    yield
    _context.set_level(previous_level)
    exoscript._FUNCTIONS.clear()
    exoscript._FUNCTIONS.update(previous_functions)


@pytest.fixture
def key_store(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> pathlib.Path:
    path = tmp_path / "keys.txt"
    monkeypatch.setattr(obfuscate, "KEY_STORE", path)
    return path


def _make_level() -> exolvl.Level:
    lvl = exo.init(
        "Protected",
        {"uuid": "11111111-2222-3333-4444-555555555555", "laps": 3},
    )
    lvl.medals(author=1.0, gold=2.0, silver=3.0)
    exo.CreateObj("terrain", (0, -2)).settings({"Box": (10, 1)}).pack()
    return lvl


def _run(code: str) -> None:
    exec(compile(code, "<decompiled>", "exec"), {})


def test_owner_can_decompile_and_key_store_is_private(
    tmp_path: pathlib.Path, key_store: pathlib.Path
) -> None:
    lvl = _make_level()
    path = tmp_path / "protected.exolvl"
    lvl.export(path, obfuscate=True)

    loaded = exolvl.load(path)
    assert obfuscate.is_obfuscated(loaded)
    assert key_store.exists()
    if os.name == "posix":
        assert stat.S_IMODE(key_store.stat().st_mode) == 0o600

    rebuilt_path = tmp_path / "owner_rebuilt.exolvl"
    code = decompile(path, export_path=str(rebuilt_path))
    assert "settings = {" in code
    assert "lvl = exo.init('Protected', settings)" in code
    assert "obfuscate=True" in code
    assert "EXOLVL_OBF1" not in code

    _run(code)
    rebuilt = exolvl.load(rebuilt_path)
    assert obfuscate.is_obfuscated(rebuilt)
    assert rebuilt.local_level.level_name == "Protected"
    assert rebuilt.local_level.level_id == loaded.local_level.level_id
    assert rebuilt.level_data.laps == 3
    assert rebuilt.level_data.author_time == loaded.level_data.author_time
    assert rebuilt.level_data.gold_medal_time == loaded.level_data.gold_medal_time
    assert rebuilt.level_data.silver_medal_time == loaded.level_data.silver_medal_time
    assert rebuilt.level_data.objects == loaded.level_data.objects


def test_other_machine_gets_protected_bytecode(
    tmp_path: pathlib.Path,
    key_store: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lvl = _make_level()
    path = tmp_path / "protected.exolvl"
    lvl.export(path, obfuscate=True)
    original = exolvl.Exolvl.from_bytes(path.read_bytes())

    monkeypatch.setattr(obfuscate, "KEY_STORE", tmp_path / "other_keys.txt")
    rebuilt_path = tmp_path / "other_rebuilt.exolvl"
    code = decompile(path, export_path=str(rebuilt_path))
    assert "ExoPython protected bytecode" in code
    assert "_b.b85decode" in code
    assert "exo.init" not in code
    assert "settings = {" not in code
    assert "EXOLVL_OBF1" not in code

    # use_stored=False must not bypass the missing private key.
    bypass = decompile(path, export_path=str(rebuilt_path), use_stored=False)
    assert "ExoPython protected bytecode" in bypass
    assert "exo.init" not in bypass

    _run(code)
    rebuilt = exolvl.Exolvl.from_bytes(rebuilt_path.read_bytes())
    assert rebuilt.to_bytes() == original.to_bytes()
    assert obfuscate.is_obfuscated(rebuilt)


def test_owner_can_force_level_data_decompilation(
    tmp_path: pathlib.Path, key_store: pathlib.Path
) -> None:
    lvl = _make_level()
    path = tmp_path / "protected.exolvl"
    lvl.export(path, obfuscate=True)

    rebuilt_path = tmp_path / "data_rebuilt.exolvl"
    code = decompile(path, export_path=str(rebuilt_path), use_stored=False)
    assert "lvl = exo.init('Protected', settings)" in code
    assert "EXOLVL_OBF1" not in code

    _run(code)
    rebuilt = exolvl.load(rebuilt_path)
    assert not obfuscate.is_obfuscated(rebuilt)
    assert rebuilt.local_level.level_name == "Protected"
    assert rebuilt.level_data.laps == 3
