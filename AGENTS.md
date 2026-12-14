# Repository notes

`exolvl` is a pure-Python port of the Rust crate https://github.com/sillisia/exolvl.
The distribution is named `exopython` and bundles both the `exolvl` low-level
package and the `exopython` DSL. PyPI `exopython` currently points at the
existing TheNexusZen/ExoPython project (1.1.6); this tree is version 2.0.0.

## Layout

- `src/exolvl/` - the package (src layout, PEP 621 `pyproject.toml`)
- `src/exolvl/types/` - data types mirroring the Rust modules
- `src/exolvl/builder.py` - `Level` / `ObjectBuilder` Tkinter-style facade
- `src/exolvl/exoscript.py`, `exovar.py`, `exolegacy.py` - low-level script/variable builders
- `src/exopython/` - user-facing DSL (`init`, `CreateObj`, `scripts`, `variables`)
- `src/exopython/scripts.py` - `@func`, `function(dict)`, `create`, `block`
- `src/exopython/variables.py` - type markers, `Var`, expressions
- `src/exopython/_context.py` - current-level state used by module-level helpers
- `tests/data/` - upstream `.exolvl` sample files used for round-trip tests

## Commands

```bash
pip install -e ".[dev]"
python -m pytest -q
python -m build
python -m exolvl info tests/data/1.exolvl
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
- `@exoscript.func` inspects annotations (`exovar.ObjectSet`, etc.) and builds a
  function `NovaScript`; `exoscript.function(dict)` is the builder equivalent.
- Variable and parameter references use the id in `NovaValue.int_value`.
