"""Variables, type markers and NovaValue expressions for exopython.

``exovar.Int("count", 0)`` declares a global variable and returns an
expression. Expressions support arithmetic and comparisons, for example
``count + 1`` compiles to an ``IntAdd`` NovaValue when used in an action.
"""

from __future__ import annotations

from typing import Any, Optional

from exolvl.types.level import Object as ObjectValue
from exolvl.types.primitives import Color as ColorValue
from exolvl.types.primitives import Vec2
from exolvl.types.script import DynamicType, NovaValue, Parameter, StaticType, Variable

from ._context import get_level

_MISSING = object()
_fallback_id = 0


def _next_fallback_id() -> int:
    global _fallback_id
    _fallback_id += 1
    return _fallback_id


def parse_color(value: Any) -> ColorValue:
    """Accept ``#RRGGBB``/``#RRGGBBAA``, a 3/4-number tuple, or a Color."""
    if isinstance(value, ColorValue):
        return value
    if isinstance(value, str):
        text = value.strip()
        if text.startswith("#"):
            text = text[1:]
        if len(text) == 6:
            red, green, blue = (int(text[index : index + 2], 16) / 255.0 for index in (0, 2, 4))
            return ColorValue(red, green, blue, 1.0)
        if len(text) == 8:
            red, green, blue, alpha = (
                int(text[index : index + 2], 16) / 255.0 for index in (0, 2, 4, 6)
            )
            return ColorValue(red, green, blue, alpha)
        raise ValueError(f"invalid color: {value!r}")
    if isinstance(value, (tuple, list)):
        if len(value) == 3:
            return ColorValue(float(value[0]), float(value[1]), float(value[2]), 1.0)
        if len(value) == 4:
            return ColorValue(*(float(component) for component in value))
    raise TypeError(f"cannot convert {value!r} to a Color")


def parse_vec2(value: Any) -> Vec2:
    if isinstance(value, Vec2):
        return value
    if isinstance(value, (tuple, list)) and len(value) == 2:
        return Vec2(float(value[0]), float(value[1]))
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return Vec2(float(value), float(value))
    raise TypeError(f"cannot convert {value!r} to a Vec2")


def _object_id(value: Any) -> int:
    if isinstance(value, ObjectValue):
        return value.entity_id
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    raise TypeError(f"cannot convert {value!r} to an object id")


def _object_ids(value: Any) -> list[int]:
    if isinstance(value, ObjectValue):
        return [value.entity_id]
    if isinstance(value, int) and not isinstance(value, bool):
        return [value]
    if isinstance(value, (list, tuple, set)):
        return [_object_id(item) for item in value]
    raise TypeError(f"cannot convert {value!r} to an object set")


class Type:
    """A NovaScript type marker, also used to declare variables."""

    def __init__(self, name: str, static_type: StaticType, default: Any, converter: Any) -> None:
        self.name = name
        self.static_type = static_type
        self.default = default
        self._converter = converter

    def __call__(self, name: str, initial: Any = _MISSING, *, register: bool = True) -> "Var":
        return Var(name, self, initial, register=register)

    def to_nova(self, value: Any = _MISSING) -> NovaValue:
        if value is _MISSING:
            value = self.default
        if isinstance(value, NovaValue):
            return value
        return self._converter(value)

    def constant(self, value: Any) -> "Const":
        return Const(self, value)

    def __repr__(self) -> str:
        return f"<exovar.{self.name}>"


