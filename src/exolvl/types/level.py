"""Structural level types: layers, objects, brushes, patterns and prefabs."""

from __future__ import annotations

import uuid as _uuid
from dataclasses import dataclass, field
from datetime import timedelta
from enum import IntEnum
from typing import Any, Optional

from ..binary import Reader, Writer
from ..datetime_cs import CsDateTime, read_datetime, write_datetime
from ..errors import InvalidObjectPropertyType
from .primitives import (
    BrushId,
    Color,
    EntityId,
    Image,
    LayerId,
    PatternId,
    PrefabId,
    Theme,
    TileId,
    Vec2,
    read_color_list,
    read_duration,
    read_duration_list,
    read_i32_list,
    read_string_list,
    read_uuid,
    read_vec2_grid,
    write_color_list,
    write_duration,
    write_duration_list,
    write_i32_list,
    write_string_list,
    write_uuid,
    write_vec2_grid,
)
from .script import NovaScript, Variable


class ObjectPropertyKind(IntEnum):
    """Numeric ids for :class:`ObjectProperty` variants."""

    Color = 0
    Resolution = 1
    FillMode = 2
    SecondaryColor = 3
    Thickness = 4
    TotalAngle = 5
    Corners = 6
    Blending = 7
    GridOffset = 8
    CornerRadius = 9
    Width = 10
    Height = 11
    BorderColor = 12
    BorderThickness = 13
    PhysicsType = 14
    Friction = 15
    TerrainCorners = 16
    Direction = 17
    Impulse = 18
    Killer = 19
    RoundReflexAngles = 20
    RoundCollider = 21
    Radius = 22
    Size = 23
    ReverseDirection = 24
    CollisionDetector = 25
    Pattern = 26
    PatternTiling = 27
    PatternOffset = 28
    Bounce = 32
    RestoreVelocity = 34
    Sprite = 35
    Trigger = 36
    Health = 37
    DamageFromJump = 38
    DamageFromDash = 39
    ReverseDirOnDamage = 40
    Floating = 41
    LinkedObjects = 42
    FlipX = 43
    FlipY = 44
    Text = 45
    FontSize = 46
    EditorColor = 47
    Color2 = 48
    Color3 = 49
    Color4 = 50
    ParticleTexture = 51
    Duration = 52
    Delay = 53
    Loop = 54
    AutoPlay = 55
    LifetimeMin = 56
    LifetimeMax = 57
    SimulationSpace = 58
    Rate = 59
    Burst = 60
    EmitterShape = 61
    EmitterWidth = 62
    EmitterHeight = 63
    EmitterTotalAngle = 64
    SizeMin = 65
    SizeMax = 66
    SizeOverLifetime = 67
    StartSizeMultiplier = 68
    EndSizeMultiplier = 69
    SpeedMin = 71
    SpeedMax = 72
    SpeeLimit = 73
    SpeedDampen = 74
    RotationMin = 75
    RotationMax = 76
    Rotationspeed = 77
    ColorOverLifetime = 78
    StartColorMultiplier = 79
    EndColorMultiplier = 80
    GravityMultiplier = 81
    AnchorPos = 82
    MoonInnerRadius = 83
    MoonOffset = 84


_OBJECT_PROPERTY_SPECS: dict[int, str] = {
    0: "color",
    1: "i32",
    2: "i32",
    3: "color",
    4: "f32",
    5: "i32",
    6: "i32",
    7: "i32",
    8: "vec2",
    9: "f32",
    10: "f32",
    11: "f32",
    12: "color",
    13: "f32",
    14: "i32",
    15: "f32",
    16: "terrain_corners",
    17: "i32",
    18: "i32",
    19: "bool",
    20: "bool",
    21: "bool",
    22: "f32",
    23: "f32",
    24: "bool",
    25: "bool",
    26: "i32",
    27: "vec2",
    28: "vec2",
    32: "bool",
    34: "bool",
    35: "string",
    36: "bool",
    37: "f32",
    38: "bool",
    39: "bool",
    40: "bool",
    41: "bool",
    42: "vec_i32",
    43: "bool",
    44: "bool",
    45: "string",
    46: "f32",
    47: "color",
    48: "color",
    49: "color",
    50: "color",
    51: "string",
    52: "f32",
    53: "f32",
    54: "bool",
    55: "bool",
    56: "f32",
    57: "f32",
    58: "i32",
    59: "f32",
    60: "i32",
    61: "i32",
    62: "f32",
    63: "f32",
    64: "f32",
    65: "f32",
    66: "f32",
    67: "bool",
    68: "f32",
    69: "f32",
    71: "f32",
    72: "f32",
    73: "f32",
    74: "f32",
    75: "f32",
    76: "f32",
    77: "f32",
    78: "bool",
    79: "color",
    80: "color",
    81: "f32",
    82: "vec2",
    83: "f32",
    84: "f32",
}


