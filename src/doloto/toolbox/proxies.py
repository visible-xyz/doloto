from __future__ import annotations

import copy
import inspect
import sys
import typing as t

import wrapt

from doloto.toolbox import mixins


if sys.version_info >= (3, 14):
    import annotationlib


proxy_attr: t.Final[object] = object()


def _raw_annotations(cls: type) -> dict[str, t.Any]:
    if sys.version_info < (3, 14):
        return inspect.get_annotations(cls)
    else:
        return annotationlib.get_annotations(
            cls,
            format=annotationlib.Format.FORWARDREF,
        )


def _evaluate_hint(hint: t.Any, owner: type) -> t.Any:
    if sys.version_info >= (3, 14):
        if isinstance(hint, str):
            return annotationlib.ForwardRef(hint, owner=owner, is_class=True).evaluate()
        if isinstance(hint, annotationlib.ForwardRef):
            return hint.evaluate()
    elif isinstance(hint, str):
        # namespaces of `inspect.get_annotations(eval_str=True)`
        module_globals = sys.modules[owner.__module__].__dict__
        type_params = {p.__name__: p for p in owner.__type_params__}
        return eval(hint, module_globals, type_params | dict(vars(owner)))
    return hint


def _gather_proxy_self_attr_hints(proxy_class: type) -> dict[str, t.Any]:
    hints: dict[str, t.Any] = {}
    for cls in reversed(proxy_class.__mro__):
        # C wrapt `__annotations__` descriptor: Python 3.14+ raises `ValueError`
        if cls not in wrapt.AutoObjectProxy.__mro__:
            for name, hint in _raw_annotations(cls).items():
                if name.startswith("_self_"):
                    hints[name] = _evaluate_hint(hint, cls)
    return hints


class TransparentProxy[T](wrapt.AutoObjectProxy[T]):
    """Behave as wrapped object.

    - Subclass it to change part of behavior.
    - Name subclass attributes `_self_*`:
      wrapt sets undeclared others on wrapped object.
    - Mark `_self_*` attributes copied by copy and pickle:
      `t.Annotated[X, proxy_attr]`.

    Example:

        class NotedProxy[T](TransparentProxy[T]):
            _self_note: t.Annotated[str, proxy_attr]

        proxy = NotedProxy(obj)
        proxy._self_note = "checked"
        copy.copy(proxy)._self_note  # "checked"
    """

    # `_self_` prefix: no clash with wrapped object's attributes
    # `type(self)`: subclass wrapt made for this proxy
    @property
    def _self_user_proxy_class(self) -> t.Any:
        return type(self).__base__

    # factory skipping subclass constructors: they may need extra arguments
    @classmethod
    def _self_make_user_proxy_stub(cls, wrapped: t.Any) -> t.Any:
        proxy = TransparentProxy.__new__(cls, wrapped)
        TransparentProxy.__init__(proxy, wrapped)
        return proxy

    # wrapt calls it for in-place operator that wrapped object lacks
    @property
    def __object_proxy__(self) -> t.Any:
        return self._self_user_proxy_class

    # `typing` adds `__orig_class__` on Generic (like for `TransparentProxy[X](obj)`)
    #   without this property attribute will be written into `obj` instead of proxy cls
    @property
    def __orig_class__(self) -> t.Any:
        return self.__wrapped__.__orig_class__  # type: ignore[attr-defined]

    # copy and pickle not implemented in wrapt
    def __copy__(self) -> t.Any:
        proxy = self._self_user_proxy_class._self_make_user_proxy_stub(
            copy.copy(self.__wrapped__),
        )
        proxy.__setstate__(self.__getstate__())
        return proxy

    def __deepcopy__(self, memo: dict[int, t.Any]) -> t.Any:
        wrapped = copy.deepcopy(self.__wrapped__, memo)
        # wrapped object refers back to proxy: already copied with it
        if id(self) in memo:
            return memo[id(self)]

        proxy = self._self_user_proxy_class._self_make_user_proxy_stub(wrapped)
        # own attributes may refer back to proxy
        memo[id(self)] = proxy
        proxy.__setstate__(copy.deepcopy(self.__getstate__(), memo))
        return proxy

    def __reduce__(self) -> tuple[t.Any, ...]:
        return (
            self._self_user_proxy_class._self_make_user_proxy_stub,
            (self.__wrapped__,),
            self.__getstate__(),
        )

    def __getstate__(self) -> dict[str, t.Any]:
        hints = _gather_proxy_self_attr_hints(self._self_user_proxy_class)
        return {
            name: value
            for name, value in self.__self_dict__.items()
            if proxy_attr in t.get_args(hints.get(name))
        }

    def __setstate__(self, state: dict[str, t.Any]) -> None:
        self.__self_dict__.update(state)


class AlwaysEqualProxy[T](mixins.AlwaysEqualMixin, TransparentProxy[T]):
    pass
