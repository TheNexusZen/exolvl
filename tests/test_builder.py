"""Tests for the Tkinter-style builder API."""

from __future__ import annotations

import pytest

import exolvl
from exolvl import exolegacy, exoscript, exovar


def test_requested_example(tmp_path) -> None:
    level = exolvl.init(name="my level", theme="christmas", laps=2)
    terrain = level.CreateObj("terrain", (0, -2)).settings({"Box": (40, 2)}).pack()
    start = level.CreateObj("start", (-15, 0)).pack()
    finish = level.CreateObj("finish", (15, 0)).pack()

    assert isinstance(level, exolvl.Level)
    assert isinstance(level, exolvl.Exolvl)
    assert [obj.tile_id for obj in level.objects] == [1078723247, -1356673834, -957301678]
    assert terrain.position == exolvl.Vec2(0.0, -2.0)
    assert start.position == exolvl.Vec2(-15.0, 0.0)
    assert finish.position == exolvl.Vec2(15.0, 0.0)
    assert terrain.properties[0].name == "TerrainCorners"
    assert terrain.properties[0].value == [
        [
            exolvl.Vec2(-20.0, -1.0),
            exolvl.Vec2(20.0, -1.0),
            exolvl.Vec2(20.0, 1.0),
            exolvl.Vec2(-20.0, 1.0),
        ]
    ]
    assert level.level_data.layers[0].children == [1, 2, 3]

    path = tmp_path / "my_level.exolvl"
    level.export(path)
    reloaded = exolvl.load(path)
    assert reloaded == level
    assert len(reloaded.objects) == 3
    assert reloaded.local_level.level_name == "my level"
    assert reloaded.level_data.theme is exolvl.Theme.CHRISTMAS
    assert reloaded.level_data.laps == 2


def test_settings_mapping_and_kwargs() -> None:
    level = exolvl.init({"name": "first", "laps": 3})
    assert level.local_level.level_name == "first"
    assert level.local_level.laps == 3
    assert level.level_data.laps == 3

    level.settings({"name": "second", "theme": "halloween", "author_time": "1:02.500"})
    assert level.local_level.level_name == "second"
    assert level.level_data.theme is exolvl.Theme.HALLOWEEN
    assert level.level_data.author_time.total_seconds() == 62.5
    assert level.local_level.author_time.total_seconds() == 62.5

    level.settings(gravity=(0, -50), laps=4)
    assert level.level_data.gravity == exolvl.Vec2(0.0, -50.0)
    assert level.level_data.laps == 4


def test_init_title_and_settings_dict() -> None:
    level = exolvl.init(
        "third",
        {
            "laps": 5,
            "uuid": "11111111-2222-3333-4444-555555555555",
        },
    )
    assert level.local_level.level_name == "third"
    assert level.local_level.laps == 5
    assert str(level.local_level.level_id) == "11111111-2222-3333-4444-555555555555"

    overridden = exolvl.init("fourth", {"name": "override", "laps": 6})
    assert overridden.local_level.level_name == "override"
    assert overridden.local_level.laps == 6

    merged = exolvl.init("fifth", {"laps": 7}, laps=8)
    assert merged.local_level.laps == 8

    keyword_only = exolvl.init(settings={"name": "sixth", "laps": 9})
    assert keyword_only.local_level.level_name == "sixth"
    assert keyword_only.local_level.laps == 9


def test_module_level_save(tmp_path) -> None:
    level = exolvl.init("saved")
    path = tmp_path / "saved.exolvl"
    exolvl.save(path, level)
    assert exolvl.load(path).local_level.level_name == "saved"


def test_unknown_setting_raises() -> None:
    level = exolvl.init()
    with pytest.raises(ValueError):
        level.settings({"not_a_setting": 1})


def test_object_settings_properties() -> None:
    level = exolvl.init()
    obj = (
        level.CreateObj("block", (0, 0))
        .settings({"Color": (1, 0, 0, 1), "Killer": True, "Sprite": "spr", "Rotation": 45})
        .pack()
    )
    names = [prop.name for prop in obj.properties]
    assert names == ["Color", "Killer", "Sprite"]
    assert obj.properties[0].value == exolvl.Color(1.0, 0.0, 0.0, 1.0)
    assert obj.rotation == 45.0


