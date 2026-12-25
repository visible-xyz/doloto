"""Persistent bookmarks: named marks of your process position.

Track your process: move bookmark, save position, resume from it.

- Bookmark: has unique name, moved from position to position.
- Bookmark Position: state your process resumes from, as typed fields.
- Active Position: knows its bookmark, can save itself.
- Bookmark Position Store: keeps raw positions by bookmark name.
- Raw Position: same position as text, format is up to position.

Take position:
- for your model library from `doloto.extensions.bookmark_position_<library>`;
- or subclass `AbstractBookmarkPosition` yourself.

Take store:
- for your backend from `doloto.backends.<backend>.bookmarks`;
- or subclass `AbstractBookmarkPositionStore` yourself.

Define `make_default()` if position without arguments is not your start.

See examples in docstrings of position classes.
"""

from __future__ import annotations

import abc
import logging
import typing as t

from doloto.toolbox import proxies


_LOG = logging.getLogger(__name__)


class AbstractBookmarkPositionStore(abc.ABC):
    """Bookmark position store: keeps raw positions by bookmark name.

    - Subclass it for your own storage.
    - Return raw position unchanged, no need to parse it.
    """

    def __init__(self, *, warn_on_delete: bool) -> None:
        self._warn_on_delete = warn_on_delete

    def validate_bookmark_name(self, bookmark_name: str) -> None:
        if not isinstance(bookmark_name, str):
            raise TypeError(f"Bookmark name must be string: {bookmark_name!r}")
        if not bookmark_name:
            raise ValueError("Bookmark name must be non-empty string")
        self._validate_bookmark_name(bookmark_name)

    def validate_raw_position(self, raw_position: str) -> None:
        if not isinstance(raw_position, str):
            raise TypeError(f"Raw position must be string: {raw_position!r}")
        self._validate_raw_position(raw_position)

    @t.overload
    def get_raw_position(
        self,
        bookmark_name: str,
        *,
        default: None = None,
    ) -> str | None: ...

    @t.overload
    def get_raw_position(self, bookmark_name: str, *, default: str) -> str: ...

    def get_raw_position(
        self,
        bookmark_name: str,
        *,
        default: str | None = None,
    ) -> str | None:
        self.validate_bookmark_name(bookmark_name)
        if not isinstance(default, str | None):
            raise TypeError(f"Default must be string or None: {default!r}")

        value = self._raw_position_select(bookmark_name)
        if value is None:
            return default
        # own type check: `_validate_raw_position` may reject values stored earlier
        if isinstance(value, str):
            return value
        msg = f"Raw position of {bookmark_name!r} must be string: {value!r}"
        raise RuntimeError(msg)

    def pick_raw_position(self, bookmark_name: str) -> str:
        value = self.get_raw_position(bookmark_name)
        if value is None:
            raise LookupError(f"No stored position of bookmark {bookmark_name!r}")
        return value

    def set_raw_position(self, bookmark_name: str, raw_position: str) -> None:
        self.validate_bookmark_name(bookmark_name)
        self.validate_raw_position(raw_position)
        _LOG.info(f"Setting position of bookmark {bookmark_name}: {raw_position}")
        self._raw_position_upsert(bookmark_name, raw_position)

    def delete_raw_position(
        self,
        bookmark_name: str,
        *,
        warn: bool | None = None,
    ) -> None:
        self.validate_bookmark_name(bookmark_name)
        count = self._raw_position_delete(bookmark_name)
        if not isinstance(count, int):
            msg = f"_raw_position_delete() must return int: {count!r}"
            raise RuntimeError(msg)
        if count < -1:
            msg = f"_raw_position_delete() must return -1 or more: {count!r}"
            raise RuntimeError(msg)
        if not count:
            return
        if warn is None:
            warn = self._warn_on_delete
        log_level = logging.INFO
        if warn:
            log_level = logging.WARNING
        msg = f"Deleted position of bookmark {bookmark_name}"
        if count == -1:
            msg = f"Possibly deleted position of bookmark {bookmark_name}"
        _LOG.log(log_level, msg)

    def has_raw_position(self, bookmark_name: str) -> bool:
        return self.get_raw_position(bookmark_name) is not None

    @abc.abstractmethod
    def _validate_bookmark_name(self, bookmark_name: str) -> None: ...

    @abc.abstractmethod
    def _validate_raw_position(self, raw_position: str) -> None: ...

    # raw position, None only if not stored
    @abc.abstractmethod
    def _raw_position_select(self, bookmark_name: str) -> str | None: ...

    @abc.abstractmethod
    def _raw_position_upsert(self, bookmark_name: str, raw_position: str) -> None: ...

    # count of deleted positions, -1 if counting not supported
    @abc.abstractmethod
    def _raw_position_delete(self, bookmark_name: str) -> int: ...


