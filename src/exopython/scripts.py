"""NovaScript builders for exopython.

Two ways to create a function::

    @exoscript.func
    def flash(target: exovar.ObjectSet, color: exovar.Color = "#00F5FF"):
        return exoscript.block().set_color(target, color, duration=0.15, wait=True)

or::

    flash = exoscript.function({"target": exovar.ObjectSet, "color": exovar.Color})
    flash.action("SetColor", target_objects="target", color="color", duration=0.15, wait=True)
"""

from __future__ import annotations

import inspect
from typing import Any, Optional

from exolvl.types.level import Object
from exolvl.types.primitives import Color as ColorValue
from exolvl.types.primitives import Vec2
from exolvl.types.script import (
    _ACTION_FIELDS,
    Action,
    ActionType,
    Activator,
    CallParameter,
    FunctionCall,
    NovaScript,
    NovaValue,
    Parameter,
    StaticType,
    Variable,
)

from . import variables as V
from ._context import get_level

_MISSING = object()
_FUNCTIONS: dict[int, "Function"] = {}


def reset_functions() -> None:
    """Forget functions registered for the previous level."""
    _FUNCTIONS.clear()
_fallback_script_id = 1000

_ACTION_SCHEMAS: dict[str, tuple[tuple[str, str], ...]] = {
    name: schema for name, schema in _ACTION_FIELDS.values()
}

_FIELD_TYPES = {
    "target_objects": V.ObjectSet,
    "position": V.Vector,
    "scale": V.Vector,
    "rotation": V.Float,
    "shortest_path": V.Bool,
    "global": V.Bool,
    "duration": V.Float,
    "easing": V.Easing,
    "color": V.Color,
    "channel": V.Int,
    "transparency": V.Float,
    "sprite": V.String,
    "text": V.String,
    "enabled": V.Bool,
    "damage": V.Float,
    "sound": V.Sound,
    "volume": V.Float,
    "pitch": V.Float,
    "looping": V.Bool,
    "fade_in": V.Float,
    "music": V.Music,
    "gravity": V.Vector,
    "velocity": V.Vector,
    "direction": V.Vector,
    "viewport_size": V.Vector,
    "strength": V.Float,
    "roughness": V.Float,
    "fade_out": V.Float,
    "type_": V.Transition,
    "time_scale": V.Float,
    "prefab": V.Prefab,
    "foreground": V.Bool,
    "count": V.Int,
    "frames": V.Int,
    "condition": V.Bool,
}

_FIELD_DEFAULTS = {
    "target_objects": [],
    "position": (0.0, 0.0),
    "scale": (1.0, 1.0),
    "rotation": 0.0,
    "shortest_path": True,
    "global": False,
    "duration": 0.0,
    "easing": 0,
    "color": ColorValue(0.0, 0.0, 0.0, 1.0),
    "channel": 0,
    "transparency": 1.0,
    "sprite": "",
    "text": "",
    "enabled": True,
    "damage": 0.0,
    "sound": 0,
    "volume": 1.0,
    "pitch": 1.0,
    "looping": False,
    "fade_in": 0.0,
    "music": 0,
    "gravity": (0.0, 0.0),
    "velocity": (0.0, 0.0),
    "direction": (0.0, 0.0),
    "viewport_size": (0.0, 0.0),
    "strength": 0.0,
    "roughness": 0.0,
    "fade_out": 0.0,
    "type_": 0,
    "time_scale": 1.0,
    "prefab": 0,
    "foreground": False,
    "count": 0,
    "frames": 0,
    "condition": False,
    "if_actions": [],
    "else_actions": [],
    "value": None,
    "variable": 0,
}


def _next_script_id(level: Any) -> int:
    global _fallback_script_id
    if level is not None:
        return max((script.script_id for script in level.level_data.nova_scripts), default=-1) + 1
    _fallback_script_id += 1
    return _fallback_script_id


def _resolve_marker(value: Any) -> V.Type:
    if isinstance(value, V.Type):
        return value
    if isinstance(value, StaticType):
        return V.TYPE_BY_STATIC[value]
    if isinstance(value, str):
        key = value.strip().split(".")[-1]
        if key in V.TYPE_BY_NAME:
            return V.TYPE_BY_NAME[key]
    if isinstance(value, int) and not isinstance(value, bool):
        try:
            return V.TYPE_BY_STATIC[StaticType(value)]
        except ValueError:
            pass
    raise TypeError(f"unknown script type: {value!r}")