Bool = Type("Bool", StaticType.Bool, False, lambda value: NovaValue.new_bool(bool(value)))
Int = Type("Int", StaticType.Int, 0, lambda value: NovaValue.new_int(int(value)))
Float = Type("Float", StaticType.Float, 0.0, lambda value: NovaValue.new_float(float(value)))
String = Type("String", StaticType.String, "", lambda value: NovaValue.new_string(str(value)))
Color = Type("Color", StaticType.Color, ColorValue(0.0, 0.0, 0.0, 1.0), lambda value: NovaValue.new_color(parse_color(value)))
Vector = Type("Vector", StaticType.Vector, Vec2(0.0, 0.0), lambda value: NovaValue.new_vector(parse_vec2(value)))
Object = Type("Object", StaticType.Object, 0, lambda value: NovaValue(dynamic_type=DynamicType.ObjectConstant, int_value=_object_id(value)))
ObjectSet = Type("ObjectSet", StaticType.ObjectSet, [], lambda value: NovaValue.new_int_list(_object_ids(value), DynamicType.ObjectSetConstant))
Sound = Type("Sound", StaticType.Sound, 0, lambda value: NovaValue(dynamic_type=DynamicType.SoundConstant, int_value=int(value)))
Music = Type("Music", StaticType.Music, 0, lambda value: NovaValue(dynamic_type=DynamicType.MusicConstant, int_value=int(value)))
Transition = Type("Transition", StaticType.Transition, 0, lambda value: NovaValue(dynamic_type=DynamicType.TransitionConstant, int_value=int(value)))
Easing = Type("Easing", StaticType.Easing, 0, lambda value: NovaValue(dynamic_type=DynamicType.EasingConstant, int_value=int(value)))
Sprite = Type("Sprite", StaticType.Sprite, "", lambda value: NovaValue(dynamic_type=DynamicType.SpriteConstant, string_value=str(value)))
Script = Type("Script", StaticType.Script, 0, lambda value: NovaValue(dynamic_type=DynamicType.ScriptConstant, int_value=int(value)))
Layer = Type("Layer", StaticType.Layer, 0, lambda value: NovaValue(dynamic_type=DynamicType.LayerConstant, int_value=int(value)))
Prefab = Type("Prefab", StaticType.Int, 0, lambda value: NovaValue(dynamic_type=DynamicType.PrefabConstant, int_value=int(value)))

TYPE_BY_STATIC = {
    marker.static_type: marker
    for marker in (
        Bool,
        Int,
        Float,
        String,
        Color,
        Vector,
        Object,
        ObjectSet,
        Sound,
        Music,
        Transition,
        Easing,
        Sprite,
        Script,
        Layer,
    )
}

TYPE_BY_NAME = {
    marker.name: marker
    for marker in TYPE_BY_STATIC.values()
}
TYPE_BY_NAME["Prefab"] = Prefab

_VARIABLE_TYPES = {
    StaticType.Bool: (DynamicType.BoolVariable, DynamicType.BoolParameter),
    StaticType.Int: (DynamicType.IntVariable, DynamicType.IntParameter),
    StaticType.Float: (DynamicType.FloatVariable, DynamicType.FloatParameter),
    StaticType.String: (DynamicType.StringVariable, DynamicType.StringParameter),
    StaticType.Color: (DynamicType.ColorVariable, DynamicType.ColorParameter),
    StaticType.Vector: (DynamicType.VectorVariable, DynamicType.VectorParameter),
    StaticType.Sound: (DynamicType.SoundVariable, DynamicType.SoundParameter),
    StaticType.Music: (DynamicType.MusicVariable, DynamicType.MusicParameter),
    StaticType.Object: (DynamicType.ObjectVariable, DynamicType.ObjectParameter),
    StaticType.ObjectSet: (DynamicType.ObjectSetVariable, DynamicType.ObjectSetParameter),
    StaticType.Transition: (DynamicType.TransitionVariable, DynamicType.TransitionParameter),
    StaticType.Easing: (DynamicType.EasingVariable, DynamicType.EasingParameter),
    StaticType.Sprite: (DynamicType.SpriteVariable, DynamicType.SpriteParameter),
    StaticType.Script: (DynamicType.ScriptVariable, DynamicType.ScriptParameter),
    StaticType.Layer: (DynamicType.LayerVariable, DynamicType.LayerParameter),
}


def _ref_nova(static_type: StaticType, identifier: int, parameter: bool) -> NovaValue:
    variable_type, parameter_type = _VARIABLE_TYPES[static_type]
    return NovaValue(
        dynamic_type=parameter_type if parameter else variable_type,
        int_value=int(identifier),
    )


