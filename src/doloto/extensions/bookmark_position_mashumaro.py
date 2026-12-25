"""Bookmark positions for mashumaro: dataclasses.

- Subclass `MashumaroDataclassBookmarkPosition` to save by `bookmark.set_pos()`.
- Subclass `MashumaroDataclassActiveBookmarkPosition` to save by `position.save()` too.
  - Bind position you created yourself by `position.bind_bookmark(bookmark)`.
- Decorate each subclass by `@dataclasses.dataclass`.
- Set in each `Config`:
  - `forbid_extra_keys = True`;
  - `serialize_by_alias = True`.
  - Get them by inheriting `Config` from `MashumaroDataclassBookmarkPosition.Config`.
- Nest only dataclasses with such `Config`.

See examples in docstrings of classes below.
"""

from __future__ import annotations

import typing as t

from mashumaro import config
from mashumaro.mixins import json

from doloto import bookmarks


class MashumaroDataclassBookmarkPosition(
    json.DataClassJSONMixin,
    bookmarks.AbstractBookmarkPosition,
):
    """Bookmark position as dataclass, by mashumaro.

    - Save it by `bookmark.set_pos()`.

    Example, with your own `store` and `load_orders()`:

    ```python
    import dataclasses as dcs

    from doloto import bookmarks
    from doloto.extensions import bookmark_position_mashumaro as mashumaro_marks


    class OrdersBookmark(bookmarks.Bookmark["OrdersBookmark.Position"]):
        __bookmark_name__ = "orders"

        @dcs.dataclass
        class Position(mashumaro_marks.MashumaroDataclassBookmarkPosition):
            last_id: int = 0


    bookmark = OrdersBookmark(store=store)
    orig_pos = bookmark.get_pos_or_default()
    ...
    last_id = load_orders(since_id=orig_pos.last_id)
    new_pos = OrdersBookmark.Position(last_id=last_id)
    bookmark.set_pos(new_pos)
    ```
    """

    class Config(config.BaseConfig):
        forbid_extra_keys = True
        serialize_by_alias = True  # symmetric load/dump (aliases)

    @classmethod
    def from_raw(cls, raw: str) -> t.Self:
        return cls.from_json(raw)

    def to_raw(self) -> str:
        return t.cast(str, self.to_json())


class MashumaroDataclassActiveBookmarkPosition(
    bookmarks.ActiveBookmarkPositionMixin,
    MashumaroDataclassBookmarkPosition,
):
    """Active bookmark position as dataclass, by mashumaro.

    - Save it by `bookmark.set_pos()`.
    - Save it by `position.save()` too.
      - Bind position you created yourself by `position.bind_bookmark(bookmark)`.

    Example of `position.save()`, with your own `store` and `load_orders()`:

    ```python
    import dataclasses as dcs

    from doloto import bookmarks
    from doloto.extensions import bookmark_position_mashumaro as mashumaro_marks


    class OrdersBookmark(bookmarks.Bookmark["OrdersBookmark.Position"]):
        __bookmark_name__ = "orders"

        @dcs.dataclass
        class Position(mashumaro_marks.MashumaroDataclassActiveBookmarkPosition):
            last_id: int = 0


    pos = OrdersBookmark(store=store).get_pos_or_default()
    pos.last_id = load_orders(since_id=pos.last_id)
    pos.save()
    ```
    """