def _infer_type(value: Any) -> V.Type:
    if value is inspect._empty or value is None:
        raise TypeError("annotate the parameter or give it a default value")
    if isinstance(value, V.Expr):
        return value.static_type
    if isinstance(value, bool):
        return V.Bool
    if isinstance(value, int):
        return V.Int
    if isinstance(value, float):
        return V.Float
    if isinstance(value, str):
        return V.String
    if isinstance(value, ColorValue):
        return V.Color
    if isinstance(value, Vec2):
        return V.Vector
    if isinstance(value, Object):
        return V.Object
    if isinstance(value, (list, tuple)):
        if len(value) == 2 and all(
            isinstance(item, (int, float)) and not isinstance(item, bool) for item in value
        ):
            return V.Vector
        return V.ObjectSet
    raise TypeError(f"cannot infer a script type from {value!r}")


def _resolve_type(annotation: Any, default: Any) -> V.Type:
    if isinstance(annotation, V.Type):
        return annotation
    if isinstance(annotation, StaticType):
        return V.TYPE_BY_STATIC[annotation]
    if isinstance(annotation, str):
        key = annotation.strip().split(".")[-1]
        if key in V.TYPE_BY_NAME:
            return V.TYPE_BY_NAME[key]
    if annotation is inspect._empty or annotation is None:
        return _infer_type(default)
    mapping = {
        bool: V.Bool,
        int: V.Int,
        float: V.Float,
        str: V.String,
        ColorValue: V.Color,
        Vec2: V.Vector,
        Object: V.Object,
    }
    marker = mapping.get(annotation)
    if marker is not None:
        return marker
    raise TypeError(f"unsupported parameter annotation: {annotation!r}")


def _to_nova(value: Any, marker: Optional[V.Type] = None) -> NovaValue:
    if isinstance(value, NovaValue):
        return value
    if isinstance(value, V.Expr):
        return value.to_nova()
    if marker is not None:
        return marker.to_nova(value)
    return V.coerce(value).to_nova()


def _make_action(name: str, wait: bool = False, closed: bool = False, **fields: Any) -> Action:
    try:
        schema = _ACTION_SCHEMAS[name]
    except KeyError as exc:
        known = ", ".join(sorted(_ACTION_SCHEMAS))
        raise ValueError(f"unknown action {name!r}; known actions: {known}") from exc

    coerced: dict[str, Any] = {}
    for field, spec in schema:
        value = fields.get(field, _MISSING)
        if value is _MISSING:
            if field in _FIELD_DEFAULTS:
                value = _FIELD_DEFAULTS[field]
            else:
                raise TypeError(f"action {name!r} requires field {field!r}")
        if spec == "i32":
            coerced[field] = int(value)
        elif spec == "actions":
            if isinstance(value, Block):
                value = value.actions
            coerced[field] = list(value)
        elif spec == "function":
            if not isinstance(value, FunctionCall):
                raise TypeError(f"action {name!r} expects a FunctionCall for {field!r}")
            coerced[field] = value
        elif spec == "opt_nova":
            coerced[field] = None if value is None else _to_nova(value, _FIELD_TYPES.get(field))
        elif spec == "nova":
            coerced[field] = _to_nova(value, _FIELD_TYPES.get(field))
        else:
            raise AssertionError(f"unknown field spec: {spec}")
    return Action(
        closed=bool(closed),
        wait=bool(wait),
        action_type=ActionType.create(name, **coerced),
    )


class Function:
    """A function script created by :func:`func` or :func:`function`."""

    def __init__(self, name: str, script: NovaScript, parameters: list[Parameter]) -> None:
        self.name = name
        self.script = script
        self.parameters = parameters
        _FUNCTIONS[script.script_id] = self

    def attach_to(self, level: Any) -> None:
        if level is None:
            return
        if any(script is self.script for script in level.level_data.nova_scripts):
            return
        existing = {
            script.script_id for script in level.level_data.nova_scripts
        }
        if self.script.script_id in existing:
            old_id = self.script.script_id
            self.script.script_id = max(existing, default=-1) + 1
            if _FUNCTIONS.get(old_id) is self:
                del _FUNCTIONS[old_id]
            _FUNCTIONS[self.script.script_id] = self
        level.level_data.nova_scripts.append(self.script)

    @property
    def params(self) -> dict[str, V.Param]:
        """Parameter proxies keyed by name, for use in :meth:`action`."""
        return {
            parameter.name: V.Param(
                parameter.name,
                V.TYPE_BY_STATIC.get(parameter.static_type, V.Float),
                parameter.parameter_id,
            )
            for parameter in self.parameters
        }

    def param(self, name: str) -> V.Param:
        return self.params[name]

    def action(self, name: str, settings: Any = None, wait: bool = False, **fields: Any) -> "Function":
        """Append an action to this function script.

        Settings may be passed as a dict or as keyword arguments. String field
        values that match a parameter name are replaced by that parameter, so
        ``action("SetColor", {"target_objects": "target", "color": "color"})``
        and ``action("SetColor", target_objects="target", color="color")``
        both work.
        """
        if isinstance(settings, dict):
            merged = dict(settings)
            merged.update(fields)
        elif settings is None:
            merged = dict(fields)
        else:
            wait = bool(settings)
            merged = dict(fields)
        if "wait" in merged:
            wait = bool(merged.pop("wait"))
        parameter_names = {parameter.name for parameter in self.parameters}
        resolved = {
            key: (self.param(value) if isinstance(value, str) and value in parameter_names else value)
            for key, value in merged.items()
        }
        self.script.actions.append(_make_action(name, wait=wait, **resolved))
        return self

    def pack(self, level: Any = None) -> NovaScript:
        target = level if level is not None else get_level(required=True)
        self.attach_to(target)
        return self.script

    def __repr__(self) -> str:
        return f"<exoscript function {self.name!r}>"


