import builtins
import dataclasses as dcs
import typing as t

from sqlglot import expressions as exp

from doloto.families.sql import refs
from doloto.families.sql import types as sql_types


@dcs.dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class _PgRef(refs.AbstractSqlRef):
    DIALECT: t.ClassVar[sql_types.Dialects] = sql_types.Dialects.POSTGRES
    database: str
    schema: str

    def schema_ref(self) -> "PgSchemaRef":
        return PgSchemaRef(database=self.database, schema=self.schema)


@dcs.dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class PgSchemaRef(_PgRef):
    pass


@dcs.dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class PgObjectRef(_PgRef):
    object: str

    __hash__ = refs.AbstractSqlRef.__hash__

    def __eq__(self, other: builtins.object) -> bool:
        if not isinstance(other, PgObjectRef):
            return NotImplemented
        return self._level_eq(PgObjectRef, other)


@dcs.dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class PgPropertyRef(_PgRef):
    object: str
    property: str

    __hash__ = refs.AbstractSqlRef.__hash__

    def __eq__(self, other: builtins.object) -> bool:
        if not isinstance(other, PgPropertyRef):
            return NotImplemented
        return self._level_eq(PgPropertyRef, other)

    def object_ref(self) -> PgObjectRef:
        return PgObjectRef(
            database=self.database,
            schema=self.schema,
            object=self.object,
        )


# ---------------------------------------------------------------------------
# Concrete refs
# ---------------------------------------------------------------------------


@dcs.dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class PgTableRef(PgObjectRef):
    def to_table(self) -> exp.Table:
        return exp.table_(
            self.object,
            db=self.schema,
            catalog=self.database,
            quoted=True,
        )


@dcs.dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class PgColumnRef(PgPropertyRef):
    def to_column(self) -> exp.Column:
        return exp.column(
            self.property,
            table=self.object,
            db=self.schema,
            catalog=self.database,
            quoted=True,
        )
