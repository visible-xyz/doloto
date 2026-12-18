import dataclasses as dcs


@dcs.dataclass(frozen=True, kw_only=True, slots=True)
class _PgRef:
    database: str
    schema: str

    @property
    def qualname(self) -> str:
        return ".".join(dcs.astuple(self))


@dcs.dataclass(frozen=True, kw_only=True, slots=True)
class PgSchemaRef(_PgRef):
    pass


@dcs.dataclass(frozen=True, kw_only=True, slots=True)
class PgTableRef(_PgRef):
    table: str


@dcs.dataclass(frozen=True, kw_only=True, slots=True)
class PgColumnRef(_PgRef):
    table: str
    column: str
