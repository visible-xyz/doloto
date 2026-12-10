import dataclasses as dcs
import enum
import typing as t

from doloto import datatypes
from doloto.backends.redshift import exceptions as excs


class Scalars(datatypes.BackendScalars):
    SUPER = enum.auto()


@dcs.dataclass(frozen=True, kw_only=True, slots=True)
class Varchar(datatypes.BackendDataType):
    MAX_BYTE_LENGTH: t.ClassVar[int] = 65535

    byte_length: int

    def __post_init__(self) -> None:
        if not 1 <= self.byte_length <= self.MAX_BYTE_LENGTH:
            raise excs.UnsupportedVarcharByteLengthExc(byte_length=self.byte_length)


def as_string(column_type: Scalars | Varchar) -> str:
    if isinstance(column_type, Varchar):
        return f"varchar({column_type.byte_length})"
    if isinstance(column_type, Scalars):
        return column_type.value
    raise ValueError(f"unknown column type: {column_type!r}")


def from_string(raw: str) -> Scalars | Varchar:
    if raw in Scalars:
        return Scalars(raw)

    label, bracket, params = raw.partition("(")

    args: tuple[str, ...] = ()
    if bracket:
        if not params.endswith(")"):
            raise ValueError(f"unknown column type: {raw!r}")
        args = tuple(arg.strip() for arg in params.removesuffix(")").split(","))

    match label, args:
        case "varchar", (byte_length,):
            return Varchar(byte_length=int(byte_length))

    raise ValueError(f"unknown column type: {raw!r}")
