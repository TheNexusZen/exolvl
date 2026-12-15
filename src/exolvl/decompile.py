"""Decompile Exoracer levels into editable ``exopython`` Python code.

The generated script recreates the level settings, layers, objects, global
variables and NovaScripts. It is intended to be readable first and
byte-for-byte faithful second: fields that the builder cannot express are
emitted as direct assignments on the loaded level.
"""

from __future__ import annotations

import dataclasses
import enum
import keyword
import os
import re
from datetime import timedelta
from typing import Any, Optional

from .builder import TILE_IDS
from .gzip import is_gzip
from .types.exolvl import Exolvl
from .types.level import ObjectProperty, ObjectPropertyKind
from .types.primitives import Color, Theme, Vec2
from .types.script import (
    _ACTION_FIELDS,
    DynamicType,
    NovaValue,
    StaticType,
)

_EMPTY_NOVA = NovaValue()
_EMPTY_COLOR = Color()
_EMPTY_VECTOR = Vec2()
_NOVA_DEFAULTS = {
    name: getattr(_EMPTY_NOVA, name)
    for name in (
        "bool_value",
        "int_value",
        "float_value",
        "string_value",
        "color_value",
        "vector_value",
        "unknown5",
        "int_list_value",
        "unknown6",
        "sub_values",
    )
}

_VARIABLE_STATIC = {
    DynamicType.BoolVariable: StaticType.Bool,
    DynamicType.IntVariable: StaticType.Int,
    DynamicType.FloatVariable: StaticType.Float,
    DynamicType.StringVariable: StaticType.String,
    DynamicType.ColorVariable: StaticType.Color,
    DynamicType.VectorVariable: StaticType.Vector,
    DynamicType.SoundVariable: StaticType.Sound,
    DynamicType.MusicVariable: StaticType.Music,
    DynamicType.ObjectVariable: StaticType.Object,
    DynamicType.ObjectSetVariable: StaticType.ObjectSet,
    DynamicType.TransitionVariable: StaticType.Transition,
    DynamicType.EasingVariable: StaticType.Easing,
    DynamicType.SpriteVariable: StaticType.Sprite,
    DynamicType.ScriptVariable: StaticType.Script,
    DynamicType.LayerVariable: StaticType.Layer,
}

_PARAMETER_STATIC = {
    DynamicType.BoolParameter: StaticType.Bool,
    DynamicType.IntParameter: StaticType.Int,
    DynamicType.FloatParameter: StaticType.Float,
    DynamicType.StringParameter: StaticType.String,
    DynamicType.ColorParameter: StaticType.Color,
    DynamicType.VectorParameter: StaticType.Vector,
    DynamicType.SoundParameter: StaticType.Sound,
    DynamicType.MusicParameter: StaticType.Music,
    DynamicType.ObjectParameter: StaticType.Object,
    DynamicType.ObjectSetParameter: StaticType.ObjectSet,
    DynamicType.TransitionParameter: StaticType.Transition,
    DynamicType.EasingParameter: StaticType.Easing,
    DynamicType.SpriteParameter: StaticType.Sprite,
    DynamicType.ScriptParameter: StaticType.Script,
    DynamicType.LayerParameter: StaticType.Layer,
}

_INIT_LEVEL_DATA_FIELDS = {
    "level_id",
    "level_version",
    "nova_level",
    "objects",
    "layers",
    "prefabs",
    "brushes",
    "patterns",
    "author_time",
    "author_lap_times",
    "silver_medal_time",
    "gold_medal_time",
    "laps",
    "nova_scripts",
    "global_variables",
    "theme",
    "gravity",
}


def _fmt_float(value: float) -> str:
    return repr(float(value))


def _fmt_color(value: Color) -> str:
    if value.a == 1.0:
        return f"({_fmt_float(value.r)}, {_fmt_float(value.g)}, {_fmt_float(value.b)})"
    return (
        f"({_fmt_float(value.r)}, {_fmt_float(value.g)}, "
        f"{_fmt_float(value.b)}, {_fmt_float(value.a)})"
    )


def _fmt_vec2(value: Vec2) -> str:
    return f"({_fmt_float(value.x)}, {_fmt_float(value.y)})"


def _fmt_duration(value: timedelta) -> str:
    return repr(float(value.total_seconds()))


def _fmt_csdatetime(value: Any) -> str:
    return f"exolvl.CsDateTime.from_ticks({value.to_ticks()!r}, kind={value.kind!r})"