def _read_property_value(reader: Reader, spec: str) -> Any:
    if spec == "color":
        return Color.read(reader)
    if spec == "i32":
        return reader.read_i32()
    if spec == "f32":
        return reader.read_f32()
    if spec == "vec2":
        return Vec2.read(reader)
    if spec == "bool":
        return reader.read_bool()
    if spec == "string":
        return reader.read_string()
    if spec == "vec_i32":
        return read_i32_list(reader)
    if spec == "terrain_corners":
        return read_vec2_grid(reader)
    raise AssertionError(f"unknown object property spec: {spec}")


def _write_property_value(writer: Writer, spec: str, value: Any) -> None:
    if spec == "color":
        value.write(writer)
    elif spec == "i32":
        writer.write_i32(value)
    elif spec == "f32":
        writer.write_f32(value)
    elif spec == "vec2":
        value.write(writer)
    elif spec == "bool":
        writer.write_bool(value)
    elif spec == "string":
        writer.write_string(value)
    elif spec == "vec_i32":
        write_i32_list(writer, value)
    elif spec == "terrain_corners":
        write_vec2_grid(writer, value)
    else:  # pragma: no cover - internal invariant
        raise AssertionError(f"unknown object property spec: {spec}")


@dataclass
class ObjectProperty:
    """A typed property attached to an object or brush object."""

    kind: int
    value: Any = None

    @property
    def name(self) -> str:
        return ObjectPropertyKind(self.kind).name

    @classmethod
    def create(cls, name: str, value: Any) -> "ObjectProperty":
        return cls(int(ObjectPropertyKind[name]), value)

    @classmethod
    def read(cls, reader: Reader) -> "ObjectProperty":
        kind = reader.read_i32()
        try:
            spec = _OBJECT_PROPERTY_SPECS[kind]
        except KeyError as exc:
            raise InvalidObjectPropertyType(kind) from exc
        return cls(kind, _read_property_value(reader, spec))

    def write(self, writer: Writer) -> None:
        writer.write_i32(self.kind)
        _write_property_value(writer, _OBJECT_PROPERTY_SPECS[self.kind], self.value)

    def __repr__(self) -> str:
        return f"ObjectProperty({self.name}={self.value!r})"


@dataclass
class Layer:
    """A layer in the level editor."""

    layer_id: LayerId = 0
    layer_name: str = ""
    selected: bool = False
    invisible: bool = False
    locked: bool = False
    foreground_type: int = 0
    parallax: Vec2 = field(default_factory=Vec2)
    fixed_size: bool = False
    children: list[int] = field(default_factory=list)

    @classmethod
    def read(cls, reader: Reader) -> "Layer":
        return cls(
            reader.read_i32(),
            reader.read_string(),
            reader.read_bool(),
            reader.read_bool(),
            reader.read_bool(),
            reader.read_i32(),
            Vec2.read(reader),
            reader.read_bool(),
            read_i32_list(reader),
        )

    def write(self, writer: Writer) -> None:
        writer.write_i32(self.layer_id)
        writer.write_string(self.layer_name)
        writer.write_bool(self.selected)
        writer.write_bool(self.invisible)
        writer.write_bool(self.locked)
        writer.write_i32(self.foreground_type)
        self.parallax.write(writer)
        writer.write_bool(self.fixed_size)
        write_i32_list(writer, self.children)


