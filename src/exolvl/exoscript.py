"""High-level NovaScript builders.

Example::

    from exolvl import exoscript

    script = exoscript.Script("demo", level=level)
    script.action("Wait", duration=1.5).pack()
    script.pack()
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from .types.primitives import Color, Vec2
from .types.script import (
    _ACTION_FIELDS,
    Action,
    ActionType,
    Activator,
    CallParameter,
    DynamicType,
    FunctionCall,
    NovaScript,
    NovaValue,
    Parameter,
    StaticType,
    Variable,
)

_ACTION_SCHEMAS: dict[str, tuple[tuple[str, str], ...]] = {
    name: schema for name, schema in _ACTION_FIELDS.values()
}


def _next_id(ids: Any) -> int:
    return max(ids, default=-1) + 1


def nova(value: Any, dynamic_type: Optional[DynamicType] = None) -> NovaValue:
    """Convert a plain Python value to a :class:`NovaValue`."""
    if isinstance(value, NovaValue):
        return value
    if isinstance(value, bool):
        return NovaValue.new_bool(value, dynamic_type or DynamicType.BoolConstant)
    if isinstance(value, int):
        return NovaValue.new_int(value, dynamic_type or DynamicType.IntConstant)
    if isinstance(value, float):
        return NovaValue.new_float(value, dynamic_type or DynamicType.FloatConstant)
    if isinstance(value, str):
        return NovaValue.new_string(value, dynamic_type or DynamicType.StringConstant)
    if isinstance(value, Color):
        return NovaValue.new_color(value, dynamic_type or DynamicType.ColorConstant)
    if isinstance(value, Vec2):
        return NovaValue.new_vector(value, dynamic_type or DynamicType.VectorConstant)
    if isinstance(value, (tuple, list)):
        if len(value) == 2 and all(
            isinstance(item, (int, float)) and not isinstance(item, bool) for item in value
        ):
            return NovaValue.new_vector(
                Vec2(float(value[0]), float(value[1])),
                dynamic_type or DynamicType.VectorConstant,
            )
        return NovaValue.new_int_list(
            [int(item) for item in value],
            dynamic_type or DynamicType.ObjectSetConstant,
        )
    raise TypeError(f"cannot convert {value!r} to a NovaValue")


value = nova


def bool_(value: bool = True, dynamic_type: DynamicType = DynamicType.BoolConstant) -> NovaValue:
    return NovaValue.new_bool(value, dynamic_type)


def int_(value: int = 0, dynamic_type: DynamicType = DynamicType.IntConstant) -> NovaValue:
    return NovaValue.new_int(value, dynamic_type)


def float_(value: float = 0.0, dynamic_type: DynamicType = DynamicType.FloatConstant) -> NovaValue:
    return NovaValue.new_float(value, dynamic_type)


def string(value: str = "", dynamic_type: DynamicType = DynamicType.StringConstant) -> NovaValue:
    return NovaValue.new_string(value, dynamic_type)


def color(value: Any, dynamic_type: DynamicType = DynamicType.ColorConstant) -> NovaValue:
    if not isinstance(value, Color):
        value = Color(*(float(component) for component in value))
    return NovaValue.new_color(value, dynamic_type)


def vector(value: Any, dynamic_type: DynamicType = DynamicType.VectorConstant) -> NovaValue:
    if not isinstance(value, Vec2):
        value = Vec2(float(value[0]), float(value[1]))
    return NovaValue.new_vector(value, dynamic_type)


def object_set(value: Any, dynamic_type: DynamicType = DynamicType.ObjectSetConstant) -> NovaValue:
    return NovaValue.new_int_list([int(item) for item in value], dynamic_type)


def _static_type(value: Any) -> StaticType:
    if isinstance(value, StaticType):
        return value
    if isinstance(value, bool):
        raise TypeError("static type cannot be a bool")
    if isinstance(value, int):
        return StaticType(value)
    if isinstance(value, str):
        wanted = value.strip().lower()
        for member in StaticType:
            if member.name.lower() == wanted:
                return member
        raise ValueError(f"unknown static type: {value!r}")
    raise TypeError(f"cannot convert {value!r} to a StaticType")


def _unwrap_action(value: Any) -> Action:
    if isinstance(value, ActionBuilder):
        return value.action
    if isinstance(value, Action):
        return value
    raise TypeError(f"expected an Action, got {type(value).__name__}")


def _coerce_function(value: Any) -> FunctionCall:
    if isinstance(value, FunctionCall):
        return value
    if isinstance(value, Mapping):
        function_id = int(value.get("id", 0))
        parameters = value.get("parameters", [])
        if isinstance(parameters, Mapping):
            call_parameters = [
                CallParameter(int(parameter_id), nova(parameter_value))
                for parameter_id, parameter_value in parameters.items()
            ]
        else:
            call_parameters = []
            for item in parameters:
                if isinstance(item, CallParameter):
                    call_parameters.append(item)
                elif isinstance(item, (tuple, list)) and len(item) == 2:
                    call_parameters.append(CallParameter(int(item[0]), nova(item[1])))
                else:
                    raise TypeError(f"invalid function parameter: {item!r}")
        return FunctionCall(function_id, call_parameters)
    raise TypeError(f"cannot convert {value!r} to a FunctionCall")


def _coerce_field(spec: str, value: Any) -> Any:
    if spec == "nova":
        return nova(value)
    if spec == "opt_nova":
        return None if value is None else nova(value)
    if spec == "i32":
        return int(value)
    if spec == "actions":
        if isinstance(value, (ActionBuilder, Action)):
            return [_unwrap_action(value)]
        return [_unwrap_action(item) for item in value]
    if spec == "function":
        return _coerce_function(value)
    raise AssertionError(f"unknown action field spec: {spec}")


class ActionBuilder:
    """A chainable builder for a single NovaScript action."""

    def __init__(self, script: "Script", action: Action) -> None:
        self._script = script
        self.action = action
        self._packed = False

    def pack(self) -> Action:
        """Add the action to the parent script and return it."""
        if self._packed:
            raise RuntimeError("action is already packed")
        self._script.nova_script.actions.append(self.action)
        self._packed = True
        return self.action


class Script:
    """A chainable builder for a NovaScript."""

    def __init__(
        self,
        name: str = "script",
        level: Any = None,
        *,
        script_id: Optional[int] = None,
        is_function: bool = False,
    ) -> None:
        self._level = level
        if script_id is None:
            if level is not None:
                script_id = _next_id(script.script_id for script in level.level_data.nova_scripts)
            else:
                script_id = 0
        self._script = NovaScript(
            script_id=int(script_id),
            script_name=str(name),
            is_function=bool(is_function),
        )
        self._packed = False

    @property
    def nova_script(self) -> NovaScript:
        """The underlying :class:`NovaScript`."""
        return self._script

    def condition(self, value: Any) -> "Script":
        """Set the activation condition."""
        self._script.condition = nova(value)
        return self

    def action(self, name: str, **fields: Any) -> ActionBuilder:
        """Start an action by name; finish it with :meth:`ActionBuilder.pack`."""
        try:
            schema = _ACTION_SCHEMAS[name]
        except KeyError as exc:
            known = ", ".join(sorted(_ACTION_SCHEMAS))
            raise ValueError(f"unknown action {name!r}; known actions: {known}") from exc
        spec_map = dict(schema)
        missing = [field for field, _ in schema if field not in fields]
        if missing:
            raise TypeError(f"action {name!r} is missing fields: {', '.join(missing)}")
        extra = [field for field in fields if field not in spec_map]
        if extra:
            raise TypeError(f"action {name!r} got unexpected fields: {', '.join(extra)}")
        coerced = {field: _coerce_field(spec_map[field], item) for field, item in fields.items()}
        return ActionBuilder(self, Action(action_type=ActionType.create(name, **coerced)))

    def parameter(self, name: str, static_type: Any = "float", default: Any = 0.0) -> "Script":
        """Declare a function parameter."""
        parameter_id = _next_id(parameter.parameter_id for parameter in self._script.parameters)
        self._script.parameters.append(
            Parameter(parameter_id, str(name), _static_type(static_type), nova(default))
        )
        return self

    def variable(self, name: str, static_type: Any = "int", initial: Any = 0) -> "Script":
        """Declare a script variable."""
        variable_id = _next_id(variable.variable_id for variable in self._script.variables)
        self._script.variables.append(
            Variable(
                variable_id,
                str(name),
                _static_type(static_type),
                b"\x00\x00\x00\x00",
                nova(initial),
            )
        )
        return self

    def activator(self, activator_type: int, *parameters: Any) -> "Script":
        """Add an activator with the given parameters."""
        self._script.activation_list.append(
            Activator(int(activator_type), [nova(item) for item in parameters])
        )
        return self

    def pack(self, level: Any = None) -> NovaScript:
        """Add the script to a level and return the :class:`NovaScript`."""
        if self._packed:
            raise RuntimeError("script is already packed")
        target = level if level is not None else self._level
        if target is None:
            raise ValueError("no level provided; pass level=... to Script() or pack()")
        target.level_data.nova_scripts.append(self._script)
        self._packed = True
        return self._script
