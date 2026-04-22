from __future__ import annotations


class MiniEnumMeta(type):
    """Metaclass for MiniEnum.

    Responsibilities (what you need to implement):
      * In ``__new__``: scan the class body's namespace for uppercase names,
        treat their assigned values as enum values, reject duplicates, and
        replace those assignments with singleton instances of the class
        being built.
      * In ``__call__``: refuse direct instantiation of a MiniEnum subclass.
      * Provide ``__iter__``, ``__len__``, and ``__contains__`` so that the
        *class itself* behaves like a collection of its members.

    The starter implementations below just pass through to ``type`` so the
    module imports without errors; replace them with real logic.
    """

    def __new__(mcs, name, bases, namespace):
        # TODO: process uppercase class-body assignments as enum members,
        #       reject duplicate values, and attach singleton instances to
        #       the new class. For now we build a plain class so imports work.
        return super().__new__(mcs, name, bases, namespace)

    def __call__(cls, *args, **kwargs):
        # TODO: block direct instantiation of a MiniEnum subclass.
        return super().__call__(*args, **kwargs)

    def __iter__(cls):
        # TODO: iterate the class's members in definition order.
        raise NotImplementedError

    def __len__(cls):
        # TODO: return the number of members.
        raise NotImplementedError

    def __contains__(cls, item):
        # TODO: test whether item is a member of this enum.
        raise NotImplementedError


class MiniEnum(metaclass=MiniEnumMeta):
    """Base class for enum-like types.

    Subclasses should declare members as uppercase class-body assignments::

        class Color(MiniEnum):
            RED = 1
            GREEN = 2
            BLUE = 3
    """

    name: str
    value: object

    def __repr__(self) -> str:
        # TODO: return "ClassName.MEMBER_NAME"
        raise NotImplementedError

    @classmethod
    def from_value(cls, value):
        """Return the member whose .value equals ``value``.

        Raises ValueError if no such member exists.
        """
        # TODO: implement reverse lookup.
        raise NotImplementedError