class Expr:
    """Base class for a typed NovaValue expression."""

    def __init__(self, type_: Type) -> None:
        self.static_type = type_

    def to_nova(self) -> NovaValue:
        raise NotImplementedError

    def __bool__(self) -> bool:
        raise TypeError("a script expression cannot be used as a bool")

    __hash__ = object.__hash__

    def __add__(self, other: Any) -> "Expr":
        return _make_binop(self, other, "+")

    def __radd__(self, other: Any) -> "Expr":
        return _make_binop(other, self, "+")

    def __sub__(self, other: Any) -> "Expr":
        return _make_binop(self, other, "-")

    def __rsub__(self, other: Any) -> "Expr":
        return _make_binop(other, self, "-")

    def __mul__(self, other: Any) -> "Expr":
        return _make_binop(self, other, "*")

    def __rmul__(self, other: Any) -> "Expr":
        return _make_binop(other, self, "*")

    def __truediv__(self, other: Any) -> "Expr":
        return _make_binop(self, other, "/")

    def __rtruediv__(self, other: Any) -> "Expr":
        return _make_binop(other, self, "/")

    def __mod__(self, other: Any) -> "Expr":
        return _make_binop(self, other, "%")

    def __rmod__(self, other: Any) -> "Expr":
        return _make_binop(other, self, "%")

    def __and__(self, other: Any) -> "Expr":
        return _make_binop(self, other, "&")

    def __rand__(self, other: Any) -> "Expr":
        return _make_binop(other, self, "&")

    def __or__(self, other: Any) -> "Expr":
        return _make_binop(self, other, "|")

    def __ror__(self, other: Any) -> "Expr":
        return _make_binop(other, self, "|")

    def __invert__(self) -> "Expr":
        return _make_unary(self, "~")

    def __neg__(self) -> "Expr":
        return _make_unary(self, "-")

    def __eq__(self, other: Any) -> "Expr":  # type: ignore[override]
        return _make_compare(self, other, "==")

    def __ne__(self, other: Any) -> "Expr":  # type: ignore[override]
        return _make_compare(self, other, "!=")

    def __lt__(self, other: Any) -> "Expr":
        return _make_compare(self, other, "<")

    def __le__(self, other: Any) -> "Expr":
        return _make_compare(self, other, "<=")

    def __gt__(self, other: Any) -> "Expr":
        return _make_compare(self, other, ">")

    def __ge__(self, other: Any) -> "Expr":
        return _make_compare(self, other, ">=")


class Const(Expr):
    def __init__(self, type_: Type, value: Any) -> None:
        super().__init__(type_)
        self.value = value

    def to_nova(self) -> NovaValue:
        return self.static_type.to_nova(self.value)

    def __repr__(self) -> str:
        return f"Const({self.static_type.name}, {self.value!r})"


class Var(Expr):
    """A declared variable and an expression that reads it."""

    def __init__(self, name: str, type_: Type, initial: Any = _MISSING, *, register: bool = True) -> None:
        super().__init__(type_)
        self.name = str(name)
        level = get_level()
        if level is not None:
            variable_id = max(
                (variable.variable_id for variable in level.level_data.global_variables),
                default=-1,
            ) + 1
        else:
            variable_id = _next_fallback_id()
        self.variable = Variable(
            variable_id,
            self.name,
            type_.static_type,
            b"\x00\x00\x00\x00",
            type_.to_nova(initial),
        )
        self.variable_id = variable_id
        if register and level is not None:
            level.level_data.global_variables.append(self.variable)

    def to_nova(self) -> NovaValue:
        return _ref_nova(self.static_type.static_type, self.variable_id, parameter=False)

    def pack(self, level: Any = None) -> Variable:
        target = level if level is not None else get_level(required=True)
        if not any(
            variable is self.variable or variable.variable_id == self.variable_id
            for variable in target.level_data.global_variables
        ):
            used = {variable.variable_id for variable in target.level_data.global_variables}
            if self.variable_id in used:
                self.variable.variable_id = max(used, default=-1) + 1
                self.variable_id = self.variable.variable_id
            target.level_data.global_variables.append(self.variable)
        return self.variable

    def __repr__(self) -> str:
        return f"Var({self.name!r}, {self.static_type.name})"


