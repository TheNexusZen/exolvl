"""Tkinter-style builder API on top of the low-level exolvl types.

The low-level :class:`~exolvl.types.exolvl.Exolvl` class mirrors the Rust
data model. This module adds a small, chainable facade:

    level = exolvl.init("My level", {"laps": 3})
    level.CreateObj("terrain", (0, -2)).settings({"Box": (40, 2)}).pack()
    level.CreateObj("start", (-15, 0)).pack()
    level.CreateObj("finish", (15, 0)).pack()
    level.export("my_level.exolvl")
"""

from __future__ import annotations

import os
import uuid as _uuid
from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Any, Optional

from .datetime_cs import CsDateTime
from .errors import InvalidTheme
from .types.exolvl import Exolvl
from .types.level import (
    Layer,
    Object,
    ObjectProperty,
    ObjectPropertyKind,
    _OBJECT_PROPERTY_SPECS,
)
from .types.primitives import Color, Theme, Vec2

# Tile ids used by the game. These were read from the bundled sample levels;
# pass ``tile_id=...`` to CreateObj to use any other object type.
TILE_IDS = {
    "start": -1356673834,
    "spawn": -1356673834,
    "finish": -957301678,
    "goal": -957301678,
    "terrain": 1078723247,
    "block": -1162017657,
    "tile": -1162017657,
    "text": 589791300,
    "rect": -1718767673,
    "rect_outline": -168878848,
    "sprite": 1718870758,
    "booster": 968991814,
    "pattern_quad": -319845761,
    "arc": 2044847310,
}

_PROPERTY_NAME_MAP: dict[str, int] = {
    member.name.lower(): int(member) for member in ObjectPropertyKind
}
_PROPERTY_NAME_MAP.update(
    {
        "colour": int(ObjectPropertyKind.Color),
        "colour2": int(ObjectPropertyKind.Color2),
        "colour3": int(ObjectPropertyKind.Color3),
        "colour4": int(ObjectPropertyKind.Color4),
        "secondary_colour": int(ObjectPropertyKind.SecondaryColor),
        "border_colour": int(ObjectPropertyKind.BorderColor),
        "editor_colour": int(ObjectPropertyKind.EditorColor),
        "background_colour": int(ObjectPropertyKind.Color),
    }
)


def _to_timedelta(value: Any) -> timedelta:
    if isinstance(value, timedelta):
        return value
    if isinstance(value, bool):
        raise TypeError("a duration cannot be a bool")
    if isinstance(value, (int, float)):
        return timedelta(seconds=float(value))
    if isinstance(value, str):
        text = value.strip()
        if ":" in text:
            parts = text.split(":")
            if len(parts) == 2:
                return timedelta(minutes=int(parts[0]), seconds=float(parts[1]))
            if len(parts) == 3:
                return timedelta(hours=int(parts[0]), minutes=int(parts[1]), seconds=float(parts[2]))
        return timedelta(seconds=float(text))
    raise TypeError(f"cannot convert {value!r} to a duration")


def _to_color(value: Any) -> Color:
    if isinstance(value, Color):
        return value
    if isinstance(value, str):
        text = value.strip().lstrip("#")
        if len(text) in (6, 8):
            try:
                components = [int(text[index:index + 2], 16) / 255.0 for index in range(0, len(text), 2)]
            except ValueError:
                pass
            else:
                if len(components) == 3:
                    components.append(1.0)
                return Color(*components)
    if isinstance(value, (tuple, list)):
        if len(value) == 3:
            return Color(float(value[0]), float(value[1]), float(value[2]), 1.0)
        if len(value) == 4:
            return Color(*(float(component) for component in value))
    raise TypeError(f"cannot convert {value!r} to a Color (expected 3 or 4 numbers)")


def _to_vec2(value: Any) -> Vec2:
    if isinstance(value, Vec2):
        return value
    if isinstance(value, (tuple, list)) and len(value) == 2:
        return Vec2(float(value[0]), float(value[1]))
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return Vec2(float(value), float(value))
    raise TypeError(f"cannot convert {value!r} to a Vec2 (expected two numbers)")


def _to_theme(value: Any) -> Theme:
    if isinstance(value, Theme):
        return value
    if isinstance(value, str):
        try:
            return Theme(value.strip().lower())
        except ValueError as exc:
            raise InvalidTheme(value) from exc
    raise TypeError(f"cannot convert {value!r} to a Theme")