def func(fn: Any = None, *, name: Optional[str] = None) -> Any:
    """Decorator: build a function script from a Python function body."""

    def decorator(function_fn: Any) -> Function:
        signature = inspect.signature(function_fn)
        parameters: list[Parameter] = []
        proxies: list[V.Param] = []
        for index, (parameter_name, parameter) in enumerate(signature.parameters.items()):
            marker = _resolve_type(parameter.annotation, parameter.default)
            if parameter.default is inspect._empty:
                default_nova = marker.to_nova()
            else:
                default_nova = marker.to_nova(parameter.default)
            parameters.append(Parameter(index, parameter_name, marker.static_type, default_nova))
            proxies.append(V.Param(parameter_name, marker, index))

        result = function_fn(*proxies)
        if not isinstance(result, Block):
            raise TypeError(f"@func {function_fn.__name__} must return exoscript.block()")

        level = get_level()
        script_name = name or function_fn.__name__
        script = NovaScript(
            script_id=_next_script_id(level),
            script_name=script_name,
            is_function=True,
            condition=V.Bool.to_nova(True),
            parameters=parameters,
            actions=result.actions,
        )
        function = Function(script_name, script, parameters)
        if level is not None:
            function.attach_to(level)
        return function

    return decorator(fn) if fn is not None else decorator


def function(arguments: Any = None, name: Optional[str] = None, **kwargs: Any) -> Function:
    """Second way to create a function: ``function({"arg": exovar.Int})``.

    ``function("name")`` also works and creates a function with no parameters.
    """
    if isinstance(arguments, str):
        name = arguments
        arguments = {}
    if arguments is None:
        arguments = {}
    if not isinstance(arguments, dict):
        raise TypeError("function() expects a dict of parameter name -> type")
    arguments = dict(arguments)
    arguments.update(kwargs)
    parameters: list[Parameter] = []
    for index, (argument_name, marker_value) in enumerate(arguments.items()):
        if isinstance(marker_value, tuple) and len(marker_value) == 2:
            marker = _resolve_marker(marker_value[0])
            default_nova = marker.to_nova(marker_value[1])
        else:
            marker = _resolve_marker(marker_value)
            default_nova = marker.to_nova()
        parameters.append(Parameter(index, argument_name, marker.static_type, default_nova))
    level = get_level()
    script = NovaScript(
        script_id=_next_script_id(level),
        script_name=name or "function",
        is_function=True,
        condition=V.Bool.to_nova(True),
        parameters=parameters,
    )
    result = Function(script.script_name, script, parameters)
    if level is not None:
        result.attach_to(level)
    return result