class Param(Expr):
    """A function parameter reference used inside a ``@func`` body."""

    def __init__(self, name: str, type_: Type, parameter_id: int) -> None:
        super().__init__(type_)
        self.name = str(name)
        self.parameter_id = int(parameter_id)

    def to_nova(self) -> NovaValue:
        return _ref_nova(self.static_type.static_type, self.parameter_id, parameter=True)

    def __repr__(self) -> str:
        return f"Param({self.name!r}, {self.static_type.name})"


class BinOp(Expr):
    def __init__(self, type_: Type, dynamic_type: DynamicType, left: Expr, right: Expr) -> None:
        super().__init__(type_)
        self.dynamic_type = dynamic_type
        self.left = left
        self.right = right

    def to_nova(self) -> NovaValue:
        return NovaValue(
            dynamic_type=self.dynamic_type,
            sub_values=[self.left.to_nova(), self.right.to_nova()],
        )

    def __repr__(self) -> str:
        return f"BinOp({self.dynamic_type.name}, {self.left!r}, {self.right!r})"


class UnaryOp(Expr):
    def __init__(self, type_: Type, dynamic_type: DynamicType, operand: Expr) -> None:
        super().__init__(type_)
        self.dynamic_type = dynamic_type
        self.operand = operand

    def to_nova(self) -> NovaValue:
        return NovaValue(dynamic_type=self.dynamic_type, sub_values=[self.operand.to_nova()])

    def __repr__(self) -> str:
        return f"UnaryOp({self.dynamic_type.name}, {self.operand!r})"


def coerce(value: Any, hint: Optional[StaticType] = None) -> Expr:
    """Convert a Python value or expression into an :class:`Expr`."""
    if isinstance(value, Expr):
        return value
    if hint is not None:
        marker = TYPE_BY_STATIC.get(hint)
        if marker is not None:
            return Const(marker, value)
    if isinstance(value, bool):
        return Const(Bool, value)
    if isinstance(value, int):
        return Const(Int, value)
    if isinstance(value, float):
        return Const(Float, value)
    if isinstance(value, str):
        return Const(String, value)
    if isinstance(value, ColorValue):
        return Const(Color, value)
    if isinstance(value, Vec2):
        return Const(Vector, value)
    if isinstance(value, ObjectValue):
        return Const(ObjectSet, value)
    if isinstance(value, (list, tuple, set)):
        if len(value) == 2 and all(
            isinstance(item, (int, float)) and not isinstance(item, bool) for item in value
        ):
            return Const(Vector, value)
        return Const(ObjectSet, value)
    raise TypeError(f"cannot use {value!r} as a script expression")


def _numeric_kind(left: StaticType, right: StaticType) -> Optional[Type]:
    if StaticType.Float in (left, right):
        return Float
    if StaticType.Vector in (left, right):
        return Vector
    if StaticType.Int in (left, right):
        return Int
    return None


_ARITH = {
    StaticType.Int: {
        "+": DynamicType.IntAdd,
        "-": DynamicType.IntSubtract,
        "*": DynamicType.IntMultiply,
        "/": DynamicType.IntDivide,
        "%": DynamicType.IntModulo,
    },
    StaticType.Float: {
        "+": DynamicType.FloatAdd,
        "-": DynamicType.FloatSubtract,
        "*": DynamicType.FloatMultiply,
        "/": DynamicType.FloatDivide,
        "%": DynamicType.FloatModulo,
    },
    StaticType.Vector: {
        "+": DynamicType.VectorAdd,
        "-": DynamicType.VectorSubtract,
        "*": DynamicType.VectorMultiply,
        "/": DynamicType.VectorDivide,
    },
}


