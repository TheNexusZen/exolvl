"""Legacy (old editor) script types.

These types are part of the upstream crate's public API. The current
``.exolvl`` format stores legacy scripts as opaque ids in
:attr:`~exolvl.types.level.LevelData.scripts`, so these classes are provided
for completeness and for parsing older data.
"""

from __future__ import annotations

import uuid as _uuid
from dataclasses import dataclass, field
from enum import IntEnum

from ..binary import Reader, Writer
from ..datetime_cs import CsDateTime, read_datetime, write_datetime
from ..errors import InvalidOldActionType
from .primitives import read_uuid, write_uuid


class OldActionType(IntEnum):
    """The action type of a legacy script action."""

    RunScript = 0
    StopScripts = 1
    Wait = 2
    WaitFrames = 3
    Move = 4
    Jump = 5
    Slam = 6
    Charge = 7
    Scale = 8
    Rotate = 9
    RotateAround = 10
    SetDirection = 11
    Activate = 12
    Deactivate = 13
    PlaySound = 14
    PlayMusic = 15
    SetCinematic = 16
    SetInputEnabled = 17
    PanCameraToObject = 18
    CameraFollowPlayer = 19
    ShowGameText = 20
    SetVulnerable = 21
    Color = 22
    Damage = 23
    Kill = 24
    Finish = 25
    SetGravity = 26
    SetVelocity = 27


@dataclass
class OldActionProperty:
    """A name/value property of a legacy action."""

    name: str = ""
    value: str = ""

    @classmethod
    def read(cls, reader: Reader) -> "OldActionProperty":
        return cls(reader.read_string(), reader.read_string())

    def write(self, writer: Writer) -> None:
        writer.write_string(self.name)
        writer.write_string(self.value)


@dataclass
class OldAction:
    """A single action in a legacy script."""

    action_type: OldActionType = OldActionType.RunScript
    wait: bool = False
    properties: list[OldActionProperty] = field(default_factory=list)

    @classmethod
    def read(cls, reader: Reader) -> "OldAction":
        value = reader.read_i32()
        try:
            action_type = OldActionType(value)
        except ValueError as exc:
            raise InvalidOldActionType(value) from exc
        return cls(action_type, reader.read_bool(), reader.read_vec(OldActionProperty.read))

    def write(self, writer: Writer) -> None:
        writer.write_i32(int(self.action_type))
        writer.write_bool(self.wait)
        writer.write_vec(self.properties, lambda w, value: value.write(w))


@dataclass
class Script:
    """A legacy script."""

    script_id: _uuid.UUID = field(default_factory=lambda: _uuid.UUID(int=0))
    name: str = ""
    creation_date: CsDateTime = field(default_factory=lambda: CsDateTime.from_ticks(0))
    actions: list[OldAction] = field(default_factory=list)

    @classmethod
    def read(cls, reader: Reader) -> "Script":
        return cls(
            read_uuid(reader),
            reader.read_string(),
            read_datetime(reader),
            reader.read_vec(OldAction.read),
        )

    def write(self, writer: Writer) -> None:
        write_uuid(writer, self.script_id)
        writer.write_string(self.name)
        write_datetime(writer, self.creation_date)
        writer.write_vec(self.actions, lambda w, value: value.write(w))
