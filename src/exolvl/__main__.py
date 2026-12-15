"""Command line interface for :mod:`exolvl`."""

from __future__ import annotations

import argparse
import json
import pprint
import sys
from typing import Optional, Sequence

from .decompile import decompile as decompile_level
from .gzip import compress as gzip_compress
from .gzip import extract as gzip_extract
from .gzip import is_gzip
from .tools import extract_assets, inspect_level
from .types.exolvl import Exolvl


def _format_duration(value) -> str:
    total = value.total_seconds()
    minutes, seconds = divmod(total, 60)
    return f"{int(minutes)}:{seconds:06.3f}"


def _info(path: str) -> int:
    with open(path, "rb") as handle:
        raw = handle.read()
    level = Exolvl.from_bytes(raw)
    local = level.local_level
    data = level.level_data

    print(f"file:                 {path}")
    print(f"name:                 {local.level_name}")
    print(f"level id:             {local.level_id}")
    print(f"level version:        {local.level_version}")
    print(f"serialization version:{local.serialization_version:>4}")
    print(f"theme:                {data.theme.value}")
    print(f"laps:                 {data.laps}")
    print(f"author time:          {_format_duration(data.author_time)}")
    print(f"silver time:          {_format_duration(data.silver_medal_time)}")
    print(f"gold time:            {_format_duration(data.gold_medal_time)}")
    print(f"objects:              {len(data.objects)}")
    print(f"layers:               {len(data.layers)}")
    print(f"prefabs:              {len(data.prefabs)}")
    print(f"brushes:              {len(data.brushes)}")
    print(f"patterns:             {len(data.patterns)}")
    print(f"nova scripts:         {len(data.nova_scripts)}")
    print(f"global variables:     {len(data.global_variables)}")
    print(f"compressed:           {is_gzip(raw)}")
    print(f"size on disk:         {len(raw)} bytes")
    print(f"decompressed size:    {len(level.to_bytes())} bytes")
    return 0


def _roundtrip(path: str) -> int:
    with open(path, "rb") as handle:
        raw = handle.read()
    original = gzip_extract(raw) if is_gzip(raw) else raw
    level = Exolvl.read(original)
    written = level.to_bytes()
    if written == original:
        print(f"OK    {path} ({len(original)} bytes)")
        return 0
    position = next((i for i, (a, b) in enumerate(zip(original, written)) if a != b), None)
    print(f"DIFF  {path}: original {len(original)} bytes, written {len(written)} bytes")
    if position is not None:
        print(f"      first difference at byte {position}")
    return 1


def _extract(path: str, output: str) -> int:
    with open(path, "rb") as handle:
        raw = handle.read()
    data = gzip_extract(raw) if is_gzip(raw) else raw
    with open(output, "wb") as handle:
        handle.write(data)
    print(f"wrote {len(data)} bytes to {output}")
    return 0


def _compress(path: str, output: str) -> int:
    with open(path, "rb") as handle:
        raw = handle.read()
    data = gzip_extract(raw) if is_gzip(raw) else raw
    with open(output, "wb") as handle:
        handle.write(gzip_compress(data))
    print(f"wrote {output}")
    return 0


def _inspect(path: str, as_json: bool, include_data: bool) -> int:
    tree = inspect_level(path, include_data=include_data)
    if as_json:
        print(json.dumps(tree, indent=2))
    else:
        pprint.pprint(tree, width=100)
    return 0


def _extract_assets(path: str, output: str) -> int:
    written = extract_assets(path, output)
    for item in written:
        print(item)
    print(f"wrote {len(written)} asset(s) to {output}")
    return 0


def _decompile(
    path: str,
    output: Optional[str] = None,
    export_path: Optional[str] = None,
    compress: Optional[bool] = None,
    obfuscate: bool = False,
) -> int:
    code = decompile_level(
        path,
        output=output,
        export_path=export_path,
        compress=compress,
        export_obfuscate=obfuscate,
    )
    if output:
        print(f"wrote {output}")
    else:
        print(code, end="")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="exolvl", description="Inspect and convert Exoracer .exolvl files.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    info = subparsers.add_parser("info", help="print a summary of a level")
    info.add_argument("file")

    roundtrip = subparsers.add_parser("roundtrip", help="check that a level round-trips byte for byte")
    roundtrip.add_argument("file")

    extract = subparsers.add_parser("extract", help="decompress a .exolvl file")
    extract.add_argument("file")
    extract.add_argument("output")

    compress = subparsers.add_parser("compress", help="gzip compress a raw level file")
    compress.add_argument("file")
    compress.add_argument("output")

    inspect = subparsers.add_parser("inspect", help="print the parsed level tree")
    inspect.add_argument("file")
    inspect.add_argument("--json", action="store_true", help="emit JSON instead of pretty text")
    inspect.add_argument("--include-data", action="store_true", help="include base64 byte fields")

    assets = subparsers.add_parser(
        "extract-assets", help="write embedded pattern and prefab images to a directory"
    )
    assets.add_argument("file")
    assets.add_argument("output")

    decompile_parser = subparsers.add_parser(
        "decompile", help="convert a level into editable exopython code"
    )
    decompile_parser.add_argument("file")
    decompile_parser.add_argument("-o", "--output", help="write Python code to this file")
    decompile_parser.add_argument(
        "--export",
        dest="export_path",
        help="path the generated code exports the rebuilt level to",
    )
    compression = decompile_parser.add_mutually_exclusive_group()
    compression.add_argument("--compress", dest="compress", action="store_true", default=None)
    compression.add_argument("--no-compress", dest="compress", action="store_false")
    decompile_parser.add_argument(
        "--obfuscate",
        action="store_true",
        help="make the generated code re-obfuscate the rebuilt level",
    )

    args = parser.parse_args(argv)
    if args.command == "info":
        return _info(args.file)
    if args.command == "roundtrip":
        return _roundtrip(args.file)
    if args.command == "extract":
        return _extract(args.file, args.output)
    if args.command == "compress":
        return _compress(args.file, args.output)
    if args.command == "inspect":
        return _inspect(args.file, args.json, args.include_data)
    if args.command == "extract-assets":
        return _extract_assets(args.file, args.output)
    if args.command == "decompile":
        return _decompile(
            args.file,
            args.output,
            args.export_path,
            args.compress,
            args.obfuscate,
        )
    parser.error(f"unknown command: {args.command}")
    return 2


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