def _static_name(value: StaticType) -> str:
    return f"exovar.StaticType.{value.name}"


def _dynamic_name(value: DynamicType) -> str:
    member = DynamicType(int(value))
    if member.name in DynamicType.__members__:
        return f"exovar.DynamicType.{member.name}"
    return str(int(value))


def _nova_clean(value: NovaValue, allowed: set[str]) -> bool:
    return all(
        name in allowed or getattr(value, name) == default
        for name, default in _NOVA_DEFAULTS.items()
    )


def _fmt_nova_full(value: NovaValue) -> str:
    fields: list[str] = []
    if value.bool_value != _NOVA_DEFAULTS["bool_value"]:
        fields.append(f"bool_value={value.bool_value!r}")
    if value.int_value != _NOVA_DEFAULTS["int_value"]:
        fields.append(f"int_value={value.int_value!r}")
    if value.float_value != _NOVA_DEFAULTS["float_value"]:
        fields.append(f"float_value={value.float_value!r}")
    if value.string_value is not None:
        fields.append(f"string_value={value.string_value!r}")
    if value.color_value != _NOVA_DEFAULTS["color_value"]:
        fields.append(f"color_value={_fmt_color(value.color_value)}")
    if value.vector_value != _NOVA_DEFAULTS["vector_value"]:
        fields.append(f"vector_value={_fmt_vec2(value.vector_value)}")
    if value.unknown5 != _NOVA_DEFAULTS["unknown5"]:
        fields.append(f"unknown5={value.unknown5!r}")
    if value.int_list_value is not None:
        fields.append(f"int_list_value={value.int_list_value!r}")
    if value.unknown6 != _NOVA_DEFAULTS["unknown6"]:
        fields.append(f"unknown6={value.unknown6!r}")
    if value.sub_values is not None:
        fields.append(
            "sub_values=["
            + ", ".join(_fmt_nova(item) for item in value.sub_values)
            + "]"
        )
    suffix = ", " + ", ".join(fields) if fields else ""
    return f"exovar.nova({_dynamic_name(value.dynamic_type)}{suffix})"


def _fmt_nova(value: NovaValue) -> str:
    dynamic_type = value.dynamic_type
    if dynamic_type is DynamicType.BoolConstant and _nova_clean(value, {"bool_value"}):
        return f"exovar.const_bool({value.bool_value!r})"
    if dynamic_type is DynamicType.IntConstant and _nova_clean(value, {"int_value"}):
        return f"exovar.const_int({value.int_value!r})"
    if dynamic_type is DynamicType.FloatConstant and _nova_clean(value, {"float_value"}):
        return f"exovar.const_float({value.float_value!r})"
    if dynamic_type is DynamicType.StringConstant and _nova_clean(value, {"string_value"}):
        return f"exovar.const_string({(value.string_value or '')!r})"
    if dynamic_type is DynamicType.ColorConstant and _nova_clean(value, {"color_value"}):
        return f"exovar.const_color({_fmt_color(value.color_value)})"
    if dynamic_type is DynamicType.VectorConstant and _nova_clean(value, {"vector_value"}):
        return f"exovar.const_vector({_fmt_vec2(value.vector_value)})"
    if dynamic_type is DynamicType.ObjectConstant and _nova_clean(value, {"int_value"}):
        return f"exovar.const_object({value.int_value!r})"
    if dynamic_type is DynamicType.ObjectSetConstant and _nova_clean(value, {"int_list_value"}):
        return f"exovar.const_object_set({value.int_list_value or []!r})"
    if dynamic_type is DynamicType.SoundConstant and _nova_clean(value, {"int_value"}):
        return f"exovar.const_sound({value.int_value!r})"
    if dynamic_type is DynamicType.MusicConstant and _nova_clean(value, {"int_value"}):
        return f"exovar.const_music({value.int_value!r})"
    if dynamic_type is DynamicType.TransitionConstant and _nova_clean(value, {"int_value"}):
        return f"exovar.const_transition({value.int_value!r})"
    if dynamic_type is DynamicType.EasingConstant and _nova_clean(value, {"int_value"}):
        return f"exovar.const_easing({value.int_value!r})"
    if dynamic_type is DynamicType.SpriteConstant and _nova_clean(value, {"string_value"}):
        return f"exovar.const_sprite({(value.string_value or '')!r})"
    if dynamic_type is DynamicType.ScriptConstant and _nova_clean(value, {"int_value"}):
        return f"exovar.const_script({value.int_value!r})"
    if dynamic_type is DynamicType.LayerConstant and _nova_clean(value, {"int_value"}):
        return f"exovar.const_layer({value.int_value!r})"
    if dynamic_type is DynamicType.PrefabConstant and _nova_clean(value, {"int_value"}):
        return f"exovar.const_prefab({value.int_value!r})"

    if dynamic_type in _VARIABLE_STATIC and _nova_clean(value, {"int_value"}):
        return (
            f"exovar.variable_ref({value.int_value!r}, "
            f"{_static_name(_VARIABLE_STATIC[dynamic_type])})"
        )
    if dynamic_type in _PARAMETER_STATIC and _nova_clean(value, {"int_value"}):
        return (
            f"exovar.parameter_ref({value.int_value!r}, "
            f"{_static_name(_PARAMETER_STATIC[dynamic_type])})"
        )
    if value.sub_values is not None:
        return (
            f"exovar.expr({_dynamic_name(dynamic_type)}, "
            + ", ".join(_fmt_nova(item) for item in value.sub_values)
            + ")"
        )
    return _fmt_nova_full(value)


