from __future__ import annotations

import typing as t

from sqlglot import expressions as exp


if t.TYPE_CHECKING:
    from doloto.families.sql import types as sql_types


def render_create_schema(
    *,
    db_schema: str,
    dialect: sql_types.Dialects,
    if_not_exists: bool = False,
) -> str:
    create = exp.Create(
        this=exp.Table(db=exp.to_identifier(db_schema)),
        kind="SCHEMA",
        exists=if_not_exists,
    )
    ddl: str = create.sql(dialect=dialect, identify=True)
    return ddl


def render_drop_schema(
    *,
    db_schema: str,
    dialect: sql_types.Dialects,
    if_exists: bool = False,
    cascade: bool = False,
) -> str:
    schema = exp.Table(db=exp.to_identifier(db_schema))
    # TODO: drop `this=` once sqlglot < 30 is unsupported (`tables=` since 30)
    drop = exp.Drop(
        this=schema,
        tables=[schema.copy()],
        kind="SCHEMA",
        exists=if_exists,
        cascade=cascade,
    )
    ddl: str = drop.sql(dialect=dialect, identify=True)
    return ddl
