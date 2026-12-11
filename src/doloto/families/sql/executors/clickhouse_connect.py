from __future__ import annotations

import typing as t


if t.TYPE_CHECKING:
    from clickhouse_connect.driver import client as ch_client

    from doloto.families.sql import types as sql_types


@t.overload
def from_client(
    client: ch_client.Client,
    *,
    no_result: t.Literal[False] = False,
) -> sql_types.QueryExecutor: ...


@t.overload
def from_client(
    client: ch_client.Client,
    *,
    no_result: t.Literal[True],
) -> sql_types.QueryExecutorWithoutResult: ...


def from_client(
    client: ch_client.Client,
    *,
    no_result: bool = False,
) -> sql_types.QueryExecutor | sql_types.QueryExecutorWithoutResult:
    if no_result:

        def no_result_executor(sql: str) -> None:
            client.command(sql)

        return no_result_executor

    def query_executor(sql: str) -> tuple[dict[str, t.Any], ...]:
        return tuple(client.query(sql).named_results())

    return query_executor