class AbstractBookmarkPosition(abc.ABC):
    """Bookmark position: state your process resumes from, as typed fields.

    - Implement `from_raw()` and `to_raw()` in subclass.
    - Define `make_default()` if position without arguments is not your start.
    - Save it by `bookmark.set_pos()`.

    Example, with your own `store` and `load_orders()`:

    ```python
    import dataclasses as dcs
    import json
    import typing as t

    from doloto import bookmarks


    class OrdersBookmark(bookmarks.Bookmark["OrdersBookmark.Position"]):
        __bookmark_name__ = "orders"

        @dcs.dataclass
        class Position(bookmarks.AbstractBookmarkPosition):
            last_id: int = 0

            @classmethod
            def from_raw(cls, raw: str) -> t.Self:
                return cls(**json.loads(raw))

            def to_raw(self) -> str:
                return json.dumps(dcs.asdict(self))


    bookmark = OrdersBookmark(store=store)
    orig_pos = bookmark.get_pos_or_default()
    ...
    last_id = load_orders(since_id=orig_pos.last_id)
    new_pos = OrdersBookmark.Position(last_id=last_id)
    bookmark.set_pos(new_pos)
    ```
    """

    # @classmethod
    # def make_default(cls) -> t.Self: ...

    @classmethod
    @abc.abstractmethod
    def from_raw(cls, raw: str) -> t.Self: ...

    @abc.abstractmethod
    def to_raw(self) -> str: ...


class ActiveBookmarkPositionMixin:
    """Make bookmark position active: knows its bookmark, can save itself.

    - Save it by `bookmark.set_pos()`.
    - Save it by `position.save()` too.
      - Bind position you created yourself by `position.bind_bookmark(bookmark)`.

    Example of `position.save()`, with your own `store` and `load_orders()`:

    ```python
    import dataclasses as dcs
    import json
    import typing as t

    from doloto import bookmarks


    class OrdersBookmark(bookmarks.Bookmark["OrdersBookmark.Position"]):
        __bookmark_name__ = "orders"

        @dcs.dataclass
        class Position(
            bookmarks.ActiveBookmarkPositionMixin,
            bookmarks.AbstractBookmarkPosition,
        ):
            last_id: int = 0

            @classmethod
            def from_raw(cls, raw: str) -> t.Self:
                return cls(**json.loads(raw))

            def to_raw(self) -> str:
                return json.dumps(dcs.asdict(self))


    pos = OrdersBookmark(store=store).get_pos_or_default()
    pos.last_id = load_orders(since_id=pos.last_id)
    pos.save()
    ```
    """

    def bind_bookmark(self, bookmark: Bookmark[t.Any]) -> None:
        self.__bookmark_proxy = proxies.AlwaysEqualProxy(bookmark)

    def save(self) -> None:
        self.__bookmark_proxy.set_pos(self)


class Bookmark[T: AbstractBookmarkPosition]:
    __bookmark_name__: t.ClassVar[str | None] = None
    Position: t.ClassVar[type[AbstractBookmarkPosition] | None] = None

    def __init__(
        self,
        *,
        store: AbstractBookmarkPositionStore,
        name: str | None = None,
        position_cls: type[T] | None = None,
    ) -> None:
        if name is None:
            # attribute of class itself, not inherited: avoids silent name conflict
            name = vars(type(self)).get("__bookmark_name__")
        if name is None:
            msg = "pass 'name' or define '__bookmark_name__' in bookmark class itself"
            raise TypeError(msg)
        store.validate_bookmark_name(name)

        if position_cls is None:
            position_cls = t.cast(type[T] | None, type(self).Position)
        if position_cls is None:
            msg = "pass 'position_cls' or define 'Position' in bookmark class"
            raise TypeError(msg)

        self._name = name
        self._pos_cls = position_cls
        self._store = store

    def __repr__(self) -> str:
        return (
            f"{type(self).__qualname__}"
            f"(name={self._name!r}, position_cls={self._pos_cls.__qualname__})"
        )

    def __str__(self) -> str:
        return f"{type(self).__name__}: {self._name}"

    def _bind_pos(self, position: T) -> T:
        if isinstance(position, ActiveBookmarkPositionMixin):
            position.bind_bookmark(self)
        return position

    @property
    def name(self) -> str:
        return self._name

    def has_pos(self) -> bool:
        return self._store.has_raw_position(self._name)

    def get_pos(self) -> T | None:
        value = self._store.get_raw_position(self._name)
        if value is None:
            return None
        return self._bind_pos(self._pos_cls.from_raw(value))

    def get_pos_or_default(self) -> T:
        position = self.get_pos()
        if position is not None:
            return position

        make_default = getattr(self._pos_cls, "make_default", self._pos_cls)
        return self._bind_pos(make_default())

    def pick_pos(self) -> T:
        value = self._store.pick_raw_position(self._name)
        return self._bind_pos(self._pos_cls.from_raw(value))

    def set_pos(self, position: T) -> None:
        if not isinstance(position, self._pos_cls):
            raise TypeError(
                f"Position must be {self._pos_cls.__qualname__}, "
                f"not {type(position).__qualname__}",
            )

        self._store.set_raw_position(self._name, position.to_raw())

    # AI-NOTE: full name on purpose: rare dangerous call stands out among *_pos
    def delete_position(self, *, warn: bool | None = None) -> None:
        self._store.delete_raw_position(self._name, warn=warn)
