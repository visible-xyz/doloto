import builtins
import dataclasses as dcs
import typing as t

from sqlglot import expressions as exp

from doloto.families.sql import refs
from doloto.families.sql import types as sql_types


@dcs.dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class _ClickHouseRef(refs.AbstractSqlRef):
    DIALECT: t.ClassVar[sql_types.Dialects] = sql_types.Dialects.CLICKHOUSE
    database: str


@dcs.dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class ClickHouseObjectRef(_ClickHouseRef):
    object: str

    __hash__ = refs.AbstractSqlRef.__hash__

    def __eq__(self, other: builtins.object) -> bool:
        if not isinstance(other, ClickHouseObjectRef):
            return NotImplemented
        return self._level_eq(ClickHouseObjectRef, other)


@dcs.dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class ClickHousePropertyRef(_ClickHouseRef):
    object: str
    property: str

    __hash__ = refs.AbstractSqlRef.__hash__

    def __eq__(self, other: builtins.object) -> bool:
        if not isinstance(other, ClickHousePropertyRef):
            return NotImplemented
        return self._level_eq(ClickHousePropertyRef, other)

    def object_ref(self) -> ClickHouseObjectRef:
        return ClickHouseObjectRef(database=self.database, object=self.object)


# ---------------------------------------------------------------------------
# Concrete refs
# ---------------------------------------------------------------------------


@dcs.dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class ClickHouseTableRef(ClickHouseObjectRef):
    def to_table(self) -> exp.Table:
        return exp.table_(self.object, db=self.database, quoted=True)


@dcs.dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class ClickHouseColumnRef(ClickHousePropertyRef):
    def to_column(self) -> exp.Column:
        return exp.column(
            self.property,
            table=self.object,
            db=self.database,
            quoted=True,
        )
