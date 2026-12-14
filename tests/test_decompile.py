"""Tests for decompiling levels back into exopython code."""

from __future__ import annotations

import pathlib

import pytest

import exolvl
import exopython as exo
from exolvl.decompile import decompile
from exopython import _context, scripts as exoscript, variables as exovar

DATA = pathlib.Path(__file__).parent / "data"


@pytest.fixture(autouse=True)
def _restore_context():
    previous_level = _context.get_level()
    previous_functions = dict(exoscript._FUNCTIONS)
    yield
    _context.set_level(previous_level)
    exoscript._FUNCTIONS.clear()
    exoscript._FUNCTIONS.update(previous_functions)


def _run(code: str) -> dict:
    namespace: dict = {}
    exec(compile(code, "<decompiled>", "exec"), namespace)
    return namespace


@pytest.mark.parametrize("path", sorted(DATA.glob("*.exolvl")), ids=lambda p: p.name)
def test_decompile_sample_round_trip(path: pathlib.Path, tmp_path: pathlib.Path) -> None:
    rebuilt_path = tmp_path / "rebuilt.exolvl"
    code = decompile(path, export_path=str(rebuilt_path))
    _run(code)

    original = exolvl.Exolvl.from_bytes(path.read_bytes())
    rebuilt = exolvl.Exolvl.from_bytes(rebuilt_path.read_bytes())
    assert rebuilt.to_bytes() == original.to_bytes()


def test_decompile_scripts_variables_medals_and_uuid(tmp_path: pathlib.Path) -> None:
    level_id = "11111111-2222-3333-4444-555555555555"
    lvl = exo.init("Scripted", uuid=level_id)
    lvl.medals(author=1.234, gold=2.0, silver=3.0)
    platform = exo.CreateObj("terrain", (0, 2)).settings({"Box": (6, 1)}).pack()
    count = exovar.Int("count", 0)

    @exoscript.func
    def flash(target: exovar.ObjectSet, color: exovar.Color = "#00F5FF"):
        return exoscript.block().set_color(target, color, duration=0.15, wait=True)

    main = exoscript.create("MoveLoop", activation_count=2)
    main.on(0)
    main.condition(count < 10)
    inner = exoscript.block()
    inner.move(platform, (10, 2), duration=1.0, wait=True)
    inner.call(flash, [platform], "#FF4D6D", wait=True)
    inner.set_var(count, count + 1)
    main.repeat(5, inner, wait=True)
    cond_if = exoscript.block()
    cond_if.rotate(platform, 90, duration=0.5, wait=True)
    cond_else = exoscript.block()
    cond_else.wait_frames(10)
    main.if_(count == 0, cond_if, cond_else, wait=True)
    main.pack()

    path = tmp_path / "scripted.exolvl"
    lvl.export(path)

    rebuilt_path = tmp_path / "rebuilt.exolvl"
    code = decompile(path, export_path=str(rebuilt_path))

    assert "settings = {" in code
    assert f"'uuid': {level_id!r}" in code
    assert "'author_time': 1.234" in code
    assert "'gold_medal_time': 2.0" in code
    assert "'silver_medal_time': 3.0" in code
    assert "lvl = exo.init('Scripted', settings)" in code
    assert "exoscript.create('flash'" in code
    assert "call_id" in code
    assert ".repeat(" in code
    assert ".if_(" in code

    _run(code)
    original = exolvl.Exolvl.from_bytes(path.read_bytes())
    rebuilt = exolvl.Exolvl.from_bytes(rebuilt_path.read_bytes())
    assert rebuilt.to_bytes() == original.to_bytes()
    assert [script.script_name for script in rebuilt.level_data.nova_scripts] == [
        "flash",
        "MoveLoop",
    ]


def test_uuid_property_and_medal_aliases(tmp_path: pathlib.Path) -> None:
    level_id = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
    lvl = exo.init("Aliases", uuid=level_id)
    assert str(lvl.uuid) == level_id

    other = "12345678-1234-5678-1234-567812345678"
    lvl.uuid = other
    assert str(lvl.local_level.level_id) == other
    assert str(lvl.level_data.level_id) == other

    lvl.settings({"gold": 12.5, "silver": "15.25", "author": "0:10.500"})
    assert lvl.local_level.author_time.total_seconds() == 10.5
    assert lvl.local_level.gold_medal_time.total_seconds() == 12.5
    assert lvl.local_level.silver_medal_time.total_seconds() == 15.25

    lvl.medals(author=1.0, gold=2.0, silver=3.0, author_laps=[0.5, 0.5])
    assert lvl.local_level.author_time.total_seconds() == 1.0
    assert lvl.local_level.gold_medal_time.total_seconds() == 2.0
    assert lvl.local_level.silver_medal_time.total_seconds() == 3.0
    assert [item.total_seconds() for item in lvl.local_level.author_lap_times] == [0.5, 0.5]


def test_decompile_prefabs_brushes_patterns(tmp_path: pathlib.Path) -> None:
    lvl = exo.init("Extras", uuid="aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee")
    item = exolvl.Object(
        entity_id=99,
        tile_id=1078723247,
        position=exolvl.Vec2(1.0, 2.0),
        properties=[
            exolvl.ObjectProperty(
                int(exolvl.ObjectPropertyKind.Color),
                exolvl.Color(1.0, 0.5, 0.25, 1.0),
            )
        ],
    )
    lvl.level_data.prefabs.append(
        exolvl.Prefab(
            prefab_id=3,
            prefab_image_data=exolvl.Image(b"prefab"),
            items=[item],
        )
    )
    lvl.level_data.brushes.append(
        exolvl.Brush(
            brush_id=4,
            spread=exolvl.Vec2(2.0, 3.0),
            frequency=0.5,
            grid=exolvl.BrushGrid(1, 2),
            objects=[
                exolvl.BrushObject(
                    entity_id=99,
                    properties=[
                        exolvl.ObjectProperty(
                            int(exolvl.ObjectPropertyKind.Text), "hello"
                        )
                    ],
                    weight=1.0,
                    scale=1.0,
                )
            ],
        )
    )
    lvl.level_data.patterns.append(
        exolvl.Pattern(
            pattern_id=5,
            pattern_frames=[exolvl.Image(b"a"), exolvl.Image(b"b")],
        )
    )

    path = tmp_path / "extras.exolvl"
    lvl.export(path)
    rebuilt_path = tmp_path / "rebuilt.exolvl"
    code = decompile(path, export_path=str(rebuilt_path))
    _run(code)

    original = exolvl.Exolvl.from_bytes(path.read_bytes())
    rebuilt = exolvl.Exolvl.from_bytes(rebuilt_path.read_bytes())
    assert rebuilt.to_bytes() == original.to_bytes()


def test_decompile_out_py_alias(tmp_path: pathlib.Path) -> None:
    output = tmp_path / "level.py"
    code = decompile(DATA / "1.exolvl", out_py=str(output))
    assert output.read_text(encoding="utf-8") == code


def test_decompile_cli(tmp_path: pathlib.Path) -> None:
    from exolvl.__main__ import main

    output = tmp_path / "level.py"
    assert main(["decompile", str(DATA / "1.exolvl"), "-o", str(output)]) == 0
    assert output.read_text(encoding="utf-8").startswith("# Decompiled from 1.exolvl")
