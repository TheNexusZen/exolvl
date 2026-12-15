"""Tests for the reusable NovaScript stdlib helpers."""

from __future__ import annotations

import pathlib

import pytest

import exopython as exo
from exolvl.decompile import decompile
from exopython import _context, scripts as exoscript


@pytest.fixture(autouse=True)
def _restore_context():
    previous_level = _context.get_level()
    previous_functions = dict(exoscript._FUNCTIONS)
    yield
    _context.set_level(previous_level)
    exoscript._FUNCTIONS.clear()
    exoscript._FUNCTIONS.update(previous_functions)


def test_stdlib_helpers_build_and_roundtrip(tmp_path: pathlib.Path) -> None:
    lvl = exo.init("Stdlib")
    platform = exo.CreateObj("terrain", (0, 2)).settings({"Box": (6, 1)}).pack()
    label = exo.CreateObj("text", (0, 6)).settings({"Text": "HI"}).pack()

    flash = exo.stdlib.flash()
    pulse = exo.stdlib.pulse()
    glide = exo.stdlib.glide_between()
    banner = exo.stdlib.banner()
    assert flash is exo.stdlib.flash()

    block = (
        exoscript.block()
        .call(flash, [platform], "#FF4D6D", "#00F5FF", wait=True)
        .call(pulse, [platform], (1.5, 1.5), wait=True)
        .call(glide, [platform], (0, 2), (5, 2), wait=True)
        .call(banner, [label], "HELLO", "#FFE66D", wait=True)
    )
    exoscript.create("Demo").on(0).repeat(1, block).pack()

    path = tmp_path / "stdlib.exolvl"
    lvl.export(path)
    names = {script.script_name for script in lvl.level_data.nova_scripts}
    assert {
        "std_flash",
        "std_pulse",
        "std_glide_between",
        "std_banner",
        "Demo",
    } <= names

    rebuilt = tmp_path / "rebuilt.exolvl"
    code = decompile(path, export_path=str(rebuilt))
    exec(compile(code, "<decompiled>", "exec"), {})
    assert rebuilt.exists()
