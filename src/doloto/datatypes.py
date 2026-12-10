from __future__ import annotations

import dataclasses as dcs
import enum
import importlib
import typing as t
import zoneinfo

from miska import enums

from doloto import exceptions as excs


if t.TYPE_CHECKING:
    from doloto import core


class Scalars(enums.LowerCaseStrEnum):
    INT16 = enum.auto()
    INT32 = enum.auto()
    INT64 = enum.auto()
    FLOAT32 = enum.auto()
    FLOAT64 = enum.auto()
    DATE = enum.auto()
    BOOL = enum.auto()
    TEXT = enum.auto()
    JSON = enum.auto()

    @classmethod
    def get_integers(cls) -> tuple[Scalars, ...]:
        return cls.INT16, cls.INT32, cls.INT64


class BackendScalars(enums.LowerCaseStrEnum):
    pass


class BackendDataType:
    pass


@dcs.dataclass(frozen=True, kw_only=True, slots=True)
class Varchar:
    MAX_CHAR_LENGTH: t.ClassVar[int] = 16383  # Redshift cap: 65535 bytes / 4 per char

    char_length: int

    def __post_init__(self) -> None:
        if not 1 <= self.char_length <= self.MAX_CHAR_LENGTH:
            raise excs.DataTypeUnsupportedVarcharExc(char_length=self.char_length)


@dcs.dataclass(frozen=True, kw_only=True, slots=True)
class Decimal:
    MAX_PRECISION: t.ClassVar[int] = 38
    MAX_SCALE: t.ClassVar[int] = 37

    precision: int
    scale: int

    def __post_init__(self) -> None:
        if not 1 <= self.precision <= self.MAX_PRECISION:
            raise excs.DataTypeUnsupportedDecimalExc(
                precision=self.precision,
                scale=self.scale,
            )
        if not 0 <= self.scale <= min(self.precision, self.MAX_SCALE):
            raise excs.DataTypeUnsupportedDecimalExc(
                precision=self.precision,
                scale=self.scale,
            )


@dcs.dataclass(frozen=True, kw_only=True, slots=True)
class Timestamp:
    UNITS: t.ClassVar[frozenset[str]] = frozenset(("us",))

    unit: str
    tz_key: str | None

    def __post_init__(self) -> None:
        if self.unit not in self.UNITS:
            raise excs.DataTypeUnsupportedTimestampExc(
                unit=self.unit,
                tz_key=self.tz_key,
            )
        if self.tz_key is not None:
            try:
                zoneinfo.ZoneInfo(self.tz_key)
            except (zoneinfo.ZoneInfoNotFoundError, ValueError) as e:
                raise excs.DataTypeUnsupportedTimestampExc(
                    unit=self.unit,
                    tz_key=self.tz_key,
                ) from e

    @property
    def zone(self) -> zoneinfo.ZoneInfo | None:
        if self.tz_key is None:
            return None
        return zoneinfo.ZoneInfo(self.tz_key)

    @property
    def is_aware(self) -> bool:
        return self.tz_key is not None

    @property
    def is_naive(self) -> bool:
        return self.tz_key is None

    @property
    def is_utc(self) -> bool:
        return self.tz_key == "UTC"


@dcs.dataclass(frozen=True, kw_only=True, slots=True)
class Uuid:
    VERSIONS: t.ClassVar[frozenset[int]] = frozenset(range(1, 9))

    version: int

    def __post_init__(self) -> None:
        if self.version not in self.VERSIONS:
            raise excs.DataTypeUnsupportedUuidExc(version=self.version)


# canonical representations:
#   :redshift:super / :redshift:varchar(65535)
#   int32 / int64 / date / bool / text / json
#   uuid1 .. uuid8
#   timestamp / timestamptz / timestamptz(Europe/Moscow)
#   varchar(256)
#   decimal(10, 2)
_COLTYPES_BY_LABEL: t.Final[dict[str, core.ColumnDataType]] = {
    **{member.value.lower(): member for member in Scalars},
    **{f"uuid{version}": Uuid(version=version) for version in sorted(Uuid.VERSIONS)},
}
_LABELS_BY_COLTYPE: t.Final[dict[core.ColumnDataType, str]] = {
    col_type: label for label, col_type in _COLTYPES_BY_LABEL.items()
}