def _make_binop(left: Any, right: Any, op: str) -> Expr:
    left_expr = coerce(left)
    right_expr = coerce(right, left_expr.static_type.static_type)
    left_type = left_expr.static_type.static_type
    right_type = right_expr.static_type.static_type

    if op in ("&", "|") and left_type is StaticType.Bool and right_type is StaticType.Bool:
        return BinOp(Bool, DynamicType.BoolAnd if op == "&" else DynamicType.BoolOr, left_expr, right_expr)

    if left_type is StaticType.ObjectSet and right_type is StaticType.ObjectSet:
        dynamic = {
            "|": DynamicType.ObjectSetUnion,
            "&": DynamicType.ObjectSetIntersection,
            "-": DynamicType.ObjectSetDifference,
        }.get(op)
        if dynamic is not None:
            return BinOp(ObjectSet, dynamic, left_expr, right_expr)

    if op == "+" and (left_type is StaticType.String or right_type is StaticType.String):
        return BinOp(String, DynamicType.StringConcat, left_expr, right_expr)

    kind = _numeric_kind(left_type, right_type)
    if kind is not None:
        dynamic = _ARITH.get(kind.static_type, {}).get(op)
        if dynamic is not None:
            return BinOp(kind, dynamic, left_expr, right_expr)

    raise TypeError(f"operator {op!r} is not supported for {left_type.name} and {right_type.name}")


_EQUAL = {
    StaticType.String: (DynamicType.BoolEqualString, DynamicType.BoolNotEqualString),
    StaticType.Color: (DynamicType.BoolEqualColor, DynamicType.BoolNotEqualColor),
    StaticType.Vector: (DynamicType.BoolEqualVector, DynamicType.BoolNotEqualVector),
    StaticType.Object: (DynamicType.BoolEqualObject, DynamicType.BoolNotEqualObject),
    StaticType.ObjectSet: (DynamicType.BoolEqualObject, DynamicType.BoolNotEqualObject),
}

_ORDER = {
    "<": DynamicType.BoolLess,
    "<=": DynamicType.BoolLessOrEqual,
    ">": DynamicType.BoolGreater,
    ">=": DynamicType.BoolGreaterOrEqual,
}


def _make_compare(left: Any, right: Any, op: str) -> Expr:
    left_expr = coerce(left)
    right_expr = coerce(right, left_expr.static_type.static_type)
    left_type = left_expr.static_type.static_type
    right_type = right_expr.static_type.static_type

    if op in _ORDER:
        return BinOp(Bool, _ORDER[op], left_expr, right_expr)

    pair = _EQUAL.get(left_type) or _EQUAL.get(right_type)
    if pair is None:
        pair = (DynamicType.BoolEqualNumber, DynamicType.BoolNotEqualNumber)
    dynamic = pair[0] if op == "==" else pair[1]
    return BinOp(Bool, dynamic, left_expr, right_expr)


def _make_unary(value: Any, op: str) -> Expr:
    expr = coerce(value)
    if op == "~":
        return UnaryOp(Bool, DynamicType.BoolNot, expr)
    if op == "-":
        zero = Const(Int, 0) if expr.static_type.static_type is StaticType.Int else Const(Float, 0.0)
        return _make_binop(zero, expr, "-")
    raise TypeError(f"unsupported unary operator {op!r}")


def _resolve_static(value: Any) -> StaticType:
    if isinstance(value, StaticType):
        return value
    if isinstance(value, Type):
        return value.static_type
    if isinstance(value, str):
        key = value.strip().split(".")[-1]
        if key in TYPE_BY_NAME:
            return TYPE_BY_NAME[key].static_type
    if isinstance(value, int) and not isinstance(value, bool):
        return StaticType(value)
    raise TypeError(f"unknown script type: {value!r}")


def as_nova(value: Any) -> NovaValue:
    """Convert a Python value, expression or NovaValue into a NovaValue."""
    if isinstance(value, NovaValue):
        return value
    if isinstance(value, Expr):
        return value.to_nova()
    return coerce(value).to_nova()


def nova(dynamic_type: Any, **fields: Any) -> NovaValue:
    """Build a NovaValue, converting color/vector/sub-value fields."""
    if not isinstance(dynamic_type, DynamicType):
        dynamic_type = DynamicType(int(dynamic_type))
    if "color_value" in fields:
        fields["color_value"] = parse_color(fields["color_value"])
    if "vector_value" in fields:
        fields["vector_value"] = parse_vec2(fields["vector_value"])
    if "sub_values" in fields and fields["sub_values"] is not None:
        fields["sub_values"] = [as_nova(item) for item in fields["sub_values"]]
    return NovaValue(dynamic_type=dynamic_type, **fields)