def _to_uuid(value: Any) -> _uuid.UUID:
    if isinstance(value, _uuid.UUID):
        return value
    if isinstance(value, str):
        return _uuid.UUID(value)
    raise TypeError(f"cannot convert {value!r} to a UUID")


def _to_csdatetime(value: Any) -> CsDateTime:
    if isinstance(value, CsDateTime):
        return value
    if isinstance(value, datetime):
        return CsDateTime.from_datetime(value)
    if isinstance(value, str):
        return CsDateTime.from_datetime(datetime.fromisoformat(value))
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return CsDateTime.from_unix(float(value))
    raise TypeError(f"cannot convert {value!r} to a timestamp")


def _merge_init_settings(
    title_or_settings: Any = None,
    settings: Optional[Mapping[str, Any]] = None,
    kwargs: Optional[Mapping[str, Any]] = None,
) -> dict[str, Any]:
    values: dict[str, Any] = {}
    if isinstance(title_or_settings, str):
        values["name"] = title_or_settings
    elif title_or_settings is not None:
        if not isinstance(title_or_settings, Mapping):
            raise TypeError("first argument must be a level name or settings mapping")
        values.update(title_or_settings)
    if settings is not None:
        if not isinstance(settings, Mapping):
            raise TypeError("settings must be a mapping")
        values.update(settings)
    if kwargs:
        values.update(kwargs)
    return values