def _fmt_property_value(value: Any) -> Any:
    if isinstance(value, Color):
        return tuple(round(component, 6) for component in (value.r, value.g, value.b, value.a))
    if isinstance(value, Vec2):
        return (round(value.x, 6), round(value.y, 6))
    if isinstance(value, list):
        return [_fmt_property_value(item) for item in value]
    return value


def _try_box(corners: list[list[Vec2]]) -> Optional[tuple[float, float]]:
    if len(corners) != 1 or len(corners[0]) != 4:
        return None
    xs = sorted({round(point.x, 6) for point in corners[0]})
    ys = sorted({round(point.y, 6) for point in corners[0]})
    if len(xs) != 2 or len(ys) != 2:
        return None
    if abs(xs[0] + xs[1]) > 1e-6 or abs(ys[0] + ys[1]) > 1e-6:
        return None
    return (xs[1] - xs[0], ys[1] - ys[0])


def _fmt_object_property(prop: ObjectProperty) -> tuple[str, Any]:
    name = ObjectPropertyKind(prop.kind).name
    if name == "TerrainCorners":
        box = _try_box(prop.value)
        if box is not None:
            return "Box", box
    return name, _fmt_property_value(prop.value)


def _py_repr(value: Any) -> str:
    """Return a valid Python expression for a dataclass-based level value."""
    if isinstance(value, enum.Enum):
        return f"exolvl.{type(value).__name__}.{value.name}"
    if isinstance(value, (str, bytes, int, float, bool)) or value is None:
        return repr(value)
    if isinstance(value, list):
        return "[" + ", ".join(_py_repr(item) for item in value) + "]"
    if isinstance(value, tuple):
        inner = ", ".join(_py_repr(item) for item in value)
        if len(value) == 1:
            inner += ","
        return f"({inner})"
    if isinstance(value, dict):
        return (
            "{"
            + ", ".join(f"{_py_repr(key)}: {_py_repr(item)}" for key, item in value.items())
            + "}"
        )
    if dataclasses.is_dataclass(value):
        fields = ", ".join(
            f"{field.name}={_py_repr(getattr(value, field.name))}"
            for field in dataclasses.fields(value)
        )
        return f"exolvl.{type(value).__name__}({fields})"
    return repr(value)


def _safe_ident(name: str, fallback: str) -> str:
    ident = re.sub(r"[^a-zA-Z0-9_]", "_", name.strip()).strip("_")
    if not ident or ident[0].isdigit():
        ident = fallback
    if ident in {
        "and",
        "as",
        "assert",
        "async",
        "await",
        "break",
        "class",
        "continue",
        "def",
        "del",
        "elif",
        "else",
        "except",
        "False",
        "finally",
        "for",
        "from",
        "global",
        "if",
        "import",
        "in",
        "is",
        "lambda",
        "None",
        "nonlocal",
        "not",
        "or",
        "pass",
        "raise",
        "return",
        "True",
        "try",
        "while",
        "with",
        "yield",
    }:
        ident = f"{ident}_script"
    return ident


def _tile_arg(tile_id: int) -> str:
    for name, value in TILE_IDS.items():
        if value == tile_id:
            return repr(name)
    return str(tile_id)


