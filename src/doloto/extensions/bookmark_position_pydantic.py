"""Bookmark positions for pydantic: models.

- Subclass `PydanticBookmarkPosition` to save by `bookmark.set_pos()`.
- Subclass `PydanticActiveBookmarkPosition` to save by `position.save()` too.
  - Bind position you created yourself by `position.bind_bookmark(bookmark)`.
- Nest only models with:
  - `extra="forbid"`;
  - `ser_json_inf_nan="strings"`.

See examples in docstrings of classes below.
"""

from __future__ import annotations

import typing as t

import pydantic as p

from doloto import bookmarks


class PydanticBookmarkPosition(p.BaseModel, bookmarks.AbstractBookmarkPosition):
    """Bookmark position as model, by pydantic.

    - Save it by `bookmark.set_pos()`.

    Example, with your own `store` and `load_orders()`:

    ```python
    from doloto import bookmarks
    from doloto.extensions import bookmark_position_pydantic as pydantic_marks


    class OrdersBookmark(bookmarks.Bookmark["OrdersBookmark.Position"]):
        __bookmark_name__ = "orders"

        class Position(pydantic_marks.PydanticBookmarkPosition):
            last_id: int = 0


    bookmark = OrdersBookmark(store=store)
    orig_pos = bookmark.get_pos_or_default()
    ...
    last_id = load_orders(since_id=orig_pos.last_id)
    new_pos = OrdersBookmark.Position(last_id=last_id)
    bookmark.set_pos(new_pos)
    ```
    """

    model_config = p.ConfigDict(
        extra="forbid",
        ser_json_inf_nan="strings",
    )

    # stored by field names (`by_alias=False`): aliases may differ between dump and load
    @classmethod
    def from_raw(cls, raw: str) -> t.Self:
        return cls.model_validate_json(raw, by_alias=False, by_name=True)

    def to_raw(self) -> str:
        return self.model_dump_json(by_alias=False, round_trip=True)


class PydanticActiveBookmarkPosition(
    bookmarks.ActiveBookmarkPositionMixin,
    PydanticBookmarkPosition,
):
    """Active bookmark position as model, by pydantic.

    - Save it by `bookmark.set_pos()`.
    - Save it by `position.save()` too.
      - Bind position you created yourself by `position.bind_bookmark(bookmark)`.

    Example of `position.save()`, with your own `store` and `load_orders()`:

    ```python
    from doloto import bookmarks
    from doloto.extensions import bookmark_position_pydantic as pydantic_marks


    class OrdersBookmark(bookmarks.Bookmark["OrdersBookmark.Position"]):
        __bookmark_name__ = "orders"

        class Position(pydantic_marks.PydanticActiveBookmarkPosition):
            last_id: int = 0


    pos = OrdersBookmark(store=store).get_pos_or_default()
    pos.last_id = load_orders(since_id=pos.last_id)
    pos.save()
    ```
    """

    # pydantic takes undeclared attribute for extra field
    _ActiveBookmarkPositionMixin__bookmark_proxy: t.Any = p.PrivateAttr(default=None)
