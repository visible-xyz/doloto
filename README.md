# doloto

A chisel for data engineering

## Status

Alpha: API changes without notice until 1.0.
Minor bumps (0.x → 0.y) may break compatibility; patch bumps (0.x.y → 0.x.z) don't.

## Installation

```bash
pip install doloto                              # core
pip install "doloto[backend-arrow]"             # + pyarrow: Arrow backend
pip install "doloto[backend-redshift]"          # + boto3: Redshift backend
pip install "doloto[bridge-arrow-to-s3]"        # + pyarrow: Arrow → S3
pip install "doloto[executor-psycopg]"          # + psycopg: psycopg 3 executor
pip install "doloto[executor-psycopg-binary]"   # + psycopg[binary]: psycopg 3 executor
pip install "doloto[executor-psycopg2]"         # + psycopg2: psycopg2 executor
pip install "doloto[executor-psycopg2-binary]"  # + psycopg2-binary: psycopg2 executor
pip install "doloto[extension-bookmark-position-cattrs]"     # + cattrs: bookmark positions
pip install "doloto[extension-bookmark-position-mashumaro]"  # + mashumaro: bookmark positions
pip install "doloto[extension-bookmark-position-pydantic]"   # + pydantic: bookmark positions
```

## Layout

- `core`, `datatypes`: declarative schema core
- `bookmarks`: persistent bookmarks, independent of storage
- `families/`: capability-family primitives (sql, s3)
- `backends/`: per-technology backends
- `bridges/`: data movers (arrow → s3)
- `extensions/`: reusable scenarios composed from primitives

Library ships composable primitives; orchestration belongs to the consumer.
Extensions depend only on layers below (never on other extensions) and stay
free of file I/O and resources: they take parsed data, executors and
callables, and report progress through standard `logging`.

## Bookmarks

Bookmark is persistent named mark of your process position.
Track your process: move bookmark, save position, resume from it.

```python
import datetime as dtm

import psycopg

from doloto import bookmarks
from doloto.backends.postgres import bookmarks as pg_bookmarks
from doloto.extensions import bookmark_position_pydantic as pydantic_marks
from doloto.families.sql.executors import psycopg as psycopg_executor


class OrdersBookmark(bookmarks.Bookmark["OrdersBookmark.Position"]):
    __bookmark_name__ = "orders"

    class Position(pydantic_marks.PydanticBookmarkPosition):
        updated_at: dtm.datetime = dtm.datetime(1970, 1, 1, tzinfo=dtm.UTC)


with psycopg.connect("postgresql://localhost/etl", autocommit=True) as conn:
    store = pg_bookmarks.PostgresBookmarkPositionStore(
        query_executor=psycopg_executor.from_connection(conn),
    )
    store.ensure_table(psycopg_executor.from_connection(conn, no_result=True))

    bookmark = OrdersBookmark(store=store)
    # overlap catches rows committed after previous load
    since = bookmark.get_pos_or_default().updated_at - dtm.timedelta(minutes=5)
    until = dtm.datetime.now(dtm.UTC)
    ...  # load rows updated in [since, until), replacing already loaded ones
    bookmark.set_pos(OrdersBookmark.Position(updated_at=until))
```

- Set your own table config by `table_conf`.
- Create table by `store.ensure_table(stmt_executor)`.
  - Store never does it implicitly.
- Make position change durable:
  - commit after:
    - `set_pos()`;
    - `delete_position()`;
  - or connect with `autocommit=True`.
  - **🔴 No commit: change lost without error.**
- Keep one run per bookmark name at once: last write wins.
- Call `delete_position()` only to reprocess from scratch.
  - Choose its log level: `WARNING` or `INFO`.
    - Default: `WARNING`.
    - Every call: `PostgresBookmarkPositionStore(warn_on_delete=...)`.
    - One call: `delete_position(warn=...)`.

Avoid silent loss of position data:

- Check each position field survives save and load.
  - **🔴 Field not restored: its value is lost without error.**

Use `*ActiveBookmarkPosition` from `doloto.extensions.bookmark_position_<library>` to save position by `position.save()`:

- Save copy of `@attrs.define` position by `bookmark.set_pos()`.
  - Such copy has no bookmark.

## License

BSD-3-Clause