class Block:
    """A chainable list of actions."""

    def __init__(self) -> None:
        self.actions: list[Action] = []

    def _add(self, name: str, wait: bool = False, closed: bool = False, **fields: Any) -> "Block":
        self.actions.append(_make_action(name, wait=wait, closed=closed, **fields))
        return self

    def action(self, name: str, wait: bool = False, closed: bool = False, **fields: Any) -> "Block":
        return self._add(name, wait=wait, closed=closed, **fields)

    def move(
        self,
        target_objects: Any,
        position: Any,
        duration: float = 0.0,
        global_: bool = False,
        easing: Any = 0,
        wait: bool = False,
    ) -> "Block":
        return self._add(
            "Move",
            wait=wait,
            target_objects=target_objects,
            position=position,
            **{"global": global_},
            duration=duration,
            easing=easing,
        )

    def scale(
        self,
        target_objects: Any,
        scale: Any,
        duration: float = 0.0,
        easing: Any = 0,
        wait: bool = False,
    ) -> "Block":
        return self._add(
            "Scale",
            wait=wait,
            target_objects=target_objects,
            scale=scale,
            duration=duration,
            easing=easing,
        )

    def rotate(
        self,
        target_objects: Any,
        rotation: Any,
        shortest_path: bool = True,
        global_: bool = False,
        duration: float = 0.0,
        easing: Any = 0,
        wait: bool = False,
    ) -> "Block":
        return self._add(
            "Rotate",
            wait=wait,
            target_objects=target_objects,
            rotation=rotation,
            shortest_path=shortest_path,
            **{"global": global_},
            duration=duration,
            easing=easing,
        )

    def set_color(
        self,
        target_objects: Any,
        color: Any,
        duration: float = 0.0,
        channel: int = 0,
        easing: Any = 0,
        wait: bool = False,
    ) -> "Block":
        return self._add(
            "SetColor",
            wait=wait,
            target_objects=target_objects,
            color=color,
            channel=channel,
            duration=duration,
            easing=easing,
        )

    def set_transparency(
        self,
        target_objects: Any,
        transparency: Any,
        channel: int = 0,
        duration: float = 0.0,
        easing: Any = 0,
        wait: bool = False,
    ) -> "Block":
        return self._add(
            "SetTransparency",
            wait=wait,
            target_objects=target_objects,
            transparency=transparency,
            channel=channel,
            duration=duration,
            easing=easing,
        )

    def set_text(self, target_objects: Any, text: Any, wait: bool = False) -> "Block":
        return self._add("SetText", wait=wait, target_objects=target_objects, text=text)

    def set_sprite(self, target_objects: Any, sprite: Any, wait: bool = False) -> "Block":
        return self._add("SetSprite", wait=wait, target_objects=target_objects, sprite=sprite)

    def set_enabled(self, target_objects: Any, enabled: Any = True, wait: bool = False) -> "Block":
        return self._add("SetEnabled", wait=wait, target_objects=target_objects, enabled=enabled)

    def activate(self, target_objects: Any, wait: bool = False) -> "Block":
        return self._add("Activate", wait=wait, target_objects=target_objects)

    def deactivate(self, target_objects: Any, wait: bool = False) -> "Block":
        return self._add("Deactivate", wait=wait, target_objects=target_objects)

    def kill(self, target_objects: Any, wait: bool = False) -> "Block":
        return self._add("Kill", wait=wait, target_objects=target_objects)

    def damage(self, target_objects: Any, damage: Any = 1.0, wait: bool = False) -> "Block":
        return self._add("Damage", wait=wait, target_objects=target_objects, damage=damage)

    def set_var(self, variable: V.Var, value: Any, wait: bool = False) -> "Block":
        if isinstance(value, NovaValue):
            nova = value
        elif isinstance(value, V.Expr):
            nova = value.to_nova()
        else:
            nova = variable.static_type.to_nova(value)
        return self._add("SetVariable", wait=wait, variable=variable.variable_id, value=nova)

    def reset_var(self, variable: V.Var, wait: bool = False) -> "Block":
        return self._add("ResetVariable", wait=wait, variable=variable.variable_id)

    def set_var_over_time(
        self,
        variable: V.Var,
        value: Any,
        duration: float = 1.0,
        easing: Any = 0,
        wait: bool = False,
    ) -> "Block":
        if isinstance(value, NovaValue):
            nova = value
        elif isinstance(value, V.Expr):
            nova = value.to_nova()
        else:
            nova = variable.static_type.to_nova(value)
        return self._add(
            "SetVariableOverTime",
            wait=wait,
            variable=variable.variable_id,
            value=nova,
            duration=duration,
            easing=easing,
        )

    def call(
        self,
        function: Function,
        *args: Any,
        wait: bool = False,
        closed: bool = False,
        **kwargs: Any,
    ) -> "Block":
        return self._add(
            "RunFunction",
            wait=wait,
            closed=closed,
            function=_build_function_call(function, args, kwargs),
        )

    def call_id(
        self,
        script_id: int,
        params: Any = (),
        wait: bool = False,
        closed: bool = False,
    ) -> "Block":
        """Call a function script by id, preserving raw parameter ids."""
        call = FunctionCall(
            int(script_id),
            [
                CallParameter(int(parameter_id), _to_nova(value))
                for parameter_id, value in params
            ],
        )
        return self._add("RunFunction", wait=wait, closed=closed, function=call)

    def repeat(
        self,
        count: Any,
        block: "Block",
        wait: bool = False,
        closed: bool = False,
    ) -> "Block":
        return self._add("Repeat", wait=wait, closed=closed, actions=block.actions, count=count)

    def repeat_while(
        self,
        condition: Any,
        block: "Block",
        wait: bool = False,
        closed: bool = False,
    ) -> "Block":
        return self._add(
            "RepeatWhile",
            wait=wait,
            closed=closed,
            actions=block.actions,
            condition=condition,
        )

    def if_(
        self,
        condition: Any,
        if_block: "Block",
        else_block: Optional["Block"] = None,
        wait: bool = False,
        closed: bool = False,
    ) -> "Block":
        return self._add(
            "ConditionBlock",
            wait=wait,
            closed=closed,
            condition=condition,
            if_actions=if_block.actions,
            else_actions=else_block.actions if else_block is not None else [],
        )

    def wait(self, duration: Any, wait: bool = False) -> "Block":
        return self._add("Wait", wait=wait, duration=duration)

    def wait_frames(self, frames: Any, wait: bool = False) -> "Block":
        return self._add("WaitFrames", wait=wait, frames=frames)

    def play_sound(
        self,
        sound: Any,
        volume: Any = 1.0,
        pitch: Any = 1.0,
        looping: Any = False,
        fade_in: Any = 0.0,
        wait: bool = False,
    ) -> "Block":
        return self._add(
            "PlaySound",
            wait=wait,
            sound=sound,
            volume=volume,
            pitch=pitch,
            looping=looping,
            fade_in=fade_in,
        )

    def play_music(
        self,
        music: Any,
        volume: Any = 1.0,
        pitch: Any = 1.0,
        wait: bool = False,
    ) -> "Block":
        return self._add("PlayMusic", wait=wait, music=music, volume=volume, pitch=pitch)

    def set_gravity(self, target_objects: Any, gravity: Any, wait: bool = False) -> "Block":
        return self._add("SetGravity", wait=wait, target_objects=target_objects, gravity=gravity)

    def set_velocity(self, target_objects: Any, velocity: Any, wait: bool = False) -> "Block":
        return self._add("SetVelocity", wait=wait, target_objects=target_objects, velocity=velocity)

    def set_direction(self, target_objects: Any, direction: Any, wait: bool = False) -> "Block":
        return self._add("SetDirection", wait=wait, target_objects=target_objects, direction=direction)

    def reset_object(self, target_objects: Any, wait: bool = False) -> "Block":
        return self._add("ResetObject", wait=wait, target_objects=target_objects)

    def set_secondary_color(
        self,
        target_objects: Any,
        color: Any,
        duration: float = 0.0,
        easing: Any = 0,
        wait: bool = False,
    ) -> "Block":
        return self._add(
            "SetSecondaryColor",
            wait=wait,
            target_objects=target_objects,
            color=color,
            duration=duration,
            easing=easing,
        )

    def set_secondary_transparency(
        self,
        target_objects: Any,
        transparency: Any,
        duration: float = 0.0,
        easing: Any = 0,
        wait: bool = False,
    ) -> "Block":
        return self._add(
            "SetSecondaryTransparency",
            wait=wait,
            target_objects=target_objects,
            transparency=transparency,
            duration=duration,
            easing=easing,
        )

    def set_border_color(
        self,
        target_objects: Any,
        color: Any,
        duration: float = 0.0,
        easing: Any = 0,
        wait: bool = False,
    ) -> "Block":
        return self._add(
            "SetBorderColor",
            wait=wait,
            target_objects=target_objects,
            color=color,
            duration=duration,
            easing=easing,
        )

    def set_border_transparency(
        self,
        target_objects: Any,
        transparency: Any,
        duration: float = 0.0,
        easing: Any = 0,
        wait: bool = False,
    ) -> "Block":
        return self._add(
            "SetBorderTransparency",
            wait=wait,
            target_objects=target_objects,
            transparency=transparency,
            duration=duration,
            easing=easing,
        )

    def rotate_around(
        self,
        target_objects: Any,
        pivot: Any,
        rotation: Any,
        global_: bool = True,
        rotate_target: bool = True,
        duration: float = 0.0,
        easing: Any = 0,
        wait: bool = False,
    ) -> "Block":
        return self._add(
            "RotateAround",
            wait=wait,
            target_objects=target_objects,
            pivot=pivot,
            rotation=rotation,
            **{"global": global_},
            rotate_target=rotate_target,
            duration=duration,
            easing=easing,
        )

    def camera_follow_player(self, wait: bool = False) -> "Block":
        return self._add("CameraFollowPlayer", wait=wait)

    def camera_zoom_reset(
        self,
        duration: float = 0.0,
        easing: Any = 0,
        wait: bool = False,
    ) -> "Block":
        return self._add("CameraZoomReset", wait=wait, duration=duration, easing=easing)

    def camera_offset(
        self,
        offset: Any,
        duration: float = 0.0,
        easing: Any = 0,
        wait: bool = False,
    ) -> "Block":
        return self._add(
            "CameraOffset",
            wait=wait,
            offset=offset,
            duration=duration,
            easing=easing,
        )

    def camera_offset_reset(
        self,
        duration: float = 0.0,
        easing: Any = 0,
        wait: bool = False,
    ) -> "Block":
        return self._add(
            "CameraOffsetReset",
            wait=wait,
            duration=duration,
            easing=easing,
        )

    def set_cinematic(self, enabled: Any, wait: bool = False) -> "Block":
        return self._add("SetCinematic", wait=wait, enabled=enabled)

    def set_input_enabled(self, enabled: Any, wait: bool = False) -> "Block":
        return self._add("SetInputEnabled", wait=wait, enabled=enabled)

    def set_timer_enabled(self, enabled: Any, wait: bool = False) -> "Block":
        return self._add("SetTimerEnabled", wait=wait, enabled=enabled)

    def game_text(
        self,
        text: Any,
        duration: float = 2.0,
        wait: bool = False,
    ) -> "Block":
        return self._add("GameTextShow", wait=wait, text=text, duration=duration)

    def dialogue_show(
        self,
        text: Any,
        position: Any = (0.0, 0.0),
        reverse_direction: Any = False,
        duration: float = 3.0,
        wait: bool = False,
    ) -> "Block":
        return self._add(
            "DialogueShow",
            wait=wait,
            text=text,
            position=position,
            reverse_direction=reverse_direction,
            duration=duration,
        )

    def stop_script(self, script: Any, wait: bool = False) -> "Block":
        return self._add("StopScript", wait=wait, script=script)

    def repeat_for_each(
        self,
        target_objects: Any,
        block: "Block",
        wait: bool = True,
        closed: bool = False,
    ) -> "Block":
        return self._add(
            "RepeatForEachObject",
            wait=wait,
            closed=closed,
            actions=block.actions,
            target_objects=target_objects,
        )

    def stop_sound(
        self,
        sound_instance: Any,
        fade_out: float = 0.0,
        wait: bool = False,
    ) -> "Block":
        return self._add(
            "StopSound",
            wait=wait,
            sound_instance=sound_instance,
            fade_out=fade_out,
        )

    def play_particles(self, target_objects: Any, wait: bool = False) -> "Block":
        return self._add(
            "PlayParticleSystem",
            wait=wait,
            target_objects=target_objects,
        )

    def stop_particles(
        self,
        target_objects: Any,
        clear: Any = False,
        wait: bool = False,
    ) -> "Block":
        return self._add(
            "StopParticleSystem",
            wait=wait,
            target_objects=target_objects,
            clear=clear,
        )

    def create_object(
        self,
        prefab: Any,
        position: Any = (0.0, 0.0),
        foreground: Any = False,
        wait: bool = False,
    ) -> "Block":
        return self.object_create(prefab, position, foreground, wait=wait)

    def delete_object(self, target_objects: Any, wait: bool = False) -> "Block":
        return self.object_delete(target_objects, wait=wait)

    def run_script(self, script: Any, wait: bool = False) -> "Block":
        return self._add("RunScript", wait=wait, script=script)

    def raw_action(
        self,
        action_id: int,
        *fields: Any,
        wait: bool = False,
        closed: bool = False,
    ) -> "Block":
        try:
            name, schema = _ACTION_FIELDS[int(action_id)]
        except KeyError as exc:
            raise ValueError(f"unknown action id: {action_id}") from exc
        if len(fields) != len(schema):
            raise TypeError(
                f"action {name!r} expects {len(schema)} field(s), got {len(fields)}"
            )
        return self._add(
            name,
            wait=wait,
            closed=closed,
            **{field: value for (field, _), value in zip(schema, fields)},
        )

    def if_else(
        self,
        condition: Any,
        if_block: "Block",
        else_block: Optional["Block"] = None,
        wait: bool = True,
        closed: bool = False,
    ) -> "Block":
        return self.if_(condition, if_block, else_block, wait=wait, closed=closed)

    def camera_pan(
        self,
        position: Any,
        duration: float = 0.0,
        easing: Any = 0,
        wait: bool = False,
    ) -> "Block":
        return self._add("CameraPan", wait=wait, position=position, duration=duration, easing=easing)

    def camera_zoom(
        self,
        viewport_size: Any,
        duration: float = 0.0,
        easing: Any = 0,
        wait: bool = False,
    ) -> "Block":
        return self._add(
            "CameraZoom",
            wait=wait,
            viewport_size=viewport_size,
            duration=duration,
            easing=easing,
        )

    def camera_shake(
        self,
        strength: Any = 1.0,
        roughness: Any = 1.0,
        fade_in: Any = 0.0,
        fade_out: Any = 0.0,
        duration: Any = 1.0,
        wait: bool = False,
    ) -> "Block":
        return self._add(
            "CameraShake",
            wait=wait,
            strength=strength,
            roughness=roughness,
            fade_in=fade_in,
            fade_out=fade_out,
            duration=duration,
        )

    def game_finish(self, wait: bool = False) -> "Block":
        return self._add("GameFinish", wait=wait)

    def object_create(
        self,
        prefab: Any,
        position: Any,
        foreground: Any = False,
        wait: bool = False,
    ) -> "Block":
        return self._add(
            "ObjectCreate",
            wait=wait,
            prefab=prefab,
            position=position,
            foreground=foreground,
        )

    def object_delete(self, target_objects: Any, wait: bool = False) -> "Block":
        return self._add("ObjectDelete", wait=wait, target_objects=target_objects)

    def transition_in(
        self,
        type_: Any,
        color: Any,
        duration: float = 0.5,
        easing: Any = 0,
        wait: bool = False,
    ) -> "Block":
        return self._add(
            "TransitionIn",
            wait=wait,
            type_=type_,
            color=color,
            duration=duration,
            easing=easing,
        )

    def transition_out(
        self,
        type_: Any,
        color: Any,
        duration: float = 0.5,
        easing: Any = 0,
        wait: bool = False,
    ) -> "Block":
        return self._add(
            "TransitionOut",
            wait=wait,
            type_=type_,
            color=color,
            duration=duration,
            easing=easing,
        )

    def time_scale(
        self,
        time_scale: Any,
        duration: float = 0.0,
        easing: Any = 0,
        wait: bool = False,
    ) -> "Block":
        return self._add(
            "TimeScale",
            wait=wait,
            time_scale=time_scale,
            duration=duration,
            easing=easing,
        )

    def set_world_gravity(self, gravity: Any, wait: bool = False) -> "Block":
        return self._add("SetWorldGravity", wait=wait, gravity=gravity)