@dataclass
class Object:
    """An object placed in a level."""

    entity_id: EntityId = 0
    tile_id: TileId = 0
    prefab_entity_id: EntityId = 0
    prefab_id: PrefabId = 0
    position: Vec2 = field(default_factory=Vec2)
    scale: Vec2 = field(default_factory=lambda: Vec2(1.0, 1.0))
    rotation: float = 0.0
    tag: str = ""
    properties: list[ObjectProperty] = field(default_factory=list)
    in_layer: LayerId = 0
    in_group: int = 0
    group_members: list[int] = field(default_factory=list)

    @classmethod
    def read(cls, reader: Reader) -> "Object":
        return cls(
            reader.read_i32(),
            reader.read_i32(),
            reader.read_i32(),
            reader.read_i32(),
            Vec2.read(reader),
            Vec2.read(reader),
            reader.read_f32(),
            reader.read_string(),
            reader.read_vec(ObjectProperty.read),
            reader.read_i32(),
            reader.read_i32(),
            read_i32_list(reader),
        )

    def write(self, writer: Writer) -> None:
        writer.write_i32(self.entity_id)
        writer.write_i32(self.tile_id)
        writer.write_i32(self.prefab_entity_id)
        writer.write_i32(self.prefab_id)
        self.position.write(writer)
        self.scale.write(writer)
        writer.write_f32(self.rotation)
        writer.write_string(self.tag)
        writer.write_vec(self.properties, lambda w, value: value.write(w))
        writer.write_i32(self.in_layer)
        writer.write_i32(self.in_group)
        write_i32_list(writer, self.group_members)


@dataclass
class BrushGrid:
    """The grid size used by a brush."""

    x: int = 0
    y: int = 0

    @classmethod
    def read(cls, reader: Reader) -> "BrushGrid":
        return cls(reader.read_i32(), reader.read_i32())

    def write(self, writer: Writer) -> None:
        writer.write_i32(self.x)
        writer.write_i32(self.y)


@dataclass
class BrushObject:
    """One weighted object inside a brush."""

    entity_id: EntityId = 0
    properties: list[ObjectProperty] = field(default_factory=list)
    weight: float = 0.0
    scale: float = 0.0
    rotation: float = 0.0
    flip_x: bool = False
    flip_y: bool = False

    @classmethod
    def read(cls, reader: Reader) -> "BrushObject":
        return cls(
            reader.read_i32(),
            reader.read_vec(ObjectProperty.read),
            reader.read_f32(),
            reader.read_f32(),
            reader.read_f32(),
            reader.read_bool(),
            reader.read_bool(),
        )

    def write(self, writer: Writer) -> None:
        writer.write_i32(self.entity_id)
        writer.write_vec(self.properties, lambda w, value: value.write(w))
        writer.write_f32(self.weight)
        writer.write_f32(self.scale)
        writer.write_f32(self.rotation)
        writer.write_bool(self.flip_x)
        writer.write_bool(self.flip_y)


@dataclass
class Brush:
    """A brush that randomly places objects."""

    brush_id: BrushId = 0
    spread: Vec2 = field(default_factory=Vec2)
    frequency: float = 0.0
    grid: BrushGrid = field(default_factory=BrushGrid)
    objects: list[BrushObject] = field(default_factory=list)

    @classmethod
    def read(cls, reader: Reader) -> "Brush":
        return cls(
            reader.read_i32(),
            Vec2.read(reader),
            reader.read_f32(),
            BrushGrid.read(reader),
            reader.read_vec(BrushObject.read),
        )

    def write(self, writer: Writer) -> None:
        writer.write_i32(self.brush_id)
        self.spread.write(writer)
        writer.write_f32(self.frequency)
        self.grid.write(writer)
        writer.write_vec(self.objects, lambda w, value: value.write(w))


@dataclass
class Pattern:
    """A named set of animation frames."""

    pattern_id: PatternId = 0
    pattern_frames: list[Image] = field(default_factory=list)

    @classmethod
    def read(cls, reader: Reader) -> "Pattern":
        return cls(reader.read_i32(), reader.read_vec(Image.read))

    def write(self, writer: Writer) -> None:
        writer.write_i32(self.pattern_id)
        writer.write_vec(self.pattern_frames, lambda w, value: value.write(w))


@dataclass
class Prefab:
    """A reusable group of objects."""

    prefab_id: PrefabId = 0
    prefab_image_data: Image = field(default_factory=Image)
    items: list[Object] = field(default_factory=list)

    @classmethod
    def read(cls, reader: Reader) -> "Prefab":
        return cls(reader.read_i32(), Image.read(reader), reader.read_vec(Object.read))

    def write(self, writer: Writer) -> None:
        writer.write_i32(self.prefab_id)
        self.prefab_image_data.write(writer)
        writer.write_vec(self.items, lambda w, value: value.write(w))


