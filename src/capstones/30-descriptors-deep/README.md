# Module 30 Capstone: `orm_lite`

## Goal

Build a miniature ORM-style declarative layer — a `Model` base class plus a family of `Field` descriptors — that lets you write:

```python
class User(Model):
    name = StrField(max_length=64, pattern=r"[A-Za-z ]+")
    age = IntField(min=0, max=150)
    active = BoolField()
    birthday = DateField()

u = User(name="Ada", age=36, active=True, birthday=date(1815, 12, 10))
u.age = 37                       # validates
u.save_to_dict()                 # {"name": "Ada", "age": 37, ...}
User.load_from_dict(u.save_to_dict())   # round-trip
```

...with validation running on every assignment (including the ones inside `__init__`), a round-trippable `__repr__`, and a `save_to_dict` / `load_from_dict` pair that uses the field descriptors as the serialization schema. Adding a new field type is one subclass; adding a new field on a model is one line.

## Why it matters

Every ORM and every validation framework in Python is built on this pattern. Django's `models.CharField`, SQLAlchemy's `mapped_column`, pydantic's v1 `Field` — they are all descriptor factories plus a base class that collects them via a metaclass or `__init_subclass__`. Once you have written `orm_lite`, reading the source of the real thing is no longer mysterious: the same `__set_name__`, the same field registry, the same descriptor-on-the-class / value-on-the-instance split. You are implementing one of the most common framework patterns in Python.

## Required classes

Implement each of the following in `starter.py`.

### `Field` (base class)

- `Field(default=_MISSING, required=True)` — base descriptor for all field types.
- `__set_name__(self, owner, name)` — record the public attribute name and the mangled storage name (see "Storage" below).
- `__get__(self, instance, owner)` — if `instance is None` return `self`; otherwise read from the instance's `__dict__` using the mangled name, falling back to `default` if set and raising `AttributeError` otherwise.
- `__set__(self, instance, value)` — call `self._validate(value)` (subclass hook) and store into `instance.__dict__` using the mangled name.
- `_validate(self, value)` — subclass override. Base implementation is a no-op.

### `IntField(Field)`

- `IntField(min=None, max=None, default=_MISSING, required=True)` — validates that the value is an `int` (but not a `bool` — `True` and `False` should NOT pass an IntField even though `isinstance(True, int)` is `True` in Python).
- `_validate` raises `TypeError` for non-ints and `ValueError` if `min`/`max` are violated.

### `StrField(Field)`

- `StrField(max_length=None, pattern=None, default=_MISSING, required=True)` — validates that the value is a `str`, enforces `len(value) <= max_length` if `max_length` is set, and (if `pattern` is set) enforces `re.fullmatch(pattern, value)`.
- `_validate` raises `TypeError` for non-strings and `ValueError` for length/pattern violations.

### `BoolField(Field)`

- `BoolField(default=_MISSING, required=True)` — validates that the value is exactly a `bool` (not an int that happens to be 0 or 1).
- `_validate` raises `TypeError` otherwise.

### `DateField(Field)`

- `DateField(default=_MISSING, required=True)` — validates that the value is a `datetime.date` (but not a `datetime.datetime`, since `datetime` is a subclass of `date` and accepting it silently can be surprising).
- On `save_to_dict` this field serializes via `value.isoformat()`; on `load_from_dict` it parses via `datetime.date.fromisoformat`.

### `Model` (base class)

- `__init_subclass__(cls, **kwargs)` — collect every `Field` descriptor on the subclass (including inherited ones) into `cls._fields`, preserving definition order. A dict (`cls._fields: dict[str, Field]`) keyed by name is a natural choice.
- `__init__(self, **kwargs)` — assign every field from `kwargs` through the descriptors (so validation runs). Missing required fields with no `default` raise `TypeError` (name the missing fields in the message). Unknown keyword arguments raise `TypeError`.
- `__repr__(self)` — return a string `"ClassName(field=value, field=value, ...)"` using `repr()` for each value. Should round-trip via `eval` for simple types (ints, strs, bools).
- `save_to_dict(self)` — return a dict mapping each field name to its value. `DateField` values serialize as ISO-format strings; every other field serializes as its raw value.
- `load_from_dict(cls, data: dict)` — classmethod; return a new instance of `cls`, parsing date strings back through `DateField`'s reverse hook.

## Storage: mangled name

Store values in `instance.__dict__` under a mangled name:

```python
self.storage_name = f"_{owner.__name__}__{name}"
```