class Level(Exolvl):
    """An :class:`Exolvl` with a chainable editing API."""

    @classmethod
    def init(
        cls,
        title_or_settings: Any = None,
        settings: Optional[Mapping[str, Any]] = None,
        **kwargs: Any,
    ) -> "Level":
        """Create an empty level and apply optional settings.

        Accepts ``init("Name", {"laps": 3})``, ``init({"name": "Name"})`` and
        keyword arguments. Explicit settings override the positional name.
        """
        values = _merge_init_settings(title_or_settings, settings, kwargs)
        level = cls.new()
        level._ensure_default_layers()
        level.settings(values)
        return level

    def settings(self, settings: Optional[Mapping[str, Any]] = None, **kwargs: Any) -> "Level":
        """Update level settings from a mapping and/or keyword arguments."""
        values: dict[str, Any] = {}
        if settings is not None:
            if not isinstance(settings, Mapping):
                raise TypeError("settings must be a mapping")
            values.update(settings)
        values.update(kwargs)
        for key, value in values.items():
            self._apply_setting(key, value)
        return self

    def _apply_setting(self, key: Any, value: Any) -> None:
        name = str(key).strip().lower().replace("-", "_").replace(" ", "_")
        local = self.local_level
        data = self.level_data

        if name in ("name", "level_name"):
            local.level_name = str(value)
        elif name in ("level_id", "uuid", "level_uuid"):
            level_id = _to_uuid(value)
            local.level_id = level_id
            data.level_id = level_id
        elif name in ("medals", "medal_times"):
            if not isinstance(value, Mapping):
                raise TypeError("medals must be a mapping")
            for medal_name, medal_value in value.items():
                self._apply_setting(medal_name, medal_value)
        elif name == "level_version":
            version = int(value)
            local.level_version = version
            data.level_version = version
        elif name == "serialization_version":
            local.serialization_version = int(value)
        elif name == "laps":
            laps = int(value)
            local.laps = laps
            data.laps = laps
        elif name in ("theme", "bg_type", "background_type"):
            data.theme = _to_theme(value)
        elif name == "private":
            local.private = bool(value)
        elif name == "nova_level":
            nova = bool(value)
            local.nova_level = nova
            data.nova_level = nova
        elif name == "thumbnail":
            local.thumbnail = str(value)
        elif name in ("creation_date", "created"):
            local.creation_date = _to_csdatetime(value)
        elif name in ("update_date", "updated"):
            local.update_date = _to_csdatetime(value)
        elif name in (
            "author_time",
            "author",
            "author_medal_time",
            "silver_medal_time",
            "silver",
            "silver_time",
            "gold_medal_time",
            "gold",
            "gold_time",
        ):
            target = {
                "author": "author_time",
                "author_medal_time": "author_time",
                "silver": "silver_medal_time",
                "silver_time": "silver_medal_time",
                "gold": "gold_medal_time",
                "gold_time": "gold_medal_time",
            }.get(name, name)
            duration = _to_timedelta(value)
            setattr(local, target, duration)
            setattr(data, target, duration)
        elif name in ("author_lap_times", "author_laps"):
            durations = [_to_timedelta(item) for item in value]
            local.author_lap_times = durations
            data.author_lap_times = durations
        elif name == "default_music":
            data.default_music = bool(value)
        elif name == "music_ids":
            data.music_ids = [str(item) for item in value]
        elif name == "gravity":
            data.gravity = _to_vec2(value)
        elif name == "color_palette":
            data.color_palette = None if value is None else [_to_color(item) for item in value]
        elif name == "custom_background_color":
            data.custom_background_color = _to_color(value)
        elif name == "center_camera":
            data.center_camera = bool(value)
        elif name in (
            "allow_direction_change",
            "disable_replays",
            "disable_revive_pads",
            "disable_start_animation",
            "enable_sensors",
            "disable_screen_rotation",
        ):
            setattr(data, name, bool(value))
        elif name in (
            "custom_terrain_color",
            "custom_terrain_secondary_color",
            "custom_terrain_border_color",
        ):
            setattr(data, name, _to_color(value))
        elif name in ("custom_terrain_pattern_tiling", "custom_terrain_pattern_offset"):
            setattr(data, name, _to_vec2(value))
        elif name in (
            "under_decoration_tiles",
            "background_decoration_tiles",
            "terrain_tiles",
            "floating_zone_tiles",
            "object_tiles",
            "foreground_decoration_tiles",
            "scripts",
        ):
            setattr(data, name, [int(item) for item in value])
        elif name in ("unknown1", "unknown2", "unknown3"):
            setattr(data, name, bytes(value))
        elif name in ("custom_terrain_pattern_id", "custom_terrain_blend_mode"):
            setattr(data, name, int(value))
        elif name in (
            "custom_terrain_border_thickness",
            "custom_terrain_border_corner_radius",
            "custom_terrain_friction",
        ):
            setattr(data, name, float(value))
        elif name in ("custom_terrain_round_reflex_angles", "custom_terrain_round_collider"):
            setattr(data, name, bool(value))
        else:
            raise ValueError(f"unknown level setting: {key!r}")

    def medals(
        self,
        author: Any = None,
        gold: Any = None,
        silver: Any = None,
        *,
        author_laps: Any = None,
    ) -> "Level":
        """Set medal times. Durations may be seconds or ``MM:SS.mmm`` strings."""
        if author is not None:
            self._apply_setting("author_time", author)
        if gold is not None:
            self._apply_setting("gold_medal_time", gold)
        if silver is not None:
            self._apply_setting("silver_medal_time", silver)
        if author_laps is not None:
            self._apply_setting("author_lap_times", author_laps)
        return self

    def set_uuid(self, value: Any) -> "Level":
        """Set the level UUID, so Exoracer can offer to overwrite the same level."""
        self._apply_setting("level_id", value)
        return self

    @property
    def uuid(self) -> _uuid.UUID:
        return self.local_level.level_id

    @uuid.setter
    def uuid(self, value: Any) -> None:
        self._apply_setting("level_id", value)

    def set_layers(self, layers: Any) -> "Level":
        """Replace the level's layer list exactly."""
        self.level_data.layers = list(layers)
        return self

    def CreateLayer(
        self,
        name: str = "",
        *,
        layer_id: Optional[int] = None,
        foreground_type: int = 0,
        parallax: Any = (0.0, 0.0),
        selected: bool = False,
        invisible: bool = False,
        locked: bool = False,
        fixed_size: bool = False,
        children: Any = (),
    ) -> Layer:
        """Create or update a layer and return it."""
        if layer_id is None:
            layer_id = max((layer.layer_id for layer in self.level_data.layers), default=0) + 1
        layer = next(
            (layer for layer in self.level_data.layers if layer.layer_id == int(layer_id)),
            None,
        )
        if layer is None:
            layer = Layer(layer_id=int(layer_id))
            self.level_data.layers.append(layer)
        layer.layer_name = str(name)
        layer.foreground_type = int(foreground_type)
        layer.parallax = _to_vec2(parallax)
        layer.selected = bool(selected)
        layer.invisible = bool(invisible)
        layer.locked = bool(locked)
        layer.fixed_size = bool(fixed_size)
        layer.children = [int(child) for child in children]
        return layer

    create_layer = CreateLayer

    @property
    def objects(self) -> list[Object]:
        """The objects currently in the level."""
        return self.level_data.objects

    @property
    def scripts(self) -> list[Any]:
        """The NovaScripts currently in the level."""
        return self.level_data.nova_scripts

    @property
    def variables(self) -> list[Any]:
        """The global variables currently in the level."""
        return self.level_data.global_variables

    def CreateObj(
        self,
        kind: Any,
        position: Any,
        *,
        grid: bool = False,
        tile_id: Optional[int] = None,
    ) -> "ObjectBuilder":
        """Start building an object at *position*.

        Positions are used exactly as given, so ``(0, 2)`` is stored as
        ``(0.0, 2.0)``. Pass ``grid=True`` to convert a grid cell to the
        game's half-integer cell center (``(0, 2)`` -> ``(0.5, 2.5)``).
        Finish the object with :meth:`ObjectBuilder.pack`.
        """
        return ObjectBuilder(self, kind, position, grid=grid, tile_id=tile_id)

    create_obj = CreateObj

    def export(
        self,
        path: Any,
        compress: bool = True,
        obfuscate: bool = False,
    ) -> None:
        """Write the level to *path* (gzip compressed by default).

        With ``obfuscate=True`` the readable source is encrypted with the
        local RSA-2048 key and stored in the level. Other machines can only
        decompile it to protected bytecode.
        """
        if obfuscate:
            from .decompile import decompile
            from .obfuscate import protect_level, strip_payload

            export_target = (
                os.fspath(path)
                if isinstance(path, (str, os.PathLike))
                else "protected_rebuilt.exolvl"
            )
            original_replay = self.author_replay.data
            self.author_replay.data = strip_payload(original_replay)
            try:
                source = decompile(
                    self,
                    export_path=export_target,
                    compress=compress,
                    use_stored=False,
                    export_obfuscate=True,
                )
            finally:
                self.author_replay.data = original_replay
            protect_level(self, source)
        self.save(path, compress=compress)

    def _ensure_default_layers(self) -> None:
        if not self.level_data.layers:
            self.level_data.layers = [
                Layer(layer_id=1, selected=True, foreground_type=0),
                Layer(layer_id=2, selected=False, foreground_type=1),
            ]

    def _ensure_layer(self, layer_id: int) -> Layer:
        self._ensure_default_layers()
        for layer in self.level_data.layers:
            if layer.layer_id == layer_id:
                return layer
        layer = Layer(layer_id=int(layer_id), selected=False, foreground_type=0)
        self.level_data.layers.append(layer)
        return layer

    def _default_layer_id(self) -> int:
        self._ensure_default_layers()
        return self.level_data.layers[0].layer_id

    def _next_entity_id(self) -> int:
        return max((obj.entity_id for obj in self.level_data.objects), default=0) + 1


