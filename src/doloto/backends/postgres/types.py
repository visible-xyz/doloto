import builtins
import dataclasses as dcs
import typing as t

from sqlglot import expressions as exp

from doloto.families.sql import refs
from doloto.families.sql import types as sql_types


@dcs.dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class _PostgresRef(refs.AbstractSqlRef):
    DIALECT: t.ClassVar[sql_types.Dialects] = sql_types.Dialects.POSTGRES
    database: str
    schema: str

    def schema_ref(self) -> "PostgresSchemaRef":
        return PostgresSchemaRef(database=self.database, schema=self.schema)


@dcs.dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class PostgresSchemaRef(_PostgresRef):
    pass


@dcs.dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class PostgresObjectRef(_PostgresRef):
    object: str

    __hash__ = refs.AbstractSqlRef.__hash__

    def __eq__(self, other: builtins.object) -> bool:
        if not isinstance(other, PostgresObjectRef):
            return NotImplemented
        return self._level_eq(PostgresObjectRef, other)


@dcs.dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class PostgresPropertyRef(_PostgresRef):
    object: str
    property: str

    __hash__ = refs.AbstractSqlRef.__hash__

    def __eq__(self, other: builtins.object) -> bool:
        if not isinstance(other, PostgresPropertyRef):
            return NotImplemented
        return self._level_eq(PostgresPropertyRef, other)

    def object_ref(self) -> PostgresObjectRef:
        return PostgresObjectRef(
            database=self.database,
            schema=self.schema,
            object=self.object,
        )


# ---------------------------------------------------------------------------
# Concrete refs
# ---------------------------------------------------------------------------


@dcs.dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class PostgresTableRef(PostgresObjectRef):
    def to_table(self) -> exp.Table:
        return exp.table_(
            self.object,
            db=self.schema,
            catalog=self.database,
            quoted=True,
        )


@dcs.dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class PostgresColumnRef(PostgresPropertyRef):
    def to_column(self) -> exp.Column:
        return exp.column(
            self.property,
            table=self.object,
            db=self.schema,
            catalog=self.database,
            quoted=True,
        )