_BACKEND_SEPARATOR: t.Final = ":"
_BACKEND_MODULES_BY_NAME: t.Final[dict[str, str]] = {
    "redshift": "doloto.backends.redshift.datatypes",
}
_BACKEND_NAMES_BY_MODULE: t.Final[dict[str, str]] = {
    m: n for n, m in _BACKEND_MODULES_BY_NAME.items()
}


def _backend_as_string(column_type: BackendScalars | BackendDataType) -> str:
    module_name = type(column_type).__module__
    if module_name not in _BACKEND_NAMES_BY_MODULE:
        raise ValueError(f"unknown backend of column type: {column_type!r}")
    backend = _BACKEND_NAMES_BY_MODULE[module_name]
    module = importlib.import_module(_BACKEND_MODULES_BY_NAME[backend])
    backend_raw = module.as_string(column_type)
    return f"{_BACKEND_SEPARATOR}{backend}{_BACKEND_SEPARATOR}{backend_raw}"


def _backend_from_string(raw: str) -> BackendScalars | BackendDataType:
    _, backend, backend_raw = raw.split(_BACKEND_SEPARATOR, 2)
    if backend not in _BACKEND_MODULES_BY_NAME:
        raise ValueError(f"unknown backend of column type: {raw!r}")
    module = importlib.import_module(_BACKEND_MODULES_BY_NAME[backend])
    return t.cast(BackendScalars | BackendDataType, module.from_string(backend_raw))


def as_string(column_type: core.ColumnDataType) -> str:
    if isinstance(column_type, (BackendScalars, BackendDataType)):
        return _backend_as_string(column_type)
    if isinstance(column_type, Timestamp):
        if column_type.is_naive:
            return "timestamp"
        if column_type.is_utc:
            return "timestamptz"
        return f"timestamptz({column_type.tz_key})"
    if isinstance(column_type, Varchar):
        return f"varchar({column_type.char_length})"
    if isinstance(column_type, Decimal):
        return f"decimal({column_type.precision}, {column_type.scale})"
    if column_type in _LABELS_BY_COLTYPE:
        return _LABELS_BY_COLTYPE[column_type]
    raise ValueError(f"unknown column type: {column_type!r}")


@t.overload
def from_string(
    raw: str,
    *,
    passthrough_none: t.Literal[False] = False,
) -> core.ColumnDataType: ...


@t.overload
def from_string(
    raw: str | None,
    *,
    passthrough_none: t.Literal[True],
) -> core.ColumnDataType | None: ...


def from_string(
    raw: str | None,
    *,
    passthrough_none: bool = False,
) -> core.ColumnDataType | None:
    if raw is None:
        if passthrough_none:
            return None
        raise ValueError(f"unknown column type: {raw!r}")

    if raw.startswith(_BACKEND_SEPARATOR):
        return _backend_from_string(raw)

    if raw in _COLTYPES_BY_LABEL:
        return _COLTYPES_BY_LABEL[raw]

    label, bracket, params = raw.partition("(")

    args: tuple[str, ...] = ()
    if bracket:
        if not params.endswith(")"):
            raise ValueError(f"unknown column type: {raw!r}")
        args = tuple(arg.strip() for arg in params.removesuffix(")").split(","))

    match label, args:
        case "timestamp", ():
            return Timestamp(unit="us", tz_key=None)
        case "timestamptz", ():
            return Timestamp(unit="us", tz_key="UTC")
        case "timestamptz", (tz_key,):
            return Timestamp(unit="us", tz_key=tz_key)
        case "varchar", (char_length,):
            return Varchar(char_length=int(char_length))
        case "decimal", (precision, scale):
            return Decimal(precision=int(precision), scale=int(scale))

    raise ValueError(f"unknown column type: {raw!r}")