def _resolve_tile_id(kind: Any, tile_id: Optional[int]) -> int:
    if tile_id is not None:
        return int(tile_id)
    if isinstance(kind, bool):
        raise TypeError("object kind cannot be a bool")
    if isinstance(kind, int):
        return kind
    key = str(kind).strip().lower()
    try:
        return TILE_IDS[key]
    except KeyError as exc:
        known = ", ".join(sorted(TILE_IDS))
        raise ValueError(
            f"unknown object kind {kind!r}; known kinds: {known}. "
            "Pass tile_id=... to use a custom object id."
        ) from exc


def _position(value: Any, grid: bool) -> Vec2:
    position = _to_vec2(value)
    if grid:
        return Vec2(position.x + 0.5, position.y + 0.5)
    return position


def _convert_property_value(spec: str, value: Any) -> Any:
    if spec == "color":
        return _to_color(value)
    if spec == "vec2":
        return _to_vec2(value)
    if spec == "f32":
        return float(value)
    if spec == "i32":
        return int(value)
    if spec == "bool":
        return bool(value)
    if spec == "string":
        return str(value)
    if spec == "vec_i32":
        return [int(item) for item in value]
    if spec == "terrain_corners":
        if value and isinstance(value[0], (tuple, list)) and len(value[0]) == 2 and all(
            isinstance(component, (int, float)) and not isinstance(component, bool)
            for component in value[0]
        ):
            # A single polygon of points, e.g. [(-1, -1), (1, -1), ...].
            return [[_to_vec2(point) for point in value]]
        return [[_to_vec2(point) for point in polygon] for polygon in value]
    raise AssertionError(f"unknown object property spec: {spec}")