def expr(dynamic_type: Any, *args: Any) -> NovaValue:
    """Build a NovaValue expression from sub-values."""
    return nova(dynamic_type, sub_values=[as_nova(arg) for arg in args])


def variable_ref(variable_id: int, static_type: Any) -> NovaValue:
    return _ref_nova(_resolve_static(static_type), int(variable_id), parameter=False)


def parameter_ref(parameter_id: int, static_type: Any) -> NovaValue:
    return _ref_nova(_resolve_static(static_type), int(parameter_id), parameter=True)


def const_bool(value: Any) -> NovaValue:
    return NovaValue.new_bool(bool(value))


def const_int(value: Any) -> NovaValue:
    return NovaValue.new_int(int(value))


def const_float(value: Any) -> NovaValue:
    return NovaValue.new_float(float(value))


def const_string(value: Any) -> NovaValue:
    return NovaValue.new_string(str(value))


def const_color(value: Any) -> NovaValue:
    return NovaValue.new_color(parse_color(value))


def const_vector(value: Any) -> NovaValue:
    return NovaValue.new_vector(parse_vec2(value))


def const_object(value: Any) -> NovaValue:
    return NovaValue(dynamic_type=DynamicType.ObjectConstant, int_value=_object_id(value))


def const_object_set(values: Any) -> NovaValue:
    return NovaValue.new_int_list(_object_ids(values), DynamicType.ObjectSetConstant)


def const_sound(value: Any) -> NovaValue:
    return NovaValue(dynamic_type=DynamicType.SoundConstant, int_value=int(value))


def const_music(value: Any) -> NovaValue:
    return NovaValue(dynamic_type=DynamicType.MusicConstant, int_value=int(value))


def const_transition(value: Any) -> NovaValue:
    return NovaValue(dynamic_type=DynamicType.TransitionConstant, int_value=int(value))


def const_easing(value: Any) -> NovaValue:
    return NovaValue(dynamic_type=DynamicType.EasingConstant, int_value=int(value))


def const_sprite(value: Any) -> NovaValue:
    return NovaValue(dynamic_type=DynamicType.SpriteConstant, string_value=str(value))


def const_script(value: Any) -> NovaValue:
    return NovaValue(dynamic_type=DynamicType.ScriptConstant, int_value=int(value))


def const_layer(value: Any) -> NovaValue:
    return NovaValue(dynamic_type=DynamicType.LayerConstant, int_value=int(value))


def const_prefab(value: Any) -> NovaValue:
    return NovaValue(dynamic_type=DynamicType.PrefabConstant, int_value=int(value))


def local_var(name: str, type_: Type, initial: Any = _MISSING) -> Var:
    """Create a script-local variable expression (not a global variable)."""
    return Var(name, type_, initial, register=False)


__all__ = [
    "Bool",
    "BinOp",
    "Color",
    "Const",
    "Easing",
    "Expr",
    "Float",
    "Int",
    "Layer",
    "Music",
    "Object",
    "ObjectSet",
    "Param",
    "Prefab",
    "Script",
    "Sound",
    "Sprite",
    "String",
    "Transition",
    "Type",
    "TYPE_BY_NAME",
    "TYPE_BY_STATIC",
    "UnaryOp",
    "Var",
    "Vector",
    "Parameter",
    "NovaValue",
    "StaticType",
    "DynamicType",
    "as_nova",
    "coerce",
    "const_bool",
    "const_color",
    "const_easing",
    "const_float",
    "const_int",
    "const_layer",
    "const_music",
    "const_object",
    "const_object_set",
    "const_prefab",
    "const_script",
    "const_sound",
    "const_sprite",
    "const_string",
    "const_transition",
    "const_vector",
    "expr",
    "local_var",
    "nova",
    "parameter_ref",
    "variable_ref",
    "parse_color",
    "parse_vec2",
]
