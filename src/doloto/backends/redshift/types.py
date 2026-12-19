import builtins
import dataclasses as dcs
import typing as t

from sqlglot import expressions as exp

from doloto.families.sql import refs
from doloto.families.sql import types as sql_types


# TODO: eq case-sensitive, Redshift folds even quoted names to lowercase by default
@dcs.dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class _RedshiftRef(refs.AbstractSqlRef):
    DIALECT: t.ClassVar[sql_types.Dialects] = sql_types.Dialects.REDSHIFT
    database: str
    schema: str

    def schema_ref(self) -> "RedshiftSchemaRef":
        return RedshiftSchemaRef(database=self.database, schema=self.schema)


@dcs.dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class RedshiftSchemaRef(_RedshiftRef):
    pass


@dcs.dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class RedshiftObjectRef(_RedshiftRef):
    object: str

    __hash__ = refs.AbstractSqlRef.__hash__

    def __eq__(self, other: builtins.object) -> bool:
        if not isinstance(other, RedshiftObjectRef):
            return NotImplemented
        return self._level_eq(RedshiftObjectRef, other)


@dcs.dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class RedshiftPropertyRef(_RedshiftRef):
    object: str
    property: str

    __hash__ = refs.AbstractSqlRef.__hash__

    def __eq__(self, other: builtins.object) -> bool:
        if not isinstance(other, RedshiftPropertyRef):
            return NotImplemented
        return self._level_eq(RedshiftPropertyRef, other)

    def object_ref(self) -> RedshiftObjectRef:
        return RedshiftObjectRef(
            database=self.database,
            schema=self.schema,
            object=self.object,
        )


# ---------------------------------------------------------------------------
# Concrete refs
# ---------------------------------------------------------------------------


@dcs.dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class RedshiftTableRef(RedshiftObjectRef):
    def to_table(self) -> exp.Table:
        return exp.table_(
            self.object,
            db=self.schema,
            catalog=self.database,
            quoted=True,
        )


@dcs.dataclass(frozen=True, kw_only=True, slots=True, eq=False)
class RedshiftColumnRef(RedshiftPropertyRef):
    def to_column(self) -> exp.Column:
        return exp.column(
            self.property,
            table=self.object,
            db=self.schema,
            catalog=self.database,
            quoted=True,
        )