def _emit_actions(
    actions: list[Any],
    target: str,
    lines: list[str],
    indent: str = "",
    counter: Optional[list[int]] = None,
) -> None:
    if counter is None:
        counter = [0]
    for action in actions:
        action_type = action.action_type
        name = action_type.name
        fields = action_type.fields
        wait = action.wait
        closed = action.closed

        if name == "RunFunction":
            call = fields["function"]
            params = ", ".join(
                f"({parameter.parameter_id!r}, {_fmt_nova(parameter.value)})"
                for parameter in call.parameters
            )
            suffix = ", closed=True" if closed else ""
            lines.append(
                f"{indent}{target}.call_id({call.id!r}, [{params}], wait={wait!r}{suffix})"
            )
            continue

        if name in ("Repeat", "RepeatWhile", "ConditionBlock"):
            counter[0] += 1
            index = counter[0]
            if name == "Repeat":
                lines.append(f"{indent}_block_{index} = exoscript.block()")
                _emit_actions(fields["actions"], f"_block_{index}", lines, indent, counter)
                if closed:
                    lines.append(
                        f"{indent}{target}.action('Repeat', actions=_block_{index}, "
                        f"count={_fmt_nova(fields['count'])}, wait={wait!r}, closed=True)"
                    )
                else:
                    suffix = ", wait=True" if wait else ""
                    lines.append(
                        f"{indent}{target}.repeat({_fmt_nova(fields['count'])}, "
                        f"_block_{index}{suffix})"
                    )
            elif name == "RepeatWhile":
                lines.append(f"{indent}_block_{index} = exoscript.block()")
                _emit_actions(fields["actions"], f"_block_{index}", lines, indent, counter)
                if closed:
                    lines.append(
                        f"{indent}{target}.action('RepeatWhile', actions=_block_{index}, "
                        f"condition={_fmt_nova(fields['condition'])}, wait={wait!r}, closed=True)"
                    )
                else:
                    suffix = ", wait=True" if wait else ""
                    lines.append(
                        f"{indent}{target}.repeat_while({_fmt_nova(fields['condition'])}, "
                        f"_block_{index}{suffix})"
                    )
            else:
                lines.append(f"{indent}_if_{index} = exoscript.block()")
                _emit_actions(fields["if_actions"], f"_if_{index}", lines, indent, counter)
                lines.append(f"{indent}_else_{index} = exoscript.block()")
                _emit_actions(fields["else_actions"], f"_else_{index}", lines, indent, counter)
                if closed:
                    lines.append(
                        f"{indent}{target}.action('ConditionBlock', if_actions=_if_{index}, "
                        f"else_actions=_else_{index}, condition={_fmt_nova(fields['condition'])}, "
                        f"wait={wait!r}, closed=True)"
                    )
                else:
                    suffix = ", wait=True" if wait else ""
                    lines.append(
                        f"{indent}{target}.if_({_fmt_nova(fields['condition'])}, "
                        f"_if_{index}, _else_{index}{suffix})"
                    )
            continue

        args: list[str] = []
        keyword_args: list[str] = []
        for field_name, spec in _ACTION_FIELDS[action_type.kind][1]:
            value = fields[field_name]
            if spec == "i32":
                expression = repr(int(value))
            elif spec == "actions":
                expression = "[]"
            elif spec == "function":
                params = ", ".join(
                    f"exoscript.CallParameter({parameter.parameter_id!r}, "
                    f"{_fmt_nova(parameter.value)})"
                    for parameter in value.parameters
                )
                expression = f"exoscript.FunctionCall({value.id!r}, [{params}])"
            elif spec == "opt_nova":
                expression = _fmt_nova(value) if value is not None else "None"
            elif spec == "nova":
                expression = _fmt_nova(value)
            else:  # pragma: no cover - schema invariant
                raise AssertionError(f"unknown action field spec: {spec}")
            if keyword.iskeyword(field_name):
                keyword_args.append(f"{field_name!r}: {expression}")
            else:
                args.append(f"{field_name}={expression}")
        if wait:
            args.append("wait=True")
        if closed:
            args.append("closed=True")
        if keyword_args:
            args.append("**{" + ", ".join(keyword_args) + "}")
        suffix = ", " + ", ".join(args) if args else ""
        lines.append(f"{indent}{target}.action({name!r}{suffix})")