This is deliberate. It means `orm_lite` models are *incompatible* with `__slots__` — and the test suite includes a test that verifies the incompatibility (a subclass of `Model` that declares `__slots__` must fail to construct or to assign through the descriptor). Picking this storage strategy consciously, knowing which class-level feature it forecloses, is the whole point of section 2. A "universal" choice would hide the trade-off.

## Rules

- Python 3.12+.
- Standard library only. `re` for `StrField`; `datetime` for `DateField`; nothing else beyond the language itself.
- `from __future__ import annotations` at the top of `starter.py`.
- Do not modify `tests.py`.
- Every field must use `__set_name__`. Per-instance state must live on the instance, keyed by the mangled name described above.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — the field base class shape</summary>

Follow section 4's pattern: a `Validator`/`Field` base that handles `__set_name__`, `__get__`, `__set__`, and a `_validate` hook; subclasses override only `_validate`. Storage is the base class's concern, not each subclass's. That keeps `IntField`, `StrField`, `BoolField`, `DateField` small — often just a constructor and a `_validate` method.

</details>

<details>
<summary>Hint 2 — `__init_subclass__` and field collection</summary>

`__init_subclass__` fires once per subclass, at class creation. Walk `cls.__dict__` and pick out every value whose type is (or derives from) `Field`. Store them into `cls._fields`, preserving insertion order — Python class dicts are ordered since 3.7, so `cls.__dict__` gives you definition order for free.

Don't forget inherited fields: if a subclass of a `Model` subclass adds more fields, it should see its parent's fields too. The idiomatic way is to start with a copy of the parent's `_fields` dict (if any) and update with the new ones:

```python
cls._fields = {**getattr(cls, "_fields", {}), **{
    name: value for name, value in cls.__dict__.items() if isinstance(value, Field)
}}
```

</details>

<details>
<summary>Hint 3 — mangled storage name</summary>

In `__set_name__`, record both `self.public_name = name` and `self.storage_name = f"_{owner.__name__}__{name}"`. Use `public_name` for error messages; use `storage_name` as the `instance.__dict__` key. That way `u.__dict__` shows `_User__name`, not `name` — which keeps the public name available for the descriptor's read/write path and deliberately breaks on slotted classes.

</details>

<details>
<summary>Hint 4 — `IntField` and `bool`</summary>

`isinstance(True, int)` is `True` in Python — `bool` is a subclass of `int`. If you do a plain `isinstance(value, int)` check, `IntField` will accept `True` and `False`, which is almost never what the user means. Add a defensive check: `if isinstance(value, bool): raise TypeError(...)` *before* the `isinstance(value, int)` branch. The test suite checks this.

</details>

<details>
<summary>Hint 5 — `DateField` and `datetime`</summary>

`datetime.datetime` is a subclass of `datetime.date`, so `isinstance(some_datetime, date)` is `True`. Same fix as `IntField`/`bool`: reject `datetime.datetime` explicitly before the `isinstance(value, date)` check — or use `type(value) is date` to require an exact match. The test suite covers this.

</details>

<details>
<summary>Hint 6 — `save_to_dict` and `load_from_dict`</summary>

`save_to_dict` is the easy half: walk `self._fields`, read each field's value from the instance, convert if necessary (dates go through `.isoformat()`), return the dict.

`load_from_dict(cls, data)` is trickier because you need to know which fields are `DateField` so you can parse the string back. Options: add a `_deserialize(value)` hook on `Field` that defaults to identity and is overridden by `DateField` to call `date.fromisoformat(value)`; or special-case `isinstance(field, DateField)` in `Model.load_from_dict`. The hook approach scales better and keeps field-specific logic inside each subclass.

</details>

<details>
<summary>Hint 7 — missing required fields</summary>

In `Model.__init__`, track which fields have been assigned. Any field in `self._fields` that is `required=True`, has no `default`, and is not in `kwargs` should cause `__init__` to raise `TypeError`. Name the missing fields in the error message — "TypeError: missing required fields: name, age" is more useful than "TypeError: missing field".

Unknown kwargs (names not in `self._fields`) should also raise `TypeError` — the same "only declared fields are allowed" hygiene that real ORMs enforce.

</details>

<details>
<summary>Hint 8 — the `__slots__` test</summary>

One of the tests declares a `Model` subclass with `__slots__` and checks that constructing it fails with `AttributeError` (or that assignment through a descriptor fails). This is testing that the mangled-name-in-`__dict__` storage strategy is incompatible with `__slots__`. *Do not* try to work around it — the test's purpose is to make the trade-off observable.

</details>

## Reference

See Module 30 sections 2 (storage strategies — why mangled name, why it breaks with slots), 4 (validating descriptors — `_validate` hook pattern), and 6 (ecosystem — how Django and SQLAlchemy build the same thing).
