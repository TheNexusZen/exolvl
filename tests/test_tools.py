"""Tests for inspection and embedded asset extraction."""

from __future__ import annotations

import json
import pathlib

import pytest

import exolvl
import exopython as exo
from exolvl import Image, Pattern, Prefab
from exolvl.__main__ import main
from exopython import _context, scripts as exoscript


@pytest.fixture(autouse=True)
def _restore_context():
    previous_level = _context.get_level()
    previous_functions = dict(exoscript._FUNCTIONS)
    yield
    _context.set_level(previous_level)
    exoscript._FUNCTIONS.clear()
    exoscript._FUNCTIONS.update(previous_functions)


def _make_level() -> exolvl.Level:
    lvl = exo.init(
        "Inspectable",
        {"uuid": "11111111-2222-3333-4444-555555555555", "laps": 2},
    )
    exo.CreateObj("terrain", (0, -2)).settings({"Box": (5, 1)}).pack()
    lvl.level_data.patterns.append(
        Pattern(pattern_id=7, pattern_frames=[Image(b"FRAME0"), Image(b"FRAME1")])
    )
    lvl.level_data.prefabs.append(
        Prefab(prefab_id=3, prefab_image_data=Image(b"PREFAB"))
    )
    return lvl


def test_inspect_level_is_json_serializable(tmp_path: pathlib.Path) -> None:
    path = tmp_path / "level.exolvl"
    _make_level().export(path)

    tree = exolvl.inspect_level(path)
    json.dumps(tree)
    assert tree["counts"]["objects"] == 1
    assert tree["counts"]["patterns"] == 1
    assert tree["counts"]["prefabs"] == 1
    assert tree["local_level"]["level_name"] == "Inspectable"
    assert tree["level_data"]["theme"] == "MOUNTAINS"
    assert tree["author_replay"]["obfuscated"] is False
    assert tree["level_data"]["patterns"][0]["pattern_frames"][0]["data"]["bytes"] == 6


def test_inspect_level_include_data(tmp_path: pathlib.Path) -> None:
    path = tmp_path / "level.exolvl"
    _make_level().export(path)

    tree = exolvl.inspect_level(path, include_data=True)
    assert tree["level_data"]["patterns"][0]["pattern_frames"][0]["data"] == "RlJBTUUw"


def test_extract_assets_writes_pattern_and_prefab_images(tmp_path: pathlib.Path) -> None:
    path = tmp_path / "level.exolvl"
    _make_level().export(path)

    output = tmp_path / "assets"
    written = exolvl.extract_assets(path, output)
    names = sorted(pathlib.Path(item).name for item in written)
    assert names == ["pattern_7_f0.png", "pattern_7_f1.png", "prefab_3.png"]
    assert (output / "pattern_7_f0.png").read_bytes() == b"FRAME0"
    assert (output / "pattern_7_f1.png").read_bytes() == b"FRAME1"
    assert (output / "prefab_3.png").read_bytes() == b"PREFAB"


def test_cli_inspect_and_extract_assets(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "level.exolvl"
    _make_level().export(path)

    assert main(["inspect", str(path), "--json"]) == 0
    tree = json.loads(capsys.readouterr().out)
    assert tree["counts"]["patterns"] == 1

    output = tmp_path / "cli_assets"
    assert main(["extract-assets", str(path), str(output)]) == 0
    assert (output / "pattern_7_f0.png").exists()