def _build_function_call(function: Function, args: tuple[Any, ...], kwargs: dict[str, Any]) -> FunctionCall:
    if not isinstance(function, Function):
        raise TypeError("call() expects a function decorated with @exoscript.func")
    if len(args) > len(function.parameters):
        raise TypeError(
            f"{function.name} takes {len(function.parameters)} arguments, got {len(args)}"
        )
    level = get_level()
    if level is not None:
        function.attach_to(level)

    call_parameters: list[CallParameter] = []
    for index, parameter in enumerate(function.parameters):
        if index < len(args):
            value = args[index]
            provided = True
        elif parameter.name in kwargs:
            value = kwargs[parameter.name]
            provided = True
        else:
            value = _MISSING
            provided = False
        if provided:
            marker = V.TYPE_BY_STATIC.get(parameter.static_type, V.Float)
            nova = _to_nova(value, marker)
        else:
            nova = parameter.default_value
        call_parameters.append(CallParameter(parameter.parameter_id, nova))
    return FunctionCall(function.script.script_id, call_parameters)


def _attach_functions(action: Action, level: Any) -> None:
    for value in action.action_type.fields.values():
        if isinstance(value, FunctionCall):
            function = _FUNCTIONS.get(value.id)
            if function is not None:
                function.attach_to(level)
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, Action):
                    _attach_functions(item, level)


