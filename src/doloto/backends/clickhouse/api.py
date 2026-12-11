from __future__ import annotations

import typing as t

from sqlglot import expressions as exp

from doloto.backends.clickhouse import _tools
from doloto.families.sql import types as sql_types
from doloto.families.sql._tools import aggr
from doloto.families.sql._tools import table_ddl


if t.TYPE_CHECKING:
    from collections import abc as cabc


# ---------------------------------------------------------------------------
# Validations
# ---------------------------------------------------------------------------


def validate_table_name(table_name: str) -> None:
    _tools.validate_ident("table name", table_name)


def validate_database_name(database_name: str) -> None:
    _tools.validate_ident("database name", database_name)


# ---------------------------------------------------------------------------
# Full Table Management
# ---------------------------------------------------------------------------


def list_tables(
    query_executor: sql_types.QueryExecutor,
    *,
    database: str,
) -> tuple[str, ...]:
    ident = exp.to_identifier(database, quoted=True)
    ident_sql = ident.sql(dialect=sql_types.Dialects.CLICKHOUSE)
    rows = query_executor(f"SHOW TABLES FROM {ident_sql}")
    return tuple(row["name"] for row in rows)


def has_table(
    query_executor: sql_types.QueryExecutor,
    *,
    database: str,
    db_table: str,
) -> bool:
    table = exp.table_(db_table, db=database)
    table_sql = table.sql(dialect=sql_types.Dialects.CLICKHOUSE, identify=True)
    rows = query_executor(f"EXISTS TABLE {table_sql}")
    return bool(rows[0]["result"])


def table_stats(
    query_executor: sql_types.QueryExecutor,
    *,
    database: str,
    db_table: str,
    count_rows: bool = False,
    count_null_columns: str | cabc.Iterable[str] | None = None,
    count_distinct_columns: str | cabc.Iterable[str] | None = None,
    min_columns: str | cabc.Iterable[str] | None = None,
    max_columns: str | cabc.Iterable[str] | None = None,
    sum_columns: str | cabc.Iterable[str] | None = None,
    avg_columns: str | cabc.Iterable[str] | None = None,
) -> sql_types.TableStats:
    return aggr.table_stats(
        query_executor,
        db_schema=database,
        db_table=db_table,
        dialect=sql_types.Dialects.CLICKHOUSE,
        count_rows=count_rows,
        count_null_columns=count_null_columns,
        count_distinct_columns=count_distinct_columns,
        min_columns=min_columns,
        max_columns=max_columns,
        sum_columns=sum_columns,
        avg_columns=avg_columns,
    )


def drop_table(
    stmt_executor: sql_types.QueryExecutorWithoutResult,
    *,
    database: str,
    db_table: str,
    if_exists: bool = False,
) -> None:
    ddl = table_ddl.render_drop_table(
        db_schema=database,
        db_table=db_table,
        dialect=sql_types.Dialects.CLICKHOUSE,
        if_exists=if_exists,
    )
    stmt_executor(ddl)


def drop_table_if_exists(
    stmt_executor: sql_types.QueryExecutorWithoutResult,
    *,
    database: str,
    db_table: str,
) -> None:
    drop_table(
        stmt_executor,
        database=database,
        db_table=db_table,
        if_exists=True,
    )


def rename_table(
    stmt_executor: sql_types.QueryExecutorWithoutResult,
    *,
    database: str,
    src_table_name: str,
    dst_table_name: str,
) -> None:
    src_table = exp.table_(src_table_name, db=database)
    dst_table = exp.table_(dst_table_name, db=database)
    src_sql = src_table.sql(dialect=sql_types.Dialects.CLICKHOUSE, identify=True)
    dst_sql = dst_table.sql(dialect=sql_types.Dialects.CLICKHOUSE, identify=True)
    stmt_executor(f"RENAME TABLE {src_sql} TO {dst_sql}")


# atomic swap
# both tables must exist
def exchange_tables(
    stmt_executor: sql_types.QueryExecutorWithoutResult,
    *,
    database: str,
    db_table: str,
    other_db_table: str,
) -> None:
    table = exp.table_(db_table, db=database)
    other_table = exp.table_(other_db_table, db=database)
    table_sql = table.sql(dialect=sql_types.Dialects.CLICKHOUSE, identify=True)
    other_sql = other_table.sql(dialect=sql_types.Dialects.CLICKHOUSE, identify=True)
    stmt_executor(f"EXCHANGE TABLES {table_sql} AND {other_sql}")
