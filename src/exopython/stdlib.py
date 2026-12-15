"""Reusable NovaScript helpers."""

from __future__ import annotations

from typing import Any

from . import scripts as exoscript
from . import variables as exovar
from ._context import get_level


def _cached(key: str, builder: Any) -> Any:
    level = get_level()
    cache = getattr(level, "_stdlib_cache", None)
    if cache is None:
        cache = {}
        level._stdlib_cache = cache
    if key not in cache:
        cache[key] = builder()
    return cache[key]


def flash() -> Any:
    """Return a function that flashes an object between two colors."""

    def build() -> Any:
        @exoscript.func(name="std_flash")
        def _fn(
            target: exovar.ObjectSet,
            hi_color: exovar.Color = "#FFFFFF",
            base_color: exovar.Color = "#00F5FF",
            duration: exovar.Float = 0.15,
        ) -> Any:
            return (
                exoscript.block()
                .set_color(target, hi_color, duration=0.04, wait=True)
                .wait(duration)
                .set_color(target, base_color, duration=0.12, wait=True)
            )

        return _fn

    return _cached("flash", build)


def pulse() -> Any:
    """Return a function that scales an object up and back down."""

    def build() -> Any:
        @exoscript.func(name="std_pulse")
        def _fn(
            target: exovar.ObjectSet,
            big_scale: exovar.Vector = (1.35, 1.35),
            duration: exovar.Float = 0.15,
        ) -> Any:
            return (
                exoscript.block()
                .scale(target, big_scale, duration=duration, wait=True)
                .scale(target, (1.0, 1.0), duration=duration, wait=True)
            )

        return _fn

    return _cached("pulse", build)


def glide_between() -> Any:
    """Return a function that moves an object back and forth between points."""

    def build() -> Any:
        @exoscript.func(name="std_glide_between")
        def _fn(
            target: exovar.ObjectSet,
            pos_a: exovar.Vector = (0, 0),
            pos_b: exovar.Vector = (5, 0),
            duration: exovar.Float = 1.5,
        ) -> Any:
            return (
                exoscript.block()
                .move(target, pos_b, global_=True, duration=duration, wait=True)
                .move(target, pos_a, global_=True, duration=duration, wait=True)
            )

        return _fn

    return _cached("glide_between", build)


def banner() -> Any:
    """Return a function that briefly enlarges a text label."""

    def build() -> Any:
        @exoscript.func(name="std_banner")
        def _fn(
            label: exovar.ObjectSet,
            message: exovar.String = "HELLO",
            color: exovar.Color = "#FFE66D",
        ) -> Any:
            return (
                exoscript.block()
                .set_text(label, message)
                .set_color(label, color, duration=0.1)
                .scale(label, (1.25, 1.25), duration=0.12, wait=True)
                .scale(label, (1.0, 1.0), duration=0.12, wait=True)
            )

        return _fn

    return _cached("banner", build)


__all__ = ["banner", "flash", "glide_between", "pulse"]