class ObjectBuilder:
    """A chainable builder for a single level object.

    Call :meth:`settings` any number of times, then :meth:`pack` to add the
    object to the level.
    """

    def __init__(
        self,
        level: Level,
        kind: Any,
        position: Any,
        *,
        grid: bool = False,
        tile_id: Optional[int] = None,
    ) -> None:
        self._level = level
        self._grid = grid
        self._packed = False
        self._object = Object()
        self._object.tile_id = _resolve_tile_id(kind, tile_id)
        self._object.position = _position(position, grid)
        self._object.scale = Vec2(1.0, 1.0)
        self._object.rotation = 0.0
        self._object.in_layer = level._default_layer_id()
        self._object.in_group = 0

    @property
    def object(self) -> Object:
        """The object being built."""
        return self._object

    def settings(self, settings: Optional[Mapping[str, Any]] = None, **kwargs: Any) -> "ObjectBuilder":
        """Apply object settings from a mapping and/or keyword arguments."""
        if self._packed:
            raise RuntimeError("object is already packed")
        values: dict[str, Any] = {}
        if settings is not None:
            if not isinstance(settings, Mapping):
                raise TypeError("settings must be a mapping")
            values.update(settings)
        values.update(kwargs)
        for key, value in values.items():
            self._apply_setting(key, value)
        return self

    def _apply_setting(self, key: Any, value: Any) -> None:
        name = str(key).strip().lower().replace("-", "_").replace(" ", "_")
        obj = self._object

        if name in ("position", "pos"):
            obj.position = _position(value, self._grid)
        elif name in ("rotation", "rot"):
            obj.rotation = float(value)
        elif name == "scale":
            obj.scale = _to_vec2(value)
        elif name == "tag":
            obj.tag = str(value)
        elif name in ("layer", "in_layer"):
            obj.in_layer = int(value)
        elif name in ("prefab", "prefab_id"):
            obj.prefab_id = int(value)
        elif name in ("prefab_entity", "prefab_entity_id"):
            obj.prefab_entity_id = int(value)
        elif name in ("entity_id", "id"):
            obj.entity_id = int(value)
        elif name in ("group", "in_group"):
            obj.in_group = int(value)
        elif name == "group_members":
            obj.group_members = [int(item) for item in value]
        elif name == "box":
            width, height = value
            half_width = float(width) / 2.0
            half_height = float(height) / 2.0
            corners = [
                Vec2(-half_width, -half_height),
                Vec2(half_width, -half_height),
                Vec2(half_width, half_height),
                Vec2(-half_width, half_height),
            ]
            self._set_property(int(ObjectPropertyKind.TerrainCorners), [corners])
        elif name == "properties":
            if isinstance(value, Mapping):
                for property_name, property_value in value.items():
                    self._add_property(property_name, property_value)
            else:
                for prop in value:
                    if not isinstance(prop, ObjectProperty):
                        raise TypeError("properties must contain ObjectProperty values")
                    self._set_property(prop.kind, prop.value)
        else:
            self._add_property(key, value)

    def _add_property(self, name: Any, value: Any) -> None:
        key = str(name).strip().lower().replace("-", "_").replace(" ", "_")
        try:
            kind = _PROPERTY_NAME_MAP[key]
        except KeyError as exc:
            raise ValueError(f"unknown object setting: {name!r}") from exc
        spec = _OBJECT_PROPERTY_SPECS[kind]
        self._set_property(kind, _convert_property_value(spec, value))

    def _set_property(self, kind: int, value: Any) -> None:
        for index, prop in enumerate(self._object.properties):
            if prop.kind == kind:
                self._object.properties[index] = ObjectProperty(kind, value)
                return
        self._object.properties.append(ObjectProperty(kind, value))

    def pack(self, layer: Optional[int] = None) -> Object:
        """Add the object to the level and return it."""
        if self._packed:
            raise RuntimeError("object is already packed")
        obj = self._object
        if layer is not None:
            obj.in_layer = int(layer)
        if obj.tile_id == TILE_IDS["terrain"] and not any(
            prop.kind == int(ObjectPropertyKind.TerrainCorners) for prop in obj.properties
        ):
            self._set_property(
                int(ObjectPropertyKind.TerrainCorners),
                [[Vec2(-3.0, -1.0), Vec2(3.0, -1.0), Vec2(3.0, 1.0), Vec2(-3.0, 1.0)]],
            )
        if not obj.entity_id:
            obj.entity_id = self._level._next_entity_id()
        layer_obj = self._level._ensure_layer(obj.in_layer)
        self._level.level_data.objects.append(obj)
        if obj.entity_id not in layer_obj.children:
            layer_obj.children.append(obj.entity_id)
        self._packed = True
        return obj