def _level_init_settings(level: Exolvl) -> tuple[str, dict[str, str]]:
    local = level.local_level
    data = level.level_data
    settings: dict[str, str] = {"uuid": repr(str(local.level_id))}
    if data.theme is not Theme.MOUNTAINS:
        settings["theme"] = repr(data.theme.value)
    if data.laps != 1:
        settings["laps"] = repr(data.laps)
    if data.gravity != Vec2(0.0, -75.0):
        settings["gravity"] = _fmt_vec2(data.gravity)
    if data.author_time:
        settings["author_time"] = _fmt_duration(data.author_time)
    if data.gold_medal_time:
        settings["gold_medal_time"] = _fmt_duration(data.gold_medal_time)
    if data.silver_medal_time:
        settings["silver_medal_time"] = _fmt_duration(data.silver_medal_time)
    if data.author_lap_times:
        settings["author_lap_times"] = (
            "[" + ", ".join(_fmt_duration(item) for item in data.author_lap_times) + "]"
        )
    if local.private:
        settings["private"] = "True"
    if not local.nova_level:
        settings["nova_level"] = "False"
    if local.serialization_version != 23:
        settings["serialization_version"] = repr(local.serialization_version)
    if local.level_version != 1:
        settings["level_version"] = repr(local.level_version)
    if local.thumbnail:
        settings["thumbnail"] = repr(local.thumbnail)
    settings["creation_date"] = _fmt_csdatetime(local.creation_date)
    settings["update_date"] = _fmt_csdatetime(local.update_date)
    for name, value in _level_settings(level).items():
        settings.setdefault(name, repr(value))
    return local.level_name, settings


def _level_settings(level: Exolvl) -> dict[str, Any]:
    data = level.level_data
    default = type(data).default_with_id(level.local_level.level_id)
    settings: dict[str, Any] = {}
    for name, value in vars(data).items():
        if name in _INIT_LEVEL_DATA_FIELDS:
            continue
        if value == getattr(default, name):
            continue
        if name in ("custom_background_color", "custom_terrain_color",
                    "custom_terrain_secondary_color", "custom_terrain_border_color"):
            settings[name] = (
                (value.r, value.g, value.b)
                if value.a == 1.0
                else (value.r, value.g, value.b, value.a)
            )
        elif name in ("custom_terrain_pattern_tiling", "custom_terrain_pattern_offset"):
            settings[name] = (value.x, value.y)
        elif name == "color_palette":
            settings[name] = (
                None
                if value is None
                else [
                    (item.r, item.g, item.b) if item.a == 1.0 else (item.r, item.g, item.b, item.a)
                    for item in value
                ]
            )
        else:
            settings[name] = value
    return settings


def _emit_layers(level: Exolvl, lines: list[str]) -> None:
    layers = level.level_data.layers
    if not layers:
        lines.append("lvl.set_layers([])")
        return
    lines.append("lvl.set_layers([")
    for layer in layers:
        lines.append(
            "    exolvl.Layer("
            f"layer_id={layer.layer_id!r}, "
            f"layer_name={layer.layer_name!r}, "
            f"selected={layer.selected!r}, "
            f"invisible={layer.invisible!r}, "
            f"locked={layer.locked!r}, "
            f"foreground_type={layer.foreground_type!r}, "
            f"parallax=exolvl.Vec2({_fmt_float(layer.parallax.x)}, {_fmt_float(layer.parallax.y)}), "
            f"fixed_size={layer.fixed_size!r}, "
            f"children={layer.children!r}),"
        )
    lines.append("])")


def _emit_objects(level: Exolvl, lines: list[str]) -> None:
    layers = level.level_data.layers
    default_layer = layers[0].layer_id if layers else 1
    for obj in level.level_data.objects:
        settings: dict[str, Any] = {}
        if obj.entity_id:
            settings["entity_id"] = obj.entity_id
        if obj.prefab_entity_id:
            settings["prefab_entity_id"] = obj.prefab_entity_id
        if obj.prefab_id:
            settings["prefab_id"] = obj.prefab_id
        if obj.scale != Vec2(1.0, 1.0):
            settings["scale"] = (obj.scale.x, obj.scale.y)
        if obj.rotation:
            settings["rotation"] = obj.rotation
        if obj.tag:
            settings["tag"] = obj.tag
        if obj.in_layer != default_layer:
            settings["layer"] = obj.in_layer
        if obj.in_group:
            settings["in_group"] = obj.in_group
        if obj.group_members:
            settings["group_members"] = obj.group_members
        for prop in obj.properties:
            name, value = _fmt_object_property(prop)
            settings[name] = value
        suffix = f".settings({settings!r})" if settings else ""
        lines.append(
            f"exo.CreateObj({_tile_arg(obj.tile_id)}, {_fmt_vec2(obj.position)})"
            f"{suffix}.pack()"
        )


