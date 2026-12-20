from __future__ import annotations

from doloto import exceptions as excs


class BasePostgresBackendExc(excs.BaseDolotoExc):
    __template__ = "postgres backend error"


class BareNumericExc(BasePostgresBackendExc):
    __template__ = (
        "numeric column {name} needs explicit precision/scale"
        " — the source declares none"
    )
    name: str


class UnsupportedPostgresTypeExc(BasePostgresBackendExc):
    __template__ = "unsupported Postgres type {data_type} of column {name}"
    data_type: str
    name: str
