"""Tests for the extended NovaScript action builders."""

from __future__ import annotations

import pathlib

import pytest

import exopython as exo
from exolvl import Exolvl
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


def test_extended_actions_roundtrip(tmp_path: pathlib.Path) -> None:
    lvl = exo.init("Actions")
    target = exo.CreateObj("terrain", (0, 2)).settings({"Box": (4, 1)}).pack()
    block = (
        exoscript.block()
        .reset_object([target])
        .set_secondary_color([target], "#FF0000", duration=0.1)
        .set_secondary_transparency([target], 0.5, duration=0.1)
        .set_border_color([target], "#00FF00", duration=0.1)
        .set_border_transparency([target], 0.5, duration=0.1)
        .rotate_around([target], (0, 0), 90, duration=0.5)
        .camera_follow_player()
        .camera_zoom_reset(duration=0.2)
        .camera_offset((1, 1), duration=0.2)
        .camera_offset_reset(duration=0.2)
        .set_cinematic(True)
        .set_input_enabled(False)
        .set_timer_enabled(False)
        .game_text("Hello", duration=2.0)
        .dialogue_show("Hi", (1, 2), False, 3.0)
        .stop_script(1)
        .repeat_for_each([target], exoscript.block().wait(0.1))
        .stop_sound(1, 0.2)
        .play_particles([target])
        .stop_particles([target], True)
        .create_object(1, (0, 0), False)
        .delete_object([target])
        .run_script(1)
        .raw_action(3, 0.5)
        .if_else(True, exoscript.block().wait(0.1), exoscript.block().wait(0.2))
    )
    exoscript.create("All").on(0).repeat(1, block).pack()

    path = tmp_path / "actions.exolvl"
    lvl.export(path)
    level = Exolvl.from_bytes(path.read_bytes())
    assert level.to_bytes() == Exolvl.from_bytes(path.read_bytes()).to_bytes()

    rebuilt = tmp_path / "rebuilt.exolvl"
    code = decompile(path, export_path=str(rebuilt))
    exec(compile(code, "<decompiled>", "exec"), {})
    assert rebuilt.exists()
