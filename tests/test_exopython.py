"""Tests for the exopython DSL (imports, scripts, variables, functions)."""

from __future__ import annotations

import pytest

import exolvl
import exopython as exo
from exopython import _context, scripts as exoscript, variables as exovar


def test_init_title_and_settings_mapping() -> None:
    lvl = exo.init("dict level", {"laps": 3, "theme": "halloween"})
    assert lvl.local_level.level_name == "dict level"
    assert lvl.local_level.laps == 3
    assert lvl.level_data.theme is exolvl.Theme.HALLOWEEN

    lvl = exo.init("named", settings={"name": "from settings", "laps": 4})
    assert lvl.local_level.level_name == "from settings"
    assert lvl.local_level.laps == 4


def test_moving_platform_example(tmp_path) -> None:
    lvl = exo.init("Moving Platform")
    platform = exo.CreateObj("terrain", (0, 2)).settings({"Box": (6, 1)}).pack()
    count = exovar.Int("count", 0)

    @exoscript.func
    def flash(target: exovar.ObjectSet, color: exovar.Color = "#00F5FF"):
        return exoscript.block().set_color(target, color, duration=0.15, wait=True)

    (
        exoscript.create("MoveLoop")
        .on(0)
        .repeat(
            5,
            exoscript.block()
            .move(platform, (10, 2), duration=1.0, wait=True)
            .call(flash, [platform], "#FF4D6D", wait=True)
            .move(platform, (0, 2), duration=1.0, wait=True)
            .set_var(count, count + 1),
        )
        .pack()
    )

    path = tmp_path / "moving_platform.exolvl"
    lvl.export(path)

    assert lvl.local_level.level_name == "Moving Platform"
    assert len(lvl.objects) == 1
    assert lvl.objects[0].position == exolvl.Vec2(0.0, 2.0)
    assert [variable.name for variable in lvl.level_data.global_variables] == ["count"]
    assert [script.script_name for script in lvl.level_data.nova_scripts] == ["flash", "MoveLoop"]

    reloaded = exo.load(path)
    assert reloaded.to_bytes() == lvl.to_bytes()
    assert [script.script_name for script in reloaded.level_data.nova_scripts] == ["flash", "MoveLoop"]

    move_loop = reloaded.level_data.nova_scripts[1]
    assert move_loop.activation_list[0].activator_type == 0
    repeat = move_loop.actions[0]
    assert repeat.action_type.name == "Repeat"
    assert repeat.action_type.count.int_value == 5
    assert [action.action_type.name for action in repeat.action_type.actions] == [
        "Move",
        "RunFunction",
        "Move",
        "SetVariable",
    ]
    assert repeat.action_type.actions[0].wait is True
    assert repeat.action_type.actions[3].action_type.value.dynamic_type is exolvl.DynamicType.IntAdd


def test_two_function_styles() -> None:
    lvl = exo.init("Two Styles")
    platform = exo.CreateObj("terrain", (0, 0)).settings({"Box": (2, 1)}).pack()

    @exoscript.func
    def style1(target: exovar.ObjectSet, color: exovar.Color = "#00F5FF"):
        return exoscript.block().set_color(target, color, duration=0.1, wait=True)

    style2 = exoscript.function(
        {"target": exovar.ObjectSet, "color": (exovar.Color, "#00F5FF")},
        name="style2",
    )
    style2.action(
        "SetColor",
        {"target_objects": "target", "color": "color", "duration": 0.1, "wait": True},
    )

    exoscript.create("Run").repeat(
        1,
        exoscript.block()
        .call(style1, [platform], "#FF0000", wait=True)
        .call(style2, [platform], "#00FF00", wait=True),
    ).pack()

    assert [script.script_name for script in lvl.level_data.nova_scripts] == [
        "style1",
        "style2",
        "Run",
    ]
    assert [action.action_type.name for action in style2.script.actions] == ["SetColor"]
    assert style2.script.actions[0].action_type.target_objects.dynamic_type is exolvl.DynamicType.ObjectSetParameter
    assert style2.script.actions[0].action_type.color.dynamic_type is exolvl.DynamicType.ColorParameter


def test_variable_expressions() -> None:
    exo.init("Expressions")
    integer = exovar.Int("i", 0)
    floating = exovar.Float("f", 0.0)
    vector = exovar.Vector("v", (0, 0))
    boolean = exovar.Bool("b", False)
    text = exovar.String("s", "")

    assert (integer + 1).to_nova().dynamic_type is exolvl.DynamicType.IntAdd
    assert (integer * 2).to_nova().dynamic_type is exolvl.DynamicType.IntMultiply
    assert (integer < 5).to_nova().dynamic_type is exolvl.DynamicType.BoolLess
    assert (integer == 5).to_nova().dynamic_type is exolvl.DynamicType.BoolEqualNumber
    assert (floating + 0.5).to_nova().dynamic_type is exolvl.DynamicType.FloatAdd
    assert (vector + (1, 2)).to_nova().dynamic_type is exolvl.DynamicType.VectorAdd
    assert (boolean & True).to_nova().dynamic_type is exolvl.DynamicType.BoolAnd
    assert (text + "x").to_nova().dynamic_type is exolvl.DynamicType.StringConcat

    addition = (integer + 1).to_nova()
    assert [value.dynamic_type for value in addition.sub_values] == [
        exolvl.DynamicType.IntVariable,
        exolvl.DynamicType.IntConstant,
    ]


def test_init_accepts_string_and_mapping() -> None:
    assert exo.init("Named").local_level.level_name == "Named"
    assert exo.init({"name": "Mapped", "laps": 3}).level_data.laps == 3


def test_create_obj_requires_current_level() -> None:
    _context.set_level(None)
    with pytest.raises(RuntimeError):
        exo.CreateObj("start", (0, 0))


def test_script_activation_count() -> None:
    lvl = exo.init("Counts")
    script = exoscript.create("S").activation_count(3).on(1).pack()
    assert script.activation_count == 3
    assert script.activation_list[0].activator_type == 1
    assert lvl.level_data.nova_scripts[0] is script