def _emit_variables(level: Exolvl, lines: list[str]) -> None:
    for variable in level.level_data.global_variables:
        lines.append(
            "lvl.level_data.global_variables.append("
            f"exovar.Variable({variable.variable_id!r}, {variable.name!r}, "
            f"{_static_name(variable.static_type)}, {variable.unknown4!r}, "
            f"{_fmt_nova(variable.initial_value)}))"
        )


def _emit_scripts(level: Exolvl, lines: list[str]) -> None:
    used: set[str] = set()
    for script in level.level_data.nova_scripts:
        base = _safe_ident(script.script_name, f"script_{script.script_id}")
        name = base
        suffix = 2
        while name in used:
            name = f"{base}_{suffix}"
            suffix += 1
        used.add(name)
        lines.append(
            f"{name} = exoscript.create({script.script_name!r}, "
            f"is_function={script.is_function!r}, "
            f"activation_count={script.activation_count!r}, "
            f"condition={_fmt_nova(script.condition)}, "
            f"script_id={script.script_id!r})"
        )
        for activator in script.activation_list:
            params = ", ".join(_fmt_nova(value) for value in activator.parameters)
            suffix_text = f", {params}" if params else ""
            lines.append(f"{name}.on({activator.activator_type!r}{suffix_text})")
        for parameter in script.parameters:
            lines.append(
                f"{name}.param({parameter.name!r}, {_static_name(parameter.static_type)}, "
                f"{_fmt_nova(parameter.default_value)}, "
                f"parameter_id={parameter.parameter_id!r})"
            )
        for variable in script.variables:
            lines.append(
                f"{name}.local({variable.name!r}, {_static_name(variable.static_type)}, "
                f"{_fmt_nova(variable.initial_value)}, "
                f"variable_id={variable.variable_id!r})"
            )
            if variable.unknown4 != b"\x00\x00\x00\x00":
                lines.append(f"{name}.nova_script.variables[-1].unknown4 = {variable.unknown4!r}")
        _emit_actions(script.actions, name, lines, counter=[0])
        lines.append(f"{name}.pack()")
        lines.append("")


def _emit_extras(
    level: Exolvl,
    lines: list[str],
    strip_payload_data: bool = True,
) -> None:
    data = level.level_data
    if data.prefabs:
        lines.append(f"lvl.level_data.prefabs = {_py_repr(data.prefabs)}")
    if data.brushes:
        lines.append(f"lvl.level_data.brushes = {_py_repr(data.brushes)}")
    if data.patterns:
        lines.append(f"lvl.level_data.patterns = {_py_repr(data.patterns)}")
    from .obfuscate import strip_payload

    replay_data = level.author_replay.data
    if strip_payload_data:
        replay_data = strip_payload(replay_data)
    if replay_data:
        lines.append(f"lvl.author_replay.data = {replay_data!r}")


def _rewrite_export_call(
    code: str,
    export_path: str,
    compress: bool,
    export_obfuscate: bool,
) -> str:
    lines = code.rstrip("\n").splitlines()
    for index in range(len(lines) - 1, -1, -1):
        if lines[index].startswith("lvl.export("):
            keep_obfuscate = "obfuscate=True" in lines[index]
            call = f"lvl.export({export_path!r}, compress={compress!r}"
            if keep_obfuscate or export_obfuscate:
                call += ", obfuscate=True"
            call += ")"
            lines[index] = call
            break
    return "\n".join(lines) + "\n"


def _default_export_path(source: Any, output: Optional[str]) -> str:
    if isinstance(source, (str, os.PathLike)):
        base = os.path.splitext(os.path.basename(os.fspath(source)))[0]
    elif output:
        base = os.path.splitext(os.path.basename(output))[0]
    else:
        base = "level"
    return f"{base}_rebuilt.exolvl"


