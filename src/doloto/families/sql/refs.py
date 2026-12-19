import abc
from collections import abc as cabc
import dataclasses as dcs
import types
import typing as t

from sqlglot import expressions as exp

from doloto.families.sql import types as sql_types


type IdentifierQuoting = t.Literal["always", "auto", "unsafe_unquoted"]


# TODO: validate parts
@dcs.dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class AbstractSqlRef(abc.ABC):
    @property
    @abc.abstractmethod
    def DIALECT(self) -> sql_types.Dialects: ...

    def __hash__(self) -> int:
        return hash(self.as_tuple(with_dialect=True))

    def __eq__(self, other: object) -> bool:
        if type(other) is not type(self):
            return NotImplemented
        return self.as_tuple(with_dialect=True) == other.as_tuple(with_dialect=True)

    def _level_eq(self, level: type["AbstractSqlRef"], other: "AbstractSqlRef") -> bool:
        if self.as_tuple(with_dialect=True) != other.as_tuple(with_dialect=True):
            return False
        if type(self) is type(other):
            return True
        if type(self) is level:
            return True
        if type(other) is level:
            return True
        raise ValueError(f"one object as different kinds: {self!r} vs {other!r}")

    def qualname(self, *, quoting: IdentifierQuoting = "always") -> str:
        if quoting == "unsafe_unquoted":
            return ".".join(self.as_tuple())

        dialect = self.DIALECT.as_sqlglot()
        if quoting == "always":
            idents = (exp.to_identifier(part, quoted=True) for part in self.as_tuple())
            return ".".join(ident.sql(dialect=dialect) for ident in idents)

        if quoting != "auto":
            raise NotImplementedError(quoting)

        parts = []
        for part in self.as_tuple():
            if "." in part:
                part = exp.to_identifier(part, quoted=True).sql(dialect=dialect)
            parts.append(part)
        return ".".join(parts)

    def as_tuple(self, *, with_dialect: bool = False) -> tuple[str, ...]:
        if with_dialect:
            return self.DIALECT, *dcs.astuple(self)
        return dcs.astuple(self)

    def as_dict(self) -> cabc.Mapping[str, str]:
        return types.MappingProxyType(dcs.asdict(self))
