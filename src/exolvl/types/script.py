"""NovaScript related types: values, actions, variables and scripts."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum
from typing import Any, Optional

from ..binary import Reader, Writer
from ..errors import InvalidActionType
from .primitives import Color, Vec2, read_i32_list, write_i32_list


class _UnknownIntEnum(IntEnum):
    """An :class:`IntEnum` that keeps unknown values instead of failing."""

    @classmethod
    def _missing_(cls, value: object):  # type: ignore[override]
        if not isinstance(value, int):
            return None
        pseudo = int.__new__(cls, value)
        pseudo._name_ = f"Unknown_{value}"
        pseudo._value_ = value
        cls._value2member_map_[value] = pseudo
        return pseudo


class DynamicType(_UnknownIntEnum):
    """The runtime type of a :class:`NovaValue`."""

    BoolConstant = 0
    BoolVariable = 1
    BoolNot = 2
    BoolAnd = 3
    BoolOr = 4
    BoolEqualBool = 5
    BoolEqualNumber = 6
    BoolEqualString = 7
    BoolEqualColor = 8
    BoolEqualVector = 9
    BoolEqualObject = 10
    BoolNotEqualBool = 11
    BoolNotEqualNumber = 12
    BoolNotEqualString = 13
    BoolNotEqualColor = 14
    BoolNotEqualVector = 15
    BoolNotEqualObject = 16
    BoolLess = 17
    BoolLessOrEqual = 18
    BoolGreater = 19
    BoolGreaterOrEqual = 20
    BoolObjectDead = 21
    BoolPlayerOnGround = 22
    BoolPlayerOnWalljump = 23
    BoolPlayerOnBooster = 24
    BoolPlayerOnSwing = 25
    BoolPlayerInFloatingZone = 26
    BoolPlayerUsingGlider = 27
    BoolObjectsColliding = 28
    BoolInputPressed = 29
    BoolInputPressedLeft = 30
    BoolInputPressedRight = 31
    BoolInputHeld = 32
    BoolInputHeldLeft = 33
    BoolInputHeldRight = 34
    BoolInputReleased = 35
    BoolInputReleasedLeft = 36
    BoolInputReleasedRight = 37
    IntConstant = 38
    IntVariable = 39
    IntAdd = 40
    IntSubtract = 41
    IntMultiply = 42
    IntDivide = 43
    IntModulo = 44
    IntMin = 45
    IntMax = 46
    IntAbs = 47
    IntSign = 48
    IntRound = 49
    IntCeil = 50
    IntFloor = 51
    IntRandom = 52
    IntRepeatCount = 53
    IntObjectDirection = 54
    IntObjectSetCount = 55
    FloatConstant = 56
    FloatVariable = 57
    FloatAdd = 58
    FloatSubtract = 59
    FloatMultiply = 60
    FloatDivide = 61
    FloatModulo = 62
    FloatMin = 63
    FloatMax = 64
    FloatAbs = 65
    FloatSign = 66
    FloatRound = 67
    FloatCeil = 68
    FloatFloor = 69
    FloatCos = 70
    FloatSin = 71
    FloatTan = 72
    FloatAcos = 73
    FloatAsin = 74
    FloatAtan = 75
    FloatSqrt = 76
    FloatPow = 77
    FloatRandom = 78
    FloatTime = 79
    FloatSemitones = 80
    FloatVectorX = 81
    FloatVectorY = 82
    FloatVectorLength = 83
    FloatVectorLengthSqr = 84
    FloatVectorDistance = 85
    FloatVectorDistanceSqr = 86
    FloatVectorDot = 87
    FloatVectorAngle = 88
    FloatVectorAngleBetween = 89
    FloatObjectRotation = 90
    FloatObjectGlobalRotation = 91
    FloatCameraViewportSize = 92
    FloatDamageAmount = 93
    StringConstant = 94
    StringVariable = 95
    StringFromInt = 96
    StringFromFloat = 97
    StringConcat = 98
    ColorConstant = 99
    ColorValues = 100
    ColorVariable = 101
    ColorObjectColor = 102
    VectorConstant = 103
    VectorValues = 104
    VectorVariable = 105
    VectorAdd = 106
    VectorSubtract = 107
    VectorMultiply = 108
    VectorDivide = 109
    VectorNormalize = 110
    VectorPerpendicular = 111
    VectorReflect = 112
    VectorObjectPos = 113
    VectorObjectGlobalPos = 114
    VectorObjectScale = 115
    VectorObjectGlobalScale = 116
    VectorObjectVelocity = 117
    VectorCameraPos = 118
    SoundConstant = 119
    SoundVariable = 120
    MusicConstant = 121
    MusicVariable = 122
    ObjectConstant = 123
    ObjectVariable = 124
    ObjectAnyObject = 125
    ObjectFirstFromSet = 126
    ObjectRandomFromSet = 127
    ObjectElementFromSet = 128
    ObjectSourceObject = 129
    ObjectCollidedObject = 130
    ObjectTargetObject = 131
    ObjectPlayer = 132
    ObjectParent = 133
    ObjectSetConstant = 134
    ObjectSetVariable = 135
    ObjectSetConcat = 136
    ObjectSetPlayers = 137
    ObjectSetObjectsWithTag = 138
    TransitionConstant = 139
    TransitionVariable = 140
    EasingConstant = 141
    EasingVariable = 142
    ObjectSetChildren = 143
    BoolObjectActivated = 144
    FloatLevelTime = 145
    BoolPlayerJumpLocked = 146
    StringObjectTag = 147
    SpriteConstant = 148
    SpriteVariable = 149
    ScriptConstant = 150
    ScriptVariable = 151
    BoolParameter = 152
    IntParameter = 153
    FloatParameter = 154
    StringParameter = 155
    ColorParameter = 156
    VectorParameter = 157
    SoundParameter = 158
    MusicParameter = 159
    ObjectParameter = 160
    ObjectSetParameter = 161
    TransitionParameter = 162
    EasingParameter = 163
    SpriteParameter = 164
    ScriptParameter = 165
    BoolObjectsCollidingWithPoint = 166
    FloatRoundDecimals = 167
    VectorPointerPositionDeprecated = 168
    VectorPointerWorldPositionDeprecated = 169
    VectorCollisionPoint = 170
    VectorCollisionNormal = 171
    ObjectRepeatObject = 172
    VectorClosestFromPoint = 173
    ObjectSetAllObjects = 174
    ObjectSetObjectsInLayer = 175
    ObjectSetObjectsInCircle = 176
    LayerConstant = 177
    LayerVariable = 178
    LayerParameter = 179
    VectorRotate = 180
    IntLastSoundInstance = 181
    ObjectSetUnion = 182
    ObjectSetIntersection = 183
    ObjectSetDifference = 184
    ObjectSetRemoveAtIndex = 185
    VectorPointerPosition = 186
    VectorPointerWorldPosition = 187
    BoolPointerDown = 188
    BoolPointerHeld = 189
    BoolPointerReleased = 190
    FloatColorR = 191
    FloatColorG = 192
    FloatColorB = 193
    FloatColorA = 194
    StringSubstring = 195
    IntStringLength = 196
    PrefabConstant = 201


class StaticType(_UnknownIntEnum):
    """The declared type of a script parameter or variable."""

    Bool = 0
    Int = 1
    Float = 2
    String = 3
    Color = 4
    Vector = 5
    Sound = 6
    Music = 7
    Object = 8
    ObjectSet = 9
    Transition = 10
    Easing = 11
    Sprite = 12
    Script = 13
    Layer = 14


@dataclass
class NovaValue:
    """A dynamically typed value used by NovaScript.

    Every value stores all possible payloads; :attr:`dynamic_type` decides
    which one is meaningful. All payloads are preserved so files round-trip.
    """

    dynamic_type: DynamicType = DynamicType.BoolConstant
    bool_value: bool = False
    int_value: int = 0
    float_value: float = 0.0
    string_value: Optional[str] = None
    color_value: Color = field(default_factory=Color)
    vector_value: Vec2 = field(default_factory=Vec2)
    unknown5: bytes = b"\x00"
    int_list_value: Optional[list[int]] = None
    unknown6: bytes = b"\x00\x00\x00\x00"
    sub_values: Optional[list["NovaValue"]] = None

    @classmethod
    def read(cls, reader: Reader) -> "NovaValue":
        return cls(
            dynamic_type=DynamicType(reader.read_i32()),
            bool_value=reader.read_bool(),
            int_value=reader.read_i32(),
            float_value=reader.read_f32(),
            string_value=reader.read_option(lambda r: r.read_string()),
            color_value=Color.read(reader),
            vector_value=Vec2.read(reader),
            unknown5=reader.read_exact(1),
            int_list_value=reader.read_option(read_i32_list),
            unknown6=reader.read_exact(4),
            sub_values=reader.read_option(lambda r: r.read_vec(NovaValue.read)),
        )

    def write(self, writer: Writer) -> None:
        writer.write_i32(int(self.dynamic_type))
        writer.write_bool(self.bool_value)
        writer.write_i32(self.int_value)
        writer.write_f32(self.float_value)
        writer.write_option(self.string_value, lambda w, value: w.write_string(value))
        self.color_value.write(writer)
        self.vector_value.write(writer)
        writer.write_exact(self.unknown5)
        writer.write_option(self.int_list_value, write_i32_list)
        writer.write_exact(self.unknown6)
        writer.write_option(self.sub_values, lambda w, values: w.write_vec(values, lambda ww, v: v.write(ww)))

    @classmethod
    def new_bool(cls, value: bool, dynamic_type: DynamicType = DynamicType.BoolConstant) -> "NovaValue":
        return cls(dynamic_type=dynamic_type, bool_value=value)

    @classmethod
    def new_int(cls, value: int, dynamic_type: DynamicType = DynamicType.IntConstant) -> "NovaValue":
        return cls(dynamic_type=dynamic_type, int_value=value)

    @classmethod
    def new_float(cls, value: float, dynamic_type: DynamicType = DynamicType.FloatConstant) -> "NovaValue":
        return cls(dynamic_type=dynamic_type, float_value=value)

    @classmethod
    def new_string(cls, value: str, dynamic_type: DynamicType = DynamicType.StringConstant) -> "NovaValue":
        return cls(dynamic_type=dynamic_type, string_value=value)

    @classmethod
    def new_color(cls, value: Color, dynamic_type: DynamicType = DynamicType.ColorConstant) -> "NovaValue":
        return cls(dynamic_type=dynamic_type, color_value=value)

    @classmethod
    def new_vector(cls, value: Vec2, dynamic_type: DynamicType = DynamicType.VectorConstant) -> "NovaValue":
        return cls(dynamic_type=dynamic_type, vector_value=value)

    @classmethod
    def new_int_list(cls, value: list[int], dynamic_type: DynamicType = DynamicType.ObjectSetConstant) -> "NovaValue":
        return cls(dynamic_type=dynamic_type, int_list_value=value)

    @classmethod
    def new_sub_values(cls, value: list["NovaValue"], dynamic_type: DynamicType) -> "NovaValue":
        return cls(dynamic_type=dynamic_type, sub_values=value)


@dataclass
class CallParameter:
    """A single parameter passed to a script function."""

    parameter_id: int = 0
    value: NovaValue = field(default_factory=NovaValue)

    @classmethod
    def read(cls, reader: Reader) -> "CallParameter":
        return cls(reader.read_i32(), NovaValue.read(reader))

    def write(self, writer: Writer) -> None:
        writer.write_i32(self.parameter_id)
        self.value.write(writer)


@dataclass
class FunctionCall:
    """A call to a user defined script function."""

    id: int = 0
    parameters: list[CallParameter] = field(default_factory=list)

    @classmethod
    def read(cls, reader: Reader) -> "FunctionCall":
        return cls(reader.read_i32(), reader.read_vec(CallParameter.read))

    def write(self, writer: Writer) -> None:
        writer.write_i32(self.id)
        writer.write_vec(self.parameters, lambda w, value: value.write(w))


# Field specification for each action kind. The order matches the binary layout.
_ACTION_FIELDS: dict[int, tuple[str, tuple[tuple[str, str], ...]]] = {
    0: ("Repeat", (("actions", "actions"), ("count", "nova"))),
    1: ("RepeatWhile", (("actions", "actions"), ("condition", "nova"))),
    2: ("ConditionBlock", (("if_actions", "actions"), ("else_actions", "actions"), ("condition", "nova"))),
    3: ("Wait", (("duration", "nova"),)),
    4: ("WaitFrames", (("frames", "nova"),)),
    5: ("Move", (("target_objects", "nova"), ("position", "nova"), ("global", "nova"), ("duration", "nova"), ("easing", "nova"))),
    6: ("Scale", (("target_objects", "nova"), ("scale", "nova"), ("duration", "nova"), ("easing", "nova"))),
    7: ("Rotate", (("target_objects", "nova"), ("rotation", "nova"), ("shortest_path", "nova"), ("global", "nova"), ("duration", "nova"), ("easing", "nova"))),
    8: ("RotateAround", (("target_objects", "nova"), ("pivot", "nova"), ("rotation", "nova"), ("global", "nova"), ("rotate_target", "nova"), ("duration", "nova"), ("easing", "nova"))),
    9: ("SetVariable", (("variable", "i32"), ("value", "opt_nova"))),
    10: ("ResetVariable", (("variable", "i32"),)),
    11: ("ResetObject", (("target_objects", "nova"),)),
    12: ("SetColor", (("target_objects", "nova"), ("color", "nova"), ("channel", "nova"), ("duration", "nova"), ("easing", "nova"))),
    13: ("SetTransparency", (("target_objects", "nova"), ("transparency", "nova"), ("channel", "nova"), ("duration", "nova"), ("easing", "nova"))),
    14: ("SetSecondaryColor", (("target_objects", "nova"), ("color", "nova"), ("duration", "nova"), ("easing", "nova"))),
    15: ("SetSecondaryTransparency", (("target_objects", "nova"), ("transparency", "nova"), ("duration", "nova"), ("easing", "nova"))),
    16: ("SetBorderColor", (("target_objects", "nova"), ("color", "nova"), ("duration", "nova"), ("easing", "nova"))),
    17: ("SetBorderTransparency", (("target_objects", "nova"), ("transparency", "nova"), ("duration", "nova"), ("easing", "nova"))),
    18: ("SetSprite", (("target_objects", "nova"), ("sprite", "nova"))),
    19: ("SetText", (("target_objects", "nova"), ("text", "nova"))),
    20: ("SetEnabled", (("target_objects", "nova"), ("enabled", "nova"))),
    21: ("Activate", (("target_objects", "nova"),)),
    22: ("Deactivate", (("target_objects", "nova"),)),
    23: ("Damage", (("target_objects", "nova"), ("damage", "nova"))),
    24: ("Kill", (("target_objects", "nova"),)),
    25: ("GameFinish", ()),
    26: ("CameraPan", (("position", "nova"), ("duration", "nova"), ("easing", "nova"))),
    27: ("CameraFollowPlayer", ()),
    28: ("CameraZoom", (("viewport_size", "nova"), ("duration", "nova"), ("easing", "nova"))),
    29: ("CameraZoomReset", (("duration", "nova"), ("easing", "nova"))),
    30: ("CameraOffset", (("offset", "nova"), ("duration", "nova"), ("easing", "nova"))),
    31: ("CameraOffsetReset", (("duration", "nova"), ("easing", "nova"))),
    32: ("CameraShake", (("strength", "nova"), ("roughness", "nova"), ("fade_in", "nova"), ("fade_out", "nova"), ("duration", "nova"))),
    33: ("PlaySound", (("sound", "nova"), ("volume", "nova"), ("pitch", "nova"), ("looping", "nova"), ("fade_in", "nova"))),
    34: ("PlayMusic", (("music", "nova"), ("volume", "nova"), ("pitch", "nova"))),
    35: ("SetDirection", (("target_objects", "nova"), ("direction", "nova"))),
    36: ("SetGravity", (("target_objects", "nova"), ("gravity", "nova"))),
    37: ("SetVelocity", (("target_objects", "nova"), ("velocity", "nova"))),
    38: ("SetCinematic", (("enabled", "nova"),)),
    39: ("SetInputEnabled", (("enabled", "nova"),)),
    40: ("SetTimerEnabled", (("enabled", "nova"),)),
    41: ("GameTextShow", (("text", "nova"), ("duration", "nova"))),
    42: ("DialogueShow", (("text", "nova"), ("position", "nova"), ("reverse_direction", "nova"), ("duration", "nova"))),
    43: ("StopScript", (("script", "nova"),)),
    44: ("TransitionIn", (("type_", "nova"), ("color", "nova"), ("duration", "nova"), ("easing", "nova"))),
    45: ("TransitionOut", (("type_", "nova"), ("color", "nova"), ("duration", "nova"), ("easing", "nova"))),
    46: ("TimeScale", (("time_scale", "nova"), ("duration", "nova"), ("easing", "nova"))),
    47: ("RunFunction", (("function", "function"),)),
    48: ("SetVariableOverTime", (("variable", "i32"), ("value", "opt_nova"), ("duration", "nova"), ("easing", "nova"))),
    49: ("RepeatForEachObject", (("actions", "actions"), ("target_objects", "nova"))),
    50: ("StopSound", (("sound_instance", "nova"), ("fade_out", "nova"))),
    51: ("PlayParticleSystem", (("target_objects", "nova"),)),
    52: ("StopParticleSystem", (("target_objects", "nova"), ("clear", "nova"))),
    53: ("ObjectCreate", (("prefab", "nova"), ("position", "nova"), ("foreground", "nova"))),
    54: ("ObjectDelete", (("target_objects", "nova"),)),
    55: ("SetWorldGravity", (("gravity", "nova"),)),
    56: ("RunScript", (("script", "nova"),)),
}

_ACTION_BY_NAME = {name: kind for kind, (name, _) in _ACTION_FIELDS.items()}


def _read_field(reader: Reader, spec: str) -> Any:
    if spec == "nova":
        return NovaValue.read(reader)
    if spec == "opt_nova":
        return reader.read_option(NovaValue.read)
    if spec == "i32":
        return reader.read_i32()
    if spec == "actions":
        return reader.read_vec(Action.read)
    if spec == "function":
        return FunctionCall.read(reader)
    raise AssertionError(f"unknown action field spec: {spec}")


def _write_field(writer: Writer, spec: str, value: Any) -> None:
    if spec == "nova":
        value.write(writer)
    elif spec == "opt_nova":
        writer.write_option(value, lambda w, item: item.write(w))
    elif spec == "i32":
        writer.write_i32(value)
    elif spec == "actions":
        writer.write_vec(value, lambda w, item: item.write(w))
    elif spec == "function":
        value.write(writer)
    else:  # pragma: no cover - internal invariant
        raise AssertionError(f"unknown action field spec: {spec}")


@dataclass
class ActionType:
    """A NovaScript action.

    ``kind`` is the numeric action id and ``fields`` holds the action's
    arguments, keyed by the names documented in :data:`ACTION_NAMES`.
    Use :meth:`create` to build one by name::

        ActionType.create("Wait", duration=NovaValue.new_float(1.5))
    """

    kind: int
    fields: dict[str, Any] = field(default_factory=dict)

    @property
    def name(self) -> str:
        return _ACTION_FIELDS[self.kind][0]

    def __getattr__(self, item: str) -> Any:
        fields = self.__dict__.get("fields")
        if fields is not None and item in fields:
            return fields[item]
        raise AttributeError(item)

    @classmethod
    def create(cls, name: str, **fields: Any) -> "ActionType":
        try:
            kind = _ACTION_BY_NAME[name]
        except KeyError as exc:
            raise ValueError(f"unknown action name: {name!r}") from exc
        return cls(kind, fields)

    @classmethod
    def _read_with_kind(cls, reader: Reader, kind: int) -> "ActionType":
        try:
            _, schema = _ACTION_FIELDS[kind]
        except KeyError as exc:
            raise InvalidActionType(kind) from exc
        return cls(kind, {name: _read_field(reader, spec) for name, spec in schema})

    @classmethod
    def read(cls, reader: Reader) -> "ActionType":
        return cls._read_with_kind(reader, reader.read_i32())

    def write_fields(self, writer: Writer) -> None:
        for name, spec in _ACTION_FIELDS[self.kind][1]:
            _write_field(writer, spec, self.fields[name])

    def write(self, writer: Writer) -> None:
        writer.write_i32(self.kind)
        self.write_fields(writer)

    def __repr__(self) -> str:
        args = ", ".join(f"{key}={value!r}" for key, value in self.fields.items())
        return f"ActionType({self.name}{', ' if args else ''}{args})"


@dataclass
class Action:
    """An action node in a NovaScript, with UI state flags."""

    closed: bool = False
    wait: bool = False
    action_type: ActionType = field(default_factory=lambda: ActionType(25, {}))

    @classmethod
    def read(cls, reader: Reader) -> "Action":
        kind = reader.read_i32()
        closed = reader.read_bool()
        wait = reader.read_bool()
        return cls(closed, wait, ActionType._read_with_kind(reader, kind))

    def write(self, writer: Writer) -> None:
        writer.write_i32(self.action_type.kind)
        writer.write_bool(self.closed)
        writer.write_bool(self.wait)
        self.action_type.write_fields(writer)


@dataclass
class Activator:
    """A condition that can activate a NovaScript."""

    activator_type: int = 0
    parameters: list[NovaValue] = field(default_factory=list)

    @classmethod
    def read(cls, reader: Reader) -> "Activator":
        return cls(reader.read_i32(), reader.read_vec(NovaValue.read))

    def write(self, writer: Writer) -> None:
        writer.write_i32(self.activator_type)
        writer.write_vec(self.parameters, lambda w, value: value.write(w))


@dataclass
class Parameter:
    """A declared NovaScript function parameter."""

    parameter_id: int = 0
    name: str = ""
    static_type: StaticType = StaticType.Bool
    default_value: NovaValue = field(default_factory=NovaValue)

    @classmethod
    def read(cls, reader: Reader) -> "Parameter":
        return cls(
            reader.read_i32(),
            reader.read_string(),
            StaticType(reader.read_i32()),
            NovaValue.read(reader),
        )

    def write(self, writer: Writer) -> None:
        writer.write_i32(self.parameter_id)
        writer.write_string(self.name)
        writer.write_i32(int(self.static_type))
        self.default_value.write(writer)


@dataclass
class Variable:
    """A NovaScript variable."""

    variable_id: int = 0
    name: str = ""
    static_type: StaticType = StaticType.Bool
    unknown4: bytes = b"\x00\x00\x00\x00"
    initial_value: NovaValue = field(default_factory=NovaValue)

    @classmethod
    def read(cls, reader: Reader) -> "Variable":
        return cls(
            reader.read_i32(),
            reader.read_string(),
            StaticType(reader.read_i32()),
            reader.read_exact(4),
            NovaValue.read(reader),
        )

    def write(self, writer: Writer) -> None:
        writer.write_i32(self.variable_id)
        writer.write_string(self.name)
        writer.write_i32(int(self.static_type))
        writer.write_exact(self.unknown4)
        self.initial_value.write(writer)


@dataclass
class NovaScript:
    """A script written in the new (Nova) level editor."""

    script_id: int = 0
    script_name: str = ""
    is_function: bool = False
    activation_count: int = 0
    condition: NovaValue = field(default_factory=NovaValue)
    activation_list: list[Activator] = field(default_factory=list)
    parameters: list[Parameter] = field(default_factory=list)
    variables: list[Variable] = field(default_factory=list)
    actions: list[Action] = field(default_factory=list)

    @classmethod
    def read(cls, reader: Reader) -> "NovaScript":
        return cls(
            reader.read_i32(),
            reader.read_string(),
            reader.read_bool(),
            reader.read_i32(),
            NovaValue.read(reader),
            reader.read_vec(Activator.read),
            reader.read_vec(Parameter.read),
            reader.read_vec(Variable.read),
            reader.read_vec(Action.read),
        )

    def write(self, writer: Writer) -> None:
        writer.write_i32(self.script_id)
        writer.write_string(self.script_name)
        writer.write_bool(self.is_function)
        writer.write_i32(self.activation_count)
        self.condition.write(writer)
        writer.write_vec(self.activation_list, lambda w, value: value.write(w))
        writer.write_vec(self.parameters, lambda w, value: value.write(w))
        writer.write_vec(self.variables, lambda w, value: value.write(w))
        writer.write_vec(self.actions, lambda w, value: value.write(w))


ACTION_NAMES = {kind: name for kind, (name, _) in _ACTION_FIELDS.items()}