class ScriptBuilder:
    """A chainable builder for a NovaScript."""

    def __init__(
        self,
        name: str,
        level: Any = None,
        *,
        is_function: bool = False,
        activation_count: int = 0,
        condition: Any = True,
        script_id: Optional[int] = None,
    ) -> None:
        self._level = level
        self._script = NovaScript(
            script_id=_next_script_id(level) if script_id is None else int(script_id),
            script_name=str(name),
            is_function=bool(is_function),
            activation_count=int(activation_count),
            condition=_to_nova(condition, V.Bool),
        )

    @property
    def nova_script(self) -> NovaScript:
        return self._script

    def on(self, activator_type: int, *parameters: Any) -> "ScriptBuilder":
        self._script.activation_list.append(
            Activator(int(activator_type), [_to_nova(parameter) for parameter in parameters])
        )
        return self

    def activation_count(self, count: int) -> "ScriptBuilder":
        self._script.activation_count = int(count)
        return self

    def condition(self, value: Any) -> "ScriptBuilder":
        self._script.condition = _to_nova(value, V.Bool)
        return self

    def repeat(
        self,
        count: Any,
        block: Block,
        wait: bool = False,
        closed: bool = False,
    ) -> "ScriptBuilder":
        self._script.actions.append(
            _make_action("Repeat", wait=wait, closed=closed, actions=block.actions, count=count)
        )
        return self

    def repeat_while(
        self,
        condition: Any,
        block: Block,
        wait: bool = False,
        closed: bool = False,
    ) -> "ScriptBuilder":
        self._script.actions.append(
            _make_action(
                "RepeatWhile",
                wait=wait,
                closed=closed,
                actions=block.actions,
                condition=condition,
            )
        )
        return self

    def if_(
        self,
        condition: Any,
        if_block: Block,
        else_block: Optional[Block] = None,
        wait: bool = False,
        closed: bool = False,
    ) -> "ScriptBuilder":
        self._script.actions.append(
            _make_action(
                "ConditionBlock",
                wait=wait,
                closed=closed,
                condition=condition,
                if_actions=if_block.actions,
                else_actions=else_block.actions if else_block is not None else [],
            )
        )
        return self

    def action(
        self,
        name: str,
        wait: bool = False,
        closed: bool = False,
        **fields: Any,
    ) -> "ScriptBuilder":
        self._script.actions.append(_make_action(name, wait=wait, closed=closed, **fields))
        return self

    def var(self, name: str, static_type: Any = "int", initial: Any = 0) -> V.Var:
        marker = _resolve_marker(static_type)
        variable = V.local_var(name, marker, initial)
        used = {item.variable_id for item in self._script.variables}
        if variable.variable_id in used:
            variable.variable.variable_id = max(used, default=-1) + 1
            variable.variable_id = variable.variable.variable_id
        self._script.variables.append(variable.variable)
        return variable

    def param(
        self,
        name: str,
        static_type: Any,
        default: Any = None,
        *,
        parameter_id: Optional[int] = None,
    ) -> Parameter:
        marker = _resolve_marker(static_type)
        if parameter_id is None:
            parameter_id = max(
                (parameter.parameter_id for parameter in self._script.parameters),
                default=-1,
            ) + 1
        default_nova = _to_nova(default, marker) if default is not None else marker.to_nova()
        parameter = Parameter(int(parameter_id), str(name), marker.static_type, default_nova)
        self._script.parameters.append(parameter)
        return parameter

    def local(
        self,
        name: str,
        static_type: Any,
        initial: Any = 0,
        *,
        variable_id: Optional[int] = None,
    ) -> Variable:
        marker = _resolve_marker(static_type)
        variable = V.local_var(name, marker, initial)
        if variable_id is not None:
            variable.variable.variable_id = int(variable_id)
            variable.variable_id = int(variable_id)
        used = {item.variable_id for item in self._script.variables}
        if variable.variable_id in used:
            variable.variable.variable_id = max(used, default=-1) + 1
            variable.variable_id = variable.variable.variable_id
        self._script.variables.append(variable.variable)
        return variable.variable

    def pack(self, level: Any = None) -> NovaScript:
        target = level if level is not None else (self._level or get_level(required=True))
        existing = {
            script.script_id for script in target.level_data.nova_scripts
        }
        if self._script.script_id in existing and not any(
            script is self._script for script in target.level_data.nova_scripts
        ):
            self._script.script_id = max(existing, default=-1) + 1
        for action in self._script.actions:
            _attach_functions(action, target)
        if not any(script is self._script for script in target.level_data.nova_scripts):
            target.level_data.nova_scripts.append(self._script)
        return self._script


def create(
    name: str,
    *,
    is_function: bool = False,
    activation_count: int = 0,
    condition: Any = True,
    script_id: Optional[int] = None,
) -> ScriptBuilder:
    """Start a new script. Pass ``is_function=True`` for a function script."""
    return ScriptBuilder(
        name,
        get_level(),
        is_function=is_function,
        activation_count=activation_count,
        condition=condition,
        script_id=script_id,
    )


def block() -> Block:
    """Start a new block of actions."""
    return Block()


__all__ = [
    "Action",
    "ActionType",
    "Block",
    "Function",
    "ScriptBuilder",
    "block",
    "create",
    "func",
    "function",
]