def decompile(
    source: Any,
    output: Optional[str] = None,
    *,
    export_path: Optional[str] = None,
    compress: Optional[bool] = None,
    out_py: Optional[str] = None,
    use_stored: bool = True,
    export_obfuscate: bool = False,
) -> str:
    """Decompile a level into Python source code.

    ``source`` may be a path, raw/gzipped bytes, a file-like object, or an
    :class:`exolvl.Exolvl` instance. If ``output`` (alias ``out_py``) is given
    the code is written there. The generated script exports to ``export_path``
    (or a default ``*_rebuilt.exolvl`` path).

    Obfuscated levels return their stored readable source when the local
    private key is available. Otherwise they return protected bytecode that
    recreates the level but cannot be edited as source. With the key,
    ``use_stored=False`` decompiles the level data instead of returning the
    stored source, and ``export_obfuscate=True`` makes the generated script
    re-obfuscate.
    """
    if out_py is not None:
        if output is not None:
            raise TypeError("pass only one of output and out_py")
        output = out_py
    compressed = None
    source_label = "<level>"
    if isinstance(source, Exolvl):
        level = source
    else:
        if isinstance(source, (str, os.PathLike)):
            source_label = os.path.basename(os.fspath(source))
            with open(source, "rb") as handle:
                raw = handle.read()
        elif isinstance(source, (bytes, bytearray, memoryview)):
            raw = bytes(source)
        elif hasattr(source, "read"):
            raw = source.read()
        else:
            raise TypeError(f"cannot decompile {type(source).__name__}")
        compressed = is_gzip(raw)
        level = Exolvl.from_bytes(raw, compressed=compressed)
    if compress is None:
        compress = True if compressed is None else compressed
    if export_path is None:
        export_path = _default_export_path(source, output)

    from .obfuscate import (
        compile_only_script,
        is_obfuscated,
        pack_protected_python,
        readable_source,
    )

    if is_obfuscated(level):
        stored = readable_source(level)
        if stored is None:
            # No local private key: pack the generated code as executable
            # bytecode. Keep the original encrypted payload intact so the
            # rebuilt level is protected by the original owner key.
            readable = _generate_code(
                level,
                source_label,
                str(export_path),
                bool(compress),
                False,
                strip_payload_data=False,
            )
            try:
                code = pack_protected_python(
                    readable, str(level.local_level.level_id)
                )
            except Exception:
                code = compile_only_script(level, str(export_path))
            if output is not None:
                with open(output, "w", encoding="utf-8") as handle:
                    handle.write(code)
            return code
        if use_stored:
            code = _rewrite_export_call(
                stored,
                str(export_path),
                bool(compress),
                export_obfuscate,
            )
            if output is not None:
                with open(output, "w", encoding="utf-8") as handle:
                    handle.write(code)
            return code

    code = _generate_code(
        level,
        source_label,
        str(export_path),
        bool(compress),
        export_obfuscate,
    )
    if output is not None:
        with open(output, "w", encoding="utf-8") as handle:
            handle.write(code)
    return code


def _generate_code(
    level: Exolvl,
    source_label: str,
    export_path: str,
    compress: bool,
    export_obfuscate: bool,
    strip_payload_data: bool = True,
) -> str:
    lines = [
        f"# Decompiled from {source_label}",
        "import exolvl",
        "import exopython as exo",
        "from exopython import scripts as exoscript, variables as exovar",
        "from exolvl import (",
        "    Brush, BrushGrid, BrushObject, Color, CsDateTime, Image, Layer,",
        "    Object, ObjectProperty, Pattern, Prefab, Theme, Vec2,",
        ")",
        "",
    ]
    level_name, init_settings = _level_init_settings(level)
    lines.append("settings = {")
    for key, expression in init_settings.items():
        lines.append(f"    {key!r}: {expression},")
    lines.append("}")
    lines.append(f"lvl = exo.init({level_name!r}, settings)")
    lines.append("")
    _emit_layers(level, lines)
    lines.append("")
    _emit_objects(level, lines)
    lines.append("")
    _emit_variables(level, lines)
    lines.append("")
    _emit_scripts(level, lines)
    _emit_extras(level, lines, strip_payload_data=strip_payload_data)
    lines.append("")
    export_call = f"lvl.export({export_path!r}, compress={compress!r}"
    if export_obfuscate:
        export_call += ", obfuscate=True"
    export_call += ")"
    lines.append(export_call)
    lines.append("")
    return "\n".join(lines)


__all__ = ["decompile"]
