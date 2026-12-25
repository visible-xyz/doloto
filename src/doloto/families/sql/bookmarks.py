from __future__ import annotations

import abc
import dataclasses as dcs

from sqlglot import expressions as exp

from doloto import bookmarks
from doloto import core
from doloto import datatypes
from doloto.families.sql import types as sql_types


@dcs.dataclass(frozen=True, kw_only=True, slots=True)
class SqlBookmarkTableConf:
    database: str | None = None
    schema: str | None = None
    table: str = "bookmarks"
    bookmark_name_size: int = 255
    raw_position_size: int | None = None
    bookmark_name_column: str = "bookmark_name"
    raw_position_column: str = "raw_position"
    timestamp_column: str = "timestamp"

    def __post_init__(self) -> None:
        if "" in (self.database, self.schema, self.table):
            raise ValueError("Table name parts must not be empty")
        if isinstance(self.raw_position_size, int) and self.raw_position_size <= 0:
            msg = f"Raw position size must be greater than 0: {self.raw_position_size}"
            raise ValueError(msg)
        columns = {
            self.bookmark_name_column,
            self.raw_position_column,
            self.timestamp_column,
        }
        if len(columns) < 3:
            raise ValueError(f"Column names must be different: {columns}")

    def validate_bookmark_name_length(self, bookmark_name: str) -> None:
        if len(bookmark_name) > self.bookmark_name_size:
            msg = f"Bookmark name must be at most {self.bookmark_name_size} characters"
            raise ValueError(msg)

    def validate_raw_position_length(self, raw_position: str) -> None:
        if not self.raw_position_size:
            return
        if len(raw_position) > self.raw_position_size:
            msg = f"Raw position must be at most {self.raw_position_size} characters"
            raise ValueError(msg)

    def make_schema_spec(self) -> core.SchemaSpec:
        raw_position_type: core.ColumnDataType = datatypes.Scalars.TEXT
        if self.raw_position_size:
            raw_position_type = datatypes.Varchar(char_length=self.raw_position_size)
        return core.SchemaSpec(
            name=self.table,
            primary_key=self.bookmark_name_column,
            columns=(
                core.ColumnSpec(
                    name=self.bookmark_name_column,
                    type=datatypes.Varchar(char_length=self.bookmark_name_size),
                ),
                core.ColumnSpec(
                    name=self.raw_position_column,
                    type=raw_position_type,
                ),
                core.ColumnSpec(
                    name=self.timestamp_column,
                    type=datatypes.Timestamp(unit="us", tz_key="UTC"),
                ),
            ),
        )

    def sql_table(self) -> exp.Table:
        return exp.table_(self.table, db=self.schema, catalog=self.database)

    def table_qualname(self) -> str:
        return self.sql_table().sql()

    def sql_pk_bookmark_name_condition(self, bookmark_name: str) -> exp.EQ:
        column = exp.column(self.bookmark_name_column, quoted=True)
        return column.eq(exp.Literal.string(bookmark_name))

    def sql_select_raw_position_base(self, bookmark_name: str) -> exp.Select:
        column = exp.column(self.raw_position_column, quoted=True)
        select = exp.select(column)
        select = select.from_(self.sql_table())
        select = select.where(self.sql_pk_bookmark_name_condition(bookmark_name))
        return select

    def sql_delete_raw_position_base(self, bookmark_name: str) -> exp.Delete:
        delete = exp.delete(self.sql_table())
        delete = delete.where(self.sql_pk_bookmark_name_condition(bookmark_name))
        return delete

    def sql_raw_position_row(
        self,
        bookmark_name: str,
        raw_position: str,
    ) -> dict[str, exp.Expression]:
        return {
            self.bookmark_name_column: exp.Literal.string(bookmark_name),
            self.raw_position_column: exp.Literal.string(raw_position),
            self.timestamp_column: exp.CurrentTimestamp(),
        }


class AbstractSqlBookmarkPositionStore(bookmarks.AbstractBookmarkPositionStore):
    def __init__(
        self,
        *,
        warn_on_delete: bool,
        query_executor: sql_types.QueryExecutor,
        table_conf: SqlBookmarkTableConf = SqlBookmarkTableConf(),
    ) -> None:
        super().__init__(warn_on_delete=warn_on_delete)
        self._query_executor = query_executor
        self._table_conf = table_conf

    def _validate_bookmark_name(self, bookmark_name: str) -> None:
        self._table_conf.validate_bookmark_name_length(bookmark_name)

    def _validate_raw_position(self, raw_position: str) -> None:
        self._table_conf.validate_raw_position_length(raw_position)

    def _raw_position_select(self, bookmark_name: str) -> str | None:
        raw_positions = self._backend_raw_positions_select(bookmark_name)
        if not raw_positions:
            return None
        if len(raw_positions) > 1:
            raise RuntimeError(
                f"Bookmark name {bookmark_name!r} "
                f"is duplicated in {self._table_conf.table_qualname()}",
            )
        (raw_position,) = raw_positions
        if not isinstance(raw_position, str):
            raise RuntimeError(
                f"Raw position of {bookmark_name!r} "
                f"in {self._table_conf.table_qualname()} "
                f"must be string: {raw_position!r}",
            )
        return raw_position

    @abc.abstractmethod
    def ensure_table(
        self,
        stmt_executor: sql_types.QueryExecutorWithoutResult,
    ) -> None: ...

    # second row needed to detect duplicated bookmark name
    @abc.abstractmethod
    def _backend_raw_positions_select(
        self,
        bookmark_name: str,
    ) -> tuple[str | None, ...]: ...
