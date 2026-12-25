from __future__ import annotations

import typing as t

from sqlglot import expressions as exp

from doloto.backends.postgres import api as pg_api
from doloto.families.sql import bookmarks
from doloto.families.sql import types as sql_types


class PostgresBookmarkPositionStore(bookmarks.AbstractSqlBookmarkPositionStore):
    def __init__(
        self,
        *,
        query_executor: sql_types.QueryExecutor,
        table_conf: bookmarks.SqlBookmarkTableConf = bookmarks.SqlBookmarkTableConf(
            schema="public",
        ),
        warn_on_delete: bool = True,
    ) -> None:
        if table_conf.schema is None:
            raise ValueError("Schema of bookmark table must be set")
        super().__init__(
            query_executor=query_executor,
            table_conf=table_conf,
            warn_on_delete=warn_on_delete,
        )

    def _backend_raw_positions_select(
        self,
        bookmark_name: str,
    ) -> tuple[str | None, ...]:
        select = self._table_conf.sql_select_raw_position_base(bookmark_name).limit(2)
        sql = select.sql(dialect=sql_types.Dialects.POSTGRES, identify=True)
        rows = self._query_executor(sql)
        return tuple(r[self._table_conf.raw_position_column] for r in rows)

    def _raw_position_delete(self, bookmark_name: str) -> int:
        delete = self._table_conf.sql_delete_raw_position_base(bookmark_name)
        delete = delete.returning("1")
        sql = delete.sql(dialect=sql_types.Dialects.POSTGRES, identify=True)
        return len(self._query_executor(sql))

    def _raw_position_upsert(self, bookmark_name: str, raw_position: str) -> None:
        row = self._table_conf.sql_raw_position_row(bookmark_name, raw_position)
        upsert = exp.insert(
            exp.values([tuple(row.values())]),
            into=self._table_conf.sql_table(),
            columns=tuple(row),
        )
        conflict = exp.OnConflict(
            conflict_keys=[exp.to_identifier(self._table_conf.bookmark_name_column)],
            action=exp.var("DO UPDATE"),
            expressions=[
                exp.column(col).eq(exp.column(col, table="excluded"))
                for col in row
                if col != self._table_conf.bookmark_name_column
            ],
        )
        upsert.set("conflict", conflict)
        upsert = upsert.returning("1")  # query executor requires result
        sql = upsert.sql(dialect=sql_types.Dialects.POSTGRES, identify=True)
        self._query_executor(sql)

    def ensure_table(self, stmt_executor: sql_types.QueryExecutorWithoutResult) -> None:
        pg_api.create_table_if_not_exists(
            stmt_executor,
            db_schema=t.cast(str, self._table_conf.schema),
            schema_spec=self._table_conf.make_schema_spec(),
        )
