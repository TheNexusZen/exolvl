"""Exhaustive checks for the tagged unions and primitive encodings."""

from __future__ import annotations

import pytest

import exolvl
from exolvl.binary import Reader, Writer
from exolvl.types.level import _OBJECT_PROPERTY_SPECS, ObjectProperty
from exolvl.types.script import (
    _ACTION_FIELDS,
    Action,
    ActionType,
    CallParameter,
    FunctionCall,
    NovaValue,
)

PROPERTY_VALUES = {
    "color": exolvl.Color(1, 2, 3, 4),
    "i32": -7,
    "f32": 1.5,
    "vec2": exolvl.Vec2(1, 2),
    "bool": True,
    "string": "hello",
    "vec_i32": [1, -2, 3],
    "terrain_corners": [[exolvl.Vec2(1, 2)], [exolvl.Vec2(3, 4), exolvl.Vec2(5, 6)]],
}


@pytest.mark.parametrize("kind,spec", sorted(_OBJECT_PROPERTY_SPECS.items()))
def test_object_property_roundtrip(kind: int, spec: str) -> None:
    prop = ObjectProperty(kind, PROPERTY_VALUES[spec])
    writer = Writer()
    prop.write(writer)
    assert ObjectProperty.read(Reader(writer.getvalue())) == prop


def _action_field(spec: str):
    if spec == "nova":
        return NovaValue.new_int(5)
    if spec == "opt_nova":
        return NovaValue.new_bool(True)
    if spec == "i32":
        return 3
    if spec == "actions":
        return [Action(False, False, ActionType.create("GameFinish"))]
    if spec == "function":
        return FunctionCall(1, [CallParameter(2, NovaValue.new_float(1.25))])
    raise AssertionError(spec)


@pytest.mark.parametrize("kind,entry", sorted(_ACTION_FIELDS.items()))
def test_action_type_roundtrip(kind: int, entry) -> None:
    name, schema = entry
    action = ActionType.create(name, **{field: _action_field(spec) for field, spec in schema})
    writer = Writer()
    action.write(writer)
    assert ActionType.read(Reader(writer.getvalue())) == action


def test_nested_action_roundtrip() -> None:
    action = Action(
        closed=True,
        wait=False,
        action_type=ActionType.create(
            "Repeat",
            actions=[Action(False, True, ActionType.create("GameFinish"))],
            count=NovaValue.new_int(3),
        ),
    )
    writer = Writer()
    action.write(writer)
    assert Action.read(Reader(writer.getvalue())) == action


def test_unknown_dynamic_type_is_preserved() -> None:
    value = NovaValue(dynamic_type=exolvl.DynamicType(999), int_value=42)
    writer = Writer()
    value.write(writer)
    decoded = NovaValue.read(Reader(writer.getvalue()))
    assert int(decoded.dynamic_type) == 999
    assert decoded == value


def test_unknown_static_type_is_preserved() -> None:
    assert int(exolvl.StaticType(999)) == 999


def test_dynamic_type_known_names() -> None:
    assert exolvl.DynamicType.BoolConstant == 0
    assert exolvl.DynamicType.PrefabConstant == 201
    assert exolvl.DynamicType.BoolConstant.name == "BoolConstant"


def test_datetime_ticks_roundtrip() -> None:
    for ticks in (0, 1, 9, 10, 639000196055384190, 639000196055384191):
        value = exolvl.CsDateTime.from_ticks(ticks, kind=1)
        writer = Writer()
        exolvl.datetime_cs.write_datetime(writer, value)
        decoded = exolvl.datetime_cs.read_datetime(Reader(writer.getvalue()))
        assert decoded == value
        assert decoded.to_ticks() == ticks


def test_datetime_from_python_datetime() -> None:
    from datetime import datetime, timezone

    dt = datetime(2024, 5, 1, 12, 30, 15, 123456, tzinfo=timezone.utc)
    value = exolvl.CsDateTime.from_datetime(dt)
    writer = Writer()
    exolvl.datetime_cs.write_datetime(writer, value)
    decoded = exolvl.datetime_cs.read_datetime(Reader(writer.getvalue()))
    assert decoded.dt == dt
    assert decoded.remainder == 0


def test_gzip_helpers() -> None:
    data = b"exolvl" * 1000
    compressed = exolvl.compress(data)
    assert exolvl.is_gzip(compressed)
    assert exolvl.extract(compressed) == data