@dataclass
class LocalLevel:
    """Editor-only level metadata.

    This data is not uploaded to the server; it is only used by the level
    editor.
    """

    serialization_version: int = 0
    level_id: _uuid.UUID = field(default_factory=lambda: _uuid.UUID(int=0))
    level_version: int = 0
    level_name: str = ""
    thumbnail: str = ""
    creation_date: CsDateTime = field(default_factory=lambda: CsDateTime.from_ticks(0))
    update_date: CsDateTime = field(default_factory=lambda: CsDateTime.from_ticks(0))
    author_time: timedelta = timedelta(0)
    author_lap_times: list[timedelta] = field(default_factory=list)
    silver_medal_time: timedelta = timedelta(0)
    gold_medal_time: timedelta = timedelta(0)
    laps: int = 0
    private: bool = False
    nova_level: bool = False

    @classmethod
    def read(cls, reader: Reader) -> "LocalLevel":
        return cls(
            reader.read_i32(),
            read_uuid(reader),
            reader.read_i32(),
            reader.read_string(),
            reader.read_string(),
            read_datetime(reader),
            read_datetime(reader),
            read_duration(reader),
            read_duration_list(reader),
            read_duration(reader),
            read_duration(reader),
            reader.read_i32(),
            reader.read_bool(),
            reader.read_bool(),
        )

    def write(self, writer: Writer) -> None:
        writer.write_i32(self.serialization_version)
        write_uuid(writer, self.level_id)
        writer.write_i32(self.level_version)
        writer.write_string(self.level_name)
        writer.write_string(self.thumbnail)
        write_datetime(writer, self.creation_date)
        write_datetime(writer, self.update_date)
        write_duration(writer, self.author_time)
        write_duration_list(writer, self.author_lap_times)
        write_duration(writer, self.silver_medal_time)
        write_duration(writer, self.gold_medal_time)
        writer.write_i32(self.laps)
        writer.write_bool(self.private)
        writer.write_bool(self.nova_level)

    @classmethod
    def default_with_id(cls, level_id: _uuid.UUID) -> "LocalLevel":
        now = CsDateTime.now()
        return cls(
            serialization_version=23,
            level_id=level_id,
            level_version=1,
            level_name="New level",
            creation_date=now,
            update_date=now,
            laps=1,
            nova_level=True,
        )


