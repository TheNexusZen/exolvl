# Repository notes

`exolvl` is a pure-Python port of the Rust crate https://github.com/sillisia/exolvl.
The distribution is named `exolvl` and bundles both the `exolvl` low-level
package and the `exopython` DSL. It is published from
https://github.com/TheNexusZen/exolvl and is version 0.1.0.

## Layout

- `src/exolvl/` - the package (src layout, PEP 621 `pyproject.toml`)
- `src/exolvl/types/` - data types mirroring the Rust modules
- `src/exolvl/builder.py` - `Level` / `ObjectBuilder` Tkinter-style facade
- `src/exolvl/decompile.py` - level -> `exopython` source code decompiler
- `src/exolvl/exoscript.py`, `exovar.py`, `exolegacy.py` - low-level script/variable builders
- `src/exopython/` - user-facing DSL (`init`, `CreateObj`, `scripts`, `variables`)
- `src/exopython/scripts.py` - `@func`, `function(dict)`, `create`, `block`
- `src/exopython/variables.py` - type markers, `Var`, expressions
- `src/exopython/_context.py` - current-level state used by module-level helpers
- `tests/data/` - upstream `.exolvl` sample files used for round-trip tests
- `tests/test_decompile.py` - decompile -> exec -> byte-for-byte round-trip tests

## Commands

```bash
pip install -e ".[dev]"
python -m pytest -q
python -m build
python -m exolvl info tests/data/1.exolvl
python -m exolvl decompile tests/data/1.exolvl -o /tmp/1.py
```

## Invariants

- Every change must keep the sample files round-tripping byte for byte.
- Field order in `read`/`write` must match the Rust sources; do not reorder.
- `ActionType.write` writes the kind id, while `Action.write` writes the id
  itself and then calls `ActionType.write_fields`.
- Timestamps use the .NET `DateTime` binary format; see `datetime_cs.py`.
- `exolvl.load()` / `exolvl.init()` return `Level`, a subclass of `Exolvl`.
- `CreateObj(...).pack()` assigns entity ids and appends them to layer children.
- Object positions are used exactly as given; `grid=True` opts into half-integer cell centers.
- Tile ids for `start`, `finish`, `terrain` and `block` were inferred from the
  bundled sample levels; see `TILE_IDS` in `builder.py`.
- `exopython.init()` / `exopython.load()` set the current level; module-level
  `exopython.CreateObj()` delegates to it.
- `init(name, settings_dict)` is the preferred creation API. Settings override
  the positional name, and keyword arguments override settings.
- Use `exolvl.init(...)` or `exopython.init(...)`, not `Exolvl.new()`, for new
  levels; `Exolvl.new()` is the low-level constructor.
- `exolvl.save(path, level)` is the module-level save helper.
- `decompile(..., out_py=...)` is an alias for `output=`.
- `export(..., obfuscate=True)` encrypts the readable source with a local
  RSA-2048 key and stores it in `author_replay.data`; the private key lives in
  `~/.exopy_keys.txt` (mode 0600).
- `decompile` returns the stored source only when that private key is present;
  otherwise it returns protected bytecode. `use_stored=False` does not
  bypass the missing key.
- Obfuscation requires the optional `cryptography` dependency.
- Non-owner decompilation returns marshalled, zlib-compressed, XOR-packed
  bytecode (`obfuscate.pack_protected_python`); it preserves the original
  encrypted payload instead of re-keying the level.
- `exolvl.tools` provides `inspect_level` and `extract_assets`.
- `exolvl.replay` provides `ParsedReplay` and `ReplayFrame`.
- `exopython.stdlib` provides `flash`, `pulse`, `glide_between`, and `banner`.
- `exopython.scripts.Block` exposes the full action set, including camera,
  particle, dialogue, border/secondary color, repeat-for-each, and raw actions.
- `builder.TILE_IDS` includes start/finish/terrain/block/text/rect/
  rect_outline/sprite/booster/pattern_quad/arc.
- `@exoscript.func` inspects annotations (`exovar.ObjectSet`, etc.) and builds a
  function `NovaScript`; `exoscript.function(dict)` is the builder equivalent.
- Variable and parameter references use the id in `NovaValue.int_value`.
- The decompiler must keep its output executable and byte-for-byte lossless for
  every file in `tests/data/`; run `tests/test_decompile.py` after changes.
- Level UUIDs live in both `local_level.level_id` and `level_data.level_id`;
  setting one must set the other.
- Medal aliases (`author`, `gold`, `silver`) map to `author_time`,
  `gold_medal_time` and `silver_medal_time`; `medals()` sets all three.
- `exopython.init()` and `load()` clear the per-level function registry so a
  decompiled script cannot reattach functions from a previous level.
