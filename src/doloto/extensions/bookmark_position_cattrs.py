"""Bookmark positions for cattrs: attrs classes and dataclasses.

- Subclass `CattrsBookmarkPosition` to save by `bookmark.set_pos()`.
- Subclass `CattrsActiveBookmarkPosition` to save by `position.save()` too.
  - Bind position you created yourself by `position.bind_bookmark(bookmark)`.
- Decorate each subclass by `@attrs.define` or `@dataclasses.dataclass`.
- Set your own `__bookmark_position_converter__` to store more types.
  - Make it by `cattrs.preconf.json.make_converter(forbid_extra_keys=True)`.

See examples in docstrings of classes below.
"""

from __future__ import annotations

import typing as t

from cattrs.preconf import json

from doloto import bookmarks


class CattrsBookmarkPosition(bookmarks.AbstractBookmarkPosition):
    """Bookmark position as attrs class or dataclass, by cattrs.

    - Save it by `bookmark.set_pos()`.

    Example, with your own `store` and `load_orders()`:

    ```python
    import attrs

    from doloto import bookmarks
    from doloto.extensions import bookmark_position_cattrs as cattrs_marks


    class OrdersBookmark(bookmarks.Bookmark["OrdersBookmark.Position"]):
        __bookmark_name__ = "orders"

        @attrs.define
        class Position(cattrs_marks.CattrsBookmarkPosition):
            last_id: int = 0


    bookmark = OrdersBookmark(store=store)
    orig_pos = bookmark.get_pos_or_default()
    ...
    last_id = load_orders(since_id=orig_pos.last_id)
    new_pos = OrdersBookmark.Position(last_id=last_id)
    bookmark.set_pos(new_pos)
    ```
    """

    __bookmark_position_converter__: t.ClassVar[json.JsonConverter] = (
        json.make_converter(forbid_extra_keys=True)
    )

    @classmethod
    def from_raw(cls, raw: str) -> t.Self:
        return cls.__bookmark_position_converter__.loads(raw, cls)

    def to_raw(self) -> str:
        return self.__bookmark_position_converter__.dumps(self)


class CattrsActiveBookmarkPosition(
    bookmarks.ActiveBookmarkPositionMixin,
    CattrsBookmarkPosition,
):
    """Active bookmark position as attrs class or dataclass, by cattrs.

    - Save it by `bookmark.set_pos()`.
    - Save it by `position.save()` too.
      - Bind position you created yourself by `position.bind_bookmark(bookmark)`.

    Example of `position.save()`, with your own `store` and `load_orders()`:

    ```python
    import attrs

    from doloto import bookmarks
    from doloto.extensions import bookmark_position_cattrs as cattrs_marks


    class OrdersBookmark(bookmarks.Bookmark["OrdersBookmark.Position"]):
        __bookmark_name__ = "orders"

        @attrs.define
        class Position(cattrs_marks.CattrsActiveBookmarkPosition):
            last_id: int = 0


    pos = OrdersBookmark(store=store).get_pos_or_default()
    pos.last_id = load_orders(since_id=pos.last_id)
    pos.save()
    ```
    """
