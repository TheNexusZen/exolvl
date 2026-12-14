# exopython

A Tkinter-style builder for **Exoracer** levels, with a bundled low-level
binary reader/writer (`exolvl`) ported from the Rust crate
[sillisia/exolvl](https://github.com/sillisia/exolvl).

- `exopython.init(...)`, `CreateObj(...).settings(...).pack()` and `export(...)`
- Declarative NovaScript builders: `@exoscript.func`, `exoscript.create(...)`,
  `exoscript.block()`
- Typed variables and expressions: `exovar.Int("count", 0)`, `count + 1`
- Low-level `exolvl` API for reading/writing the whole binary format
- Byte-for-byte round-trip of existing files
- Optional Pillow helpers and a small command line interface

## Installation

```bash
pip install exopython
```

From a checkout:

```bash
pip install .
# with Pillow image helpers
pip install ".[images]"
```

## Quick start (exopython DSL)

```python
import exopython as exo
from exopython import scripts as exoscript, variables as exovar

lvl = exo.init("Moving Platform")

platform = exo.CreateObj("terrain", (0, 2)).settings({"Box": (6, 1)}).pack()
count = exovar.Int("count", 0)


@exoscript.func
def flash(target: exovar.ObjectSet, color: exovar.Color = "#00F5FF"):
    return exoscript.block().set_color(target, color, duration=0.15, wait=True)


(
    exoscript.create("MoveLoop")
    .on(0)
    .repeat(5, exoscript.block()
        .move(platform, (10, 2), duration=1.0, wait=True)
        .call(flash, [platform], "#FF4D6D", wait=True)
        .move(platform, (0, 2), duration=1.0, wait=True)
        .set_var(count, count + 1)
    )
    .pack()
)

lvl.export("moving_platform.exolvl")
```

`exo.CreateObj(...)` uses the current level set by `exo.init(...)` or
`exo.load(...)`. Call `.pack()` to commit an object.

## Two ways to create functions

Decorator style:

```python
@exoscript.func
def flash(target: exovar.ObjectSet, color: exovar.Color = "#00F5FF"):
    return exoscript.block().set_color(target, color, duration=0.15, wait=True)
```

Builder style:

```python
flash = exoscript.function(
    {"target": exovar.ObjectSet, "color": (exovar.Color, "#00F5FF")},
    name="flash",
)
flash.action(
    "SetColor",
    {"target_objects": "target", "color": "color", "duration": 0.15, "wait": True},
)
```

String field values that match a parameter name are replaced by that
parameter. You can also pass `flash.params["target"]` explicitly.
`exoscript.function("name")` creates a no-parameter function, and
`@exoscript.func(name="name")` renames a decorated function.

## Variables and expressions

```python
count = exovar.Int("count", 0)
count + 1          # IntAdd(IntVariable, IntConstant)
count < 5          # BoolLess(IntVariable, IntConstant)
exovar.Float("f", 0.0) + 0.5
exovar.Vector("v", (0, 0)) + (1, 2)
```

Type markers (`exovar.Int`, `exovar.Float`, `exovar.Bool`, `exovar.String`,
`exovar.Color`, `exovar.Vector`, `exovar.Object`, `exovar.ObjectSet`, ...) are
also used as parameter annotations.

## Low-level API (`exolvl`)

The bundled `exolvl` package provides the binary reader/writer and the original
Tkinter-style builder. It is still importable on its own.

### Quick start


```python
import exolvl

level = exolvl.load("level.exolvl")

print(level.local_level.level_name)
print(level.level_data.theme)
print(len(level.level_data.objects))

level.local_level.level_name = "Renamed"
level.save("renamed.exolvl")  # gzip compressed by default
```

`exolvl.load()` and `exolvl.loads()` detect gzip compression automatically.
Use `to_bytes()` for the raw format and `to_bytes(compress=True)` for a
game-ready gzip file.

```python
raw = level.to_bytes()
packed = level.to_bytes(compress=True)

level = exolvl.loads(packed)
```

## Tkinter-style builder

`exolvl.init()` and `exolvl.load()` return a `Level` object with a chainable
builder API. Call `.pack()` to commit an object to the level.

```python
import exolvl

level = exolvl.init(name="My level", theme="christmas", laps=2)
# or: level = exolvl.load("my_level.exolvl")

level.CreateObj("terrain", (0, -2)).settings({"Box": (40, 2)}).pack()
level.CreateObj("start", (-15, 0)).pack()
level.CreateObj("finish", (15, 0)).pack()

level.export("my_level.exolvl")
```

Positions are used exactly as given, so `(0, -2)` is stored as `(0.0, -2.0)`.
Pass `grid=True` to snap to the game's half-integer cell centers
(`(0, -2)` -> `(0.5, -1.5)`).

Known object kinds:

| kind | tile id | notes |
| --- | --- | --- |
| `start` / `spawn` | -1356673834 | |
| `finish` / `goal` | -957301678 | |
| `terrain` | 1078723247 | use `{"Box": (width, height)}` |
| `block` / `tile` | -1162017657 | single 1x1 terrain block |

Any other object id can be used with `CreateObj("custom", pos, tile_id=...)`.

Object settings are either object fields (`Position`, `Rotation`, `Scale`,
`Tag`, `Layer`, `Prefab`, `EntityId`, `Group`) or `ObjectProperty` names
(`Color`, `Killer`, `Sprite`, `Text`, `Width`, `Height`, ...). `Box` is a
shortcut for the `TerrainCorners` property.

```python
level.CreateObj("block", (2, 0)).settings({
    "Color": (1, 0, 0, 1),
    "Killer": True,
    "Sprite": "spike",
    "Rotation": 90,
}).pack()
```

### Level settings

```python
level.settings({
    "name": "Renamed",
    "laps": 3,
    "theme": "halloween",
    "author_time": "0:12.345",
    "gravity": (0, -50),
})
level.settings(disable_replays=True)
```

Supported keys include `name`, `level_id`, `level_version`,
`serialization_version`, `laps`, `theme`, `private`, `nova_level`,
`thumbnail`, `creation_date`, `update_date`, `author_time`,
`author_lap_times`, `silver_medal_time`, `gold_medal_time`, `default_music`,
`music_ids`, `gravity`, `color_palette`, `custom_background_color`,
`center_camera`, `allow_direction_change`, `disable_replays`,
`disable_revive_pads`, `disable_start_animation`, `enable_sensors`,
`disable_screen_rotation`.

### Scripts and variables

Scripts and variables live in separate modules:

```python
from exolvl import exoscript, exovar

script = exoscript.Script("demo", level=level)
script.condition(True)
script.parameter("speed", "float", 1.5)
script.variable("count", "int", 0)
script.action("Wait", duration=1.0).pack()
script.action("SetVariable", variable=0, value=5).pack()
script.pack()

exovar.Var("score", "int", 0, level=level).pack()
```

`exoscript.nova()` (alias `exoscript.value()`) converts plain Python values to
`NovaValue`. Lists of ints become object sets; two-number tuples become
vectors.

### Legacy scripts

```python
from exolvl import exolegacy

script = exolegacy.LegacyScript("old")
script.action("Wait", duration=1)
script.action(exolegacy.OldActionType.Move, wait=True)
legacy_script = script.pack()
```

Legacy scripts are standalone values; the current `.exolvl` format stores
legacy scripts as opaque ids. `exolegacy` targets the legacy editor, which has
a smaller feature set than the newer editor: newer features such as NovaScript,
NovaValue and global variables are only available through `exoscript` and
`exovar`.

## Creating a level

```python
level = exolvl.Exolvl.new()
level.local_level.level_name = "My level"
level.save("my-level.exolvl")
```

## Editing objects

```python
from exolvl import Color, Object, ObjectProperty, Vec2

obj = Object(entity_id=1, tile_id=0, position=Vec2(10.0, 20.0))
obj.properties.append(ObjectProperty.create("Color", Color(1.0, 0.0, 0.0, 1.0)))
level.level_data.objects.append(obj)
```

Object properties and actions are tagged unions. Use
`ObjectProperty.create(name, value)` and `ActionType.create(name, **fields)`
with the names from `ObjectPropertyKind` and `ACTION_NAMES`.

## NovaScript

```python
from exolvl import Action, ActionType, NovaScript, NovaValue

wait = Action(action_type=ActionType.create("Wait", duration=NovaValue.new_float(1.5)))
script = NovaScript(script_name="demo", actions=[wait])
level.level_data.nova_scripts.append(script)
```

## Timestamps

```python
level.local_level.creation_date = exolvl.CsDateTime.now()
print(level.local_level.creation_date.dt)  # aware UTC datetime
```

`CsDateTime` keeps the format's 100 nanosecond precision, so timestamps
round-trip exactly. It accepts plain `datetime` objects too.

## Images

```python
from PIL import Image

frame = exolvl.Image.from_pil(Image.open("frame.png"))
level.level_data.patterns[0].pattern_frames.append(frame)
```

`Image` stores the raw bytes exactly as they appear in the file. Pillow is an
optional dependency (`pip install "exolvl[images]"`).

## Command line

```bash
exolvl info level.exolvl          # print a summary
exolvl roundtrip level.exolvl     # verify a byte-for-byte round-trip
exolvl extract level.exolvl raw.bin
exolvl compress raw.bin level.exolvl
```

## Compatibility notes

- Targets serialization version 23 and reads the version-gated fields of
  older levels.
- Unknown `DynamicType` and `StaticType` ids are preserved when writing.
- Strings are stored as a LEB128 byte length followed by UTF-8 bytes.
- The `unknown*` fields exposed on some types are preserved verbatim.

## License

Licensed under either of

- Apache License, Version 2.0 ([LICENSE-APACHE](LICENSE-APACHE))
- MIT license ([LICENSE-MIT](LICENSE-MIT))

at your option. This is the same dual license as the upstream Rust crate.
