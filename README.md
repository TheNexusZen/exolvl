# ExoPython (`exolvl`)

Write, decompile, and script Exoracer (`.exolvl`) levels in Python.

The `exolvl` distribution contains two importable packages:

- `exopython` - the high-level builder and decompiler API
- `exolvl` - a low-level, Rust-compatible reader/writer for the whole format

## Install

```bash
pip install exolvl
# Optional Pillow support for image conversion:
pip install "exolvl[images]"
```

---

## Make a Level

```python
import exopython as exo

settings = {
    "uuid": "11111111-2222-3333-4444-555555555555",
    "bg_type": "Mountains",
    "gravity": (0.0, -74.0),
}

lvl = exo.init("My First Level", settings)

exo.CreateObj("terrain", (0, -2)).settings({"Box": (40, 2)}).pack()
exo.CreateObj("start", (-15, 0)).pack()
exo.CreateObj("finish", (15, 0)).pack()

lvl.export("my_level.exolvl")
```

`exo.init(...)` accepts a settings dictionary, keyword arguments, or both:

```python
exo.init("My First Level", {"bg_type": "Mountains"})
exo.init("My First Level", bg_type="Mountains", gravity=(0.0, -74.0))
exo.init(settings={"name": "My First Level", "laps": 3})
```

Pass `uuid` (alias `level_id`) to keep the same level identity when you
re-export. Exoracer uses it to detect that the file updates an existing level
and offers to overwrite it.

---

## Add a Script & Reusable Functions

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

Functions can also be built with the dictionary style:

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

---

## Medals & Level Settings

```python
lvl.medals(author="0:12.345", gold=15.0, silver=20.0)

lvl.settings({
    "laps": 3,
    "theme": "halloween",
    "private": True,
    "disable_replays": True,
})
```

Medal values accept seconds or `MM:SS.mmm` strings. The settings keys
`author_time`, `gold_medal_time` and `silver_medal_time` accept the same
values, and `author`, `gold` and `silver` are aliases.

---

## Decompile a Level

Turn an existing `.exolvl` back into editable Python:

```python
import exolvl

code = exolvl.decompile("my_level.exolvl", out_py="my_level.py")
```

The generated script rebuilds level settings, layers, objects, global
variables and NovaScripts using the `exopython` API. Run it to export a new
level:

```bash
python my_level.py
```

`decompile(...)` also accepts raw bytes, an `Exolvl` instance, or a file-like
object. Use `export_path=...` to choose the output path used inside the
generated script, and `compress=False` to write an uncompressed level.

CLI shortcut:

```bash
exolvl decompile my_level.exolvl -o my_level.py
```

---

## Faithful Rust `exolvl` Port

The package also ships a 1:1 Python port of the Rust
[`exolvl`](https://github.com/sillisia/exolvl) crate as `exolvl`.
It is a low-level, byte-for-byte compatible reader/writer for the whole
`.exolvl` format, including NovaScript actions, legacy scripts, brushes,
prefabs, patterns, and fields the library does not understand.

```python
import exolvl

level = exolvl.load("my_level.exolvl")   # handles the game's gzip
print(level.local_level.level_name)

level.local_level.level_name = "Renamed"
exolvl.save("renamed.exolvl", level)
```

Unlike the high-level `exopython` builder API, `exolvl` mirrors the Rust types
one-to-one (`Exolvl`, `LevelData`, `NovaScript`, `ActionType`, ...), which is
useful when you need exact control or want to inspect a file without
re-encoding it.

---

## Command Line

```bash
exolvl info level.exolvl
exolvl roundtrip level.exolvl
exolvl extract level.exolvl raw.bin
exolvl compress raw.bin level.exolvl
exolvl decompile level.exolvl -o level.py
```

---

## License

MIT
