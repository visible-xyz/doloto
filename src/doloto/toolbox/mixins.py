class AlwaysEqualMixin:
    """Make instances equal to everything.

    - When inheriting, put it left of other base classes with `__eq__` or `__ne__`.
    - Turn off generated `__eq__`: `@dataclass(eq=False)`, `@attrs.define(eq=False)`.
    - Keep instance on left side of `==`:
      if left operand returns anything but `NotImplemented`, right one is never called.
    """

    __slots__ = ()

    def __eq__(self, other: object) -> bool:
        return True

    def __ne__(self, other: object) -> bool:
        return False
