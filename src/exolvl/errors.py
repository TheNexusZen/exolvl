"""Errors raised by :mod:`exolvl`."""

from __future__ import annotations


class ExolvlError(Exception):
    """Base class for every error raised by this library."""


class WrongMagic(ExolvlError):
    """The file does not start with the expected ``NYA^`` magic number."""

    def __init__(self) -> None:
        super().__init__("wrong magic number (expected b'NYA^')")


class UnexpectedEndOfFile(ExolvlError):
    """The data ended before a value could be fully read."""

    def __init__(self, wanted: int, got: int) -> None:
        self.wanted = wanted
        self.got = got
        super().__init__(f"unexpected end of file: wanted {wanted} bytes, got {got}")


class InvalidDynamicType(ExolvlError):
    """A :class:`~exolvl.types.script.DynamicType` value is invalid."""

    def __init__(self, value: int) -> None:
        self.value = value
        super().__init__(f"invalid dynamic type: {value}")


class InvalidStaticType(ExolvlError):
    """A :class:`~exolvl.types.script.StaticType` value is invalid."""

    def __init__(self, value: int) -> None:
        self.value = value
        super().__init__(f"invalid static type: {value}")


class InvalidObjectPropertyType(ExolvlError):
    """An object property type value is invalid."""

    def __init__(self, value: int) -> None:
        self.value = value
        super().__init__(f"invalid object property type: {value}")


class InvalidOldActionType(ExolvlError):
    """An old (legacy) action type value is invalid."""

    def __init__(self, value: int) -> None:
        self.value = value
        super().__init__(f"invalid old action type: {value}")


class InvalidActionType(ExolvlError):
    """A script action type value is invalid."""

    def __init__(self, value: int) -> None:
        self.value = value
        super().__init__(f"invalid action type: {value}")


class InvalidTheme(ExolvlError):
    """A level theme name is not recognised."""

    def __init__(self, value: str) -> None:
        self.value = value
        super().__init__(f"invalid theme: {value!r}")


class InvalidUuid(ExolvlError):
    """A UUID string could not be parsed."""

    def __init__(self, value: str) -> None:
        self.value = value
        super().__init__(f"invalid UUID: {value!r}")


class ImageError(ExolvlError):
    """An image could not be encoded or decoded."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