def test_exact_positions_and_custom_tile_id() -> None:
    level = exolvl.init()
    obj = level.CreateObj("start", (0, 2)).pack()
    assert obj.position == exolvl.Vec2(0.0, 2.0)

    centered = level.CreateObj("start", (0, 2), grid=True).pack()
    assert centered.position == exolvl.Vec2(0.5, 2.5)

    custom = level.CreateObj("custom", (1, 1), tile_id=12345).pack()
    assert custom.tile_id == 12345


def test_pack_only_once() -> None:
    level = exolvl.init()
    builder = level.CreateObj("start", (0, 0))
    builder.pack()
    with pytest.raises(RuntimeError):
        builder.pack()


def test_pack_into_foreground_layer() -> None:
    level = exolvl.init()
    obj = level.CreateObj("start", (0, 0)).pack(layer=2)
    assert obj.in_layer == 2
    assert 1 in level.level_data.layers[1].children


def test_script_builder() -> None:
    level = exolvl.init()
    script = exoscript.Script("demo", level=level)
    script.condition(True)
    script.parameter("speed", "float", 1.5)
    script.variable("count", "int", 0)
    script.action("Wait", duration=1.0).pack()
    script.action("SetVariable", variable=0, value=5).pack()
    result = script.pack()

    assert result is level.scripts[0]
    assert result.script_name == "demo"
    assert [action.action_type.name for action in result.actions] == ["Wait", "SetVariable"]
    assert result.parameters[0].name == "speed"
    assert result.variables[0].name == "count"

    reloaded = exolvl.Exolvl.read(level.to_bytes())
    assert reloaded.level_data.nova_scripts[0].script_name == "demo"


def test_script_function_call() -> None:
    level = exolvl.init()
    script = exoscript.Script("calls", level=level)
    script.action(
        "RunFunction",
        function={"id": 7, "parameters": {1: 2.5, 2: "hello"}},
    ).pack()
    script.pack()
    function = level.scripts[0].actions[0].action_type.function
    assert function.id == 7
    assert [parameter.parameter_id for parameter in function.parameters] == [1, 2]


def test_variable_builder() -> None:
    level = exolvl.init()
    variable = exovar.Var("score", "int", 42, level=level).pack()
    assert variable.name == "score"
    assert variable.static_type is exolvl.StaticType.Int
    assert level.variables[0] is variable

    standalone = exovar.new("flag", "bool", True)
    assert standalone.name == "flag"
    assert standalone.initial_value.bool_value is True


def test_legacy_builder() -> None:
    script = exolegacy.LegacyScript("old")
    script.action("Wait", duration=1)
    script.action(exolegacy.OldActionType.Move, wait=True)
    result = script.pack()

    assert isinstance(result, exolegacy.Script)
    assert [action.action_type for action in result.actions] == [
        exolegacy.OldActionType.Wait,
        exolegacy.OldActionType.Move,
    ]
    assert result.actions[0].properties[0] == exolegacy.OldActionProperty("duration", "1")


def test_load_returns_level() -> None:
    level = exolvl.init()
    assert isinstance(level, exolvl.Level)
    reloaded = exolvl.loads(level.to_bytes())
    assert isinstance(reloaded, exolvl.Level)


def test_terrain_corners_accepts_single_polygon() -> None:
    level = exolvl.init()
    obj = (
        level.CreateObj("terrain", (0, 0))
        .settings({"TerrainCorners": [(-1, -1), (1, -1), (1, 1), (-1, 1)]})
        .pack()
    )
    assert obj.properties[0].name == "TerrainCorners"
    assert obj.properties[0].value == [
        [
            exolvl.Vec2(-1.0, -1.0),
            exolvl.Vec2(1.0, -1.0),
            exolvl.Vec2(1.0, 1.0),
            exolvl.Vec2(-1.0, 1.0),
        ]
    ]