@dataclass
class LevelData:
    """The gameplay data for an Exoracer level."""

    level_id: _uuid.UUID = field(default_factory=lambda: _uuid.UUID(int=0))
    level_version: int = 0
    nova_level: bool = False
    under_decoration_tiles: list[TileId] = field(default_factory=list)
    background_decoration_tiles: list[TileId] = field(default_factory=list)
    terrain_tiles: list[TileId] = field(default_factory=list)
    floating_zone_tiles: list[TileId] = field(default_factory=list)
    object_tiles: list[TileId] = field(default_factory=list)
    foreground_decoration_tiles: list[TileId] = field(default_factory=list)
    objects: list[Object] = field(default_factory=list)
    layers: list[Layer] = field(default_factory=list)
    prefabs: list[Prefab] = field(default_factory=list)
    brushes: list[Brush] = field(default_factory=list)
    patterns: list[Pattern] = field(default_factory=list)
    color_palette: Optional[list[Color]] = None
    author_time: timedelta = timedelta(0)
    author_lap_times: list[timedelta] = field(default_factory=list)
    silver_medal_time: timedelta = timedelta(0)
    gold_medal_time: timedelta = timedelta(0)
    laps: int = 0
    center_camera: bool = False
    scripts: list[int] = field(default_factory=list)
    unknown2: bytes = b"\x00\x00\x00\x00"
    nova_scripts: list[NovaScript] = field(default_factory=list)
    unknown3: bytes = b"\x00\x00\x00\x00"
    global_variables: list[Variable] = field(default_factory=list)
    theme: Theme = Theme.MOUNTAINS
    custom_background_color: Color = field(default_factory=Color)
    unknown1: bytes = b"\x00\x00\x00\x00"
    custom_terrain_pattern_id: PatternId = 0
    custom_terrain_pattern_tiling: Vec2 = field(default_factory=Vec2)
    custom_terrain_pattern_offset: Vec2 = field(default_factory=Vec2)
    custom_terrain_color: Color = field(default_factory=Color)
    custom_terrain_secondary_color: Color = field(default_factory=Color)
    custom_terrain_blend_mode: int = 0
    custom_terrain_border_color: Color = field(default_factory=Color)
    custom_terrain_border_thickness: float = 0.0
    custom_terrain_border_corner_radius: float = 0.0
    custom_terrain_round_reflex_angles: bool = False
    custom_terrain_round_collider: bool = False
    custom_terrain_friction: float = 0.0
    default_music: bool = False
    music_ids: list[str] = field(default_factory=list)
    allow_direction_change: bool = False
    disable_replays: bool = False
    disable_revive_pads: bool = False
    disable_start_animation: bool = False
    enable_sensors: bool = False
    disable_screen_rotation: bool = False
    gravity: Vec2 = field(default_factory=Vec2)

    @classmethod
    def read(cls, reader: Reader, version: int) -> "LevelData":
        level_id = read_uuid(reader)
        level_version = reader.read_i32()
        nova_level = reader.read_bool()
        under_decoration_tiles = read_i32_list(reader)
        background_decoration_tiles = read_i32_list(reader)
        terrain_tiles = read_i32_list(reader)
        floating_zone_tiles = read_i32_list(reader)
        object_tiles = read_i32_list(reader)
        foreground_decoration_tiles = read_i32_list(reader)
        objects = reader.read_vec(Object.read)
        layers = reader.read_vec(Layer.read)
        prefabs = reader.read_vec(Prefab.read)
        brushes = reader.read_vec(Brush.read)
        patterns = reader.read_vec(Pattern.read)
        color_palette = read_color_list(reader) if version >= 17 else None
        author_time = read_duration(reader)
        author_lap_times = read_duration_list(reader)
        silver_medal_time = read_duration(reader)
        gold_medal_time = read_duration(reader)
        laps = reader.read_i32()
        center_camera = reader.read_bool()
        scripts = read_i32_list(reader)
        unknown2 = reader.read_exact(4)
        nova_scripts = reader.read_vec(NovaScript.read)
        unknown3 = reader.read_exact(4)
        global_variables = reader.read_vec(Variable.read)
        theme = Theme.read(reader)
        custom_background_color = Color.read(reader)
        unknown1 = reader.read_exact(4)
        custom_terrain_pattern_id = reader.read_i32()
        custom_terrain_pattern_tiling = Vec2.read(reader)
        custom_terrain_pattern_offset = Vec2.read(reader)
        custom_terrain_color = Color.read(reader)
        custom_terrain_secondary_color = Color.read(reader)
        custom_terrain_blend_mode = reader.read_i32()
        custom_terrain_border_color = Color.read(reader)
        custom_terrain_border_thickness = reader.read_f32()
        custom_terrain_border_corner_radius = reader.read_f32()
        custom_terrain_round_reflex_angles = reader.read_bool()
        custom_terrain_round_collider = reader.read_bool()
        custom_terrain_friction = reader.read_f32()
        default_music = reader.read_bool()
        music_ids = read_string_list(reader)
        allow_direction_change = reader.read_bool()
        disable_replays = reader.read_bool()
        disable_revive_pads = reader.read_bool()
        disable_start_animation = reader.read_bool()
        enable_sensors = reader.read_bool()
        disable_screen_rotation = reader.read_bool()
        gravity = Vec2.read(reader)
        return cls(
            level_id=level_id,
            level_version=level_version,
            nova_level=nova_level,
            under_decoration_tiles=under_decoration_tiles,
            background_decoration_tiles=background_decoration_tiles,
            terrain_tiles=terrain_tiles,
            floating_zone_tiles=floating_zone_tiles,
            object_tiles=object_tiles,
            foreground_decoration_tiles=foreground_decoration_tiles,
            objects=objects,
            layers=layers,
            prefabs=prefabs,
            brushes=brushes,
            patterns=patterns,
            color_palette=color_palette,
            author_time=author_time,
            author_lap_times=author_lap_times,
            silver_medal_time=silver_medal_time,
            gold_medal_time=gold_medal_time,
            laps=laps,
            center_camera=center_camera,
            scripts=scripts,
            unknown2=unknown2,
            nova_scripts=nova_scripts,
            unknown3=unknown3,
            global_variables=global_variables,
            theme=theme,
            custom_background_color=custom_background_color,
            unknown1=unknown1,
            custom_terrain_pattern_id=custom_terrain_pattern_id,
            custom_terrain_pattern_tiling=custom_terrain_pattern_tiling,
            custom_terrain_pattern_offset=custom_terrain_pattern_offset,
            custom_terrain_color=custom_terrain_color,
            custom_terrain_secondary_color=custom_terrain_secondary_color,
            custom_terrain_blend_mode=custom_terrain_blend_mode,
            custom_terrain_border_color=custom_terrain_border_color,
            custom_terrain_border_thickness=custom_terrain_border_thickness,
            custom_terrain_border_corner_radius=custom_terrain_border_corner_radius,
            custom_terrain_round_reflex_angles=custom_terrain_round_reflex_angles,
            custom_terrain_round_collider=custom_terrain_round_collider,
            custom_terrain_friction=custom_terrain_friction,
            default_music=default_music,
            music_ids=music_ids,
            allow_direction_change=allow_direction_change,
            disable_replays=disable_replays,
            disable_revive_pads=disable_revive_pads,
            disable_start_animation=disable_start_animation,
            enable_sensors=enable_sensors,
            disable_screen_rotation=disable_screen_rotation,
            gravity=gravity,
        )

    def write(self, writer: Writer) -> None:
        write_uuid(writer, self.level_id)
        writer.write_i32(self.level_version)
        writer.write_bool(self.nova_level)
        write_i32_list(writer, self.under_decoration_tiles)
        write_i32_list(writer, self.background_decoration_tiles)
        write_i32_list(writer, self.terrain_tiles)
        write_i32_list(writer, self.floating_zone_tiles)
        write_i32_list(writer, self.object_tiles)
        write_i32_list(writer, self.foreground_decoration_tiles)
        writer.write_vec(self.objects, lambda w, value: value.write(w))
        writer.write_vec(self.layers, lambda w, value: value.write(w))
        writer.write_vec(self.prefabs, lambda w, value: value.write(w))
        writer.write_vec(self.brushes, lambda w, value: value.write(w))
        writer.write_vec(self.patterns, lambda w, value: value.write(w))
        if self.color_palette is not None:
            write_color_list(writer, self.color_palette)
        write_duration(writer, self.author_time)
        write_duration_list(writer, self.author_lap_times)
        write_duration(writer, self.silver_medal_time)
        write_duration(writer, self.gold_medal_time)
        writer.write_i32(self.laps)
        writer.write_bool(self.center_camera)
        write_i32_list(writer, self.scripts)
        writer.write_exact(self.unknown2)
        writer.write_vec(self.nova_scripts, lambda w, value: value.write(w))
        writer.write_exact(self.unknown3)
        writer.write_vec(self.global_variables, lambda w, value: value.write(w))
        self.theme.write(writer)
        self.custom_background_color.write(writer)
        writer.write_exact(self.unknown1)
        writer.write_i32(self.custom_terrain_pattern_id)
        self.custom_terrain_pattern_tiling.write(writer)
        self.custom_terrain_pattern_offset.write(writer)
        self.custom_terrain_color.write(writer)
        self.custom_terrain_secondary_color.write(writer)
        writer.write_i32(self.custom_terrain_blend_mode)
        self.custom_terrain_border_color.write(writer)
        writer.write_f32(self.custom_terrain_border_thickness)
        writer.write_f32(self.custom_terrain_border_corner_radius)
        writer.write_bool(self.custom_terrain_round_reflex_angles)
        writer.write_bool(self.custom_terrain_round_collider)
        writer.write_f32(self.custom_terrain_friction)
        writer.write_bool(self.default_music)
        write_string_list(writer, self.music_ids)
        writer.write_bool(self.allow_direction_change)
        writer.write_bool(self.disable_replays)
        writer.write_bool(self.disable_revive_pads)
        writer.write_bool(self.disable_start_animation)
        writer.write_bool(self.enable_sensors)
        writer.write_bool(self.disable_screen_rotation)
        self.gravity.write(writer)

    @classmethod
    def default_with_id(cls, level_id: _uuid.UUID) -> "LevelData":
        return cls(
            level_id=level_id,
            level_version=1,
            nova_level=True,
            color_palette=[],
            laps=1,
            default_music=True,
            gravity=Vec2(0.0, -75.0),
        )
