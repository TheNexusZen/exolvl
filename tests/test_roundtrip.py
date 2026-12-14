"""Byte-for-byte round-trip tests using the upstream sample levels."""

from __future__ import annotations

from pathlib import Path

import pytest

import exolvl
from exolvl.gzip import extract

DATA = Path(__file__).parent / "data"
SAMPLES = sorted(DATA.glob("*.exolvl"))


@pytest.mark.parametrize("path", SAMPLES, ids=[p.name for p in SAMPLES])
def test_sample_roundtrip(path: Path) -> None:
    raw = path.read_bytes()
    original = extract(raw)
    level = exolvl.Exolvl.from_bytes(raw)
    assert level.to_bytes() == original


@pytest.mark.parametrize("path", SAMPLES, ids=[p.name for p in SAMPLES])
def test_sample_compressed_roundtrip(path: Path) -> None:
    raw = path.read_bytes()
    level = exolvl.Exolvl.from_bytes(raw)
    compressed = level.to_bytes(compress=True)
    assert exolvl.Exolvl.from_bytes(compressed).to_bytes() == level.to_bytes()


@pytest.mark.parametrize("path", SAMPLES, ids=[p.name for p in SAMPLES])
def test_cli_roundtrip(path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    from exolvl.__main__ import main

    assert main(["roundtrip", str(path)]) == 0
    assert "OK" in capsys.readouterr().out
