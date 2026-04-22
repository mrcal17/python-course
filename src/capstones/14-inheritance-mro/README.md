# Module 14 Capstone: Cooperative Mixins for a Document Model

## Goal

Build a small domain model composed from three independent mixins — an event emitter, a timestamp manager, and a logger — and one concrete class (`Document`) that mixes all three. The point is to get cooperative `super().__init__(*args, **kwargs)` right, understand the MRO you're declaring, and feel what "mixins compose" means in practice.

By the end, a `Document` instance will:

- Track `created_at` / `updated_at` timestamps (from `Timestamped`).
- Emit named events to subscribed handlers (from `EventEmitter`).
- Log every event emission to an in-memory buffer (from `Loggable`).

None of the three mixins knows about the others. They compose because they all cooperate through `super()`.

## Why it matters

This is the mixin pattern the way real-world Python uses it: a concrete class picks up several orthogonal capabilities from single-purpose mixin classes, and each mixin takes responsibility for exactly one thing and forwards everything else via `super()`. Django's class-based views, Python's `socketserver`, and almost every sizeable framework use this technique. Getting it right is how you know you understand Sections 4 and 5 of the module — and reading the MRO you declared is how you debug it when it isn't right.

## Required classes

Implement four classes in `starter.py`:

### `EventEmitter`

An emitter/subscriber mixin. Each instance keeps its own handler registry. Required methods:

- `__init__(self, *args, **kwargs)` — initialize an empty subscriber registry, then cooperate (`super().__init__(*args, **kwargs)`).
- `subscribe(self, event_name: str, handler: Callable) -> None` — register `handler` as a subscriber to `event_name`. Multiple subscribers on the same event are allowed.
- `emit(self, event_name: str, *args) -> None` — call every handler subscribed to `event_name`, in subscription order, forwarding `*args`. If nothing is subscribed to `event_name`, `emit` is a no-op (does not raise).

### `Timestamped`

Automatic timestamping mixin. Required methods:

- `__init__(self, *args, **kwargs)` — set `self.created_at` and `self.updated_at` to the current `time.time()` (initially equal), then cooperate.
- `touch(self) -> None` — update `self.updated_at` to the current `time.time()`. `created_at` does not change.

### `Loggable`

Log-on-emit mixin. Wraps `emit` so every emission is recorded to an in-memory buffer. Required:

- `__init__(self, *args, **kwargs)` — initialize `self.log_buffer` to an empty list, then cooperate.
- `emit(self, event_name: str, *args) -> None` — append a `(event_name, args)` tuple (where `args` is a tuple) to `self.log_buffer`, then call `super().emit(event_name, *args)` so the event still reaches subscribers.

`Loggable` does NOT define its own subscription mechanism — it extends an existing `emit` via `super()`. It therefore only works when composed with something that provides `emit` (like `EventEmitter`), and should appear **before** that class in the MRO so its wrapper runs first.

### `Document(Loggable, Timestamped, EventEmitter)`

The concrete class. Required:

- `__init__(self, title: str)` — set `self.title = title`, then call `super().__init__()`. (No extra args — the mixins consume and forward nothing.)
- `set_title(self, title: str) -> None` — update `self.title`, then call `self.touch()` (from `Timestamped`) and `self.emit("title-changed", title)` (which runs through `Loggable`'s wrapper into `EventEmitter`'s dispatcher).

## Rules

- Python 3.12+.
- Standard library only (`time` is fine; no third-party packages).
- Every mixin's `__init__` must accept `*args, **kwargs` and call `super().__init__(*args, **kwargs)`.
- Every mixin's public methods must use `super()` (not `ParentClass.method(self, ...)`) where they need to chain.
- The MRO `Document.__mro__` must be `(Document, Loggable, Timestamped, EventEmitter, object)`. If it isn't, something in your class declarations is wrong.
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

Or run it through the course runner (which discovers top-level `def test_*` functions).

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — cooperative __init__ template</summary>

Every mixin's `__init__` follows the same shape:

```python
def __init__(self, *args, **kwargs):
    # do this mixin's own setup
    ...
    super().__init__(*args, **kwargs)
```

`Document.__init__` looks different because it's the concrete class at the top of the MRO and knows its own arguments:

```python
def __init__(self, title):
    self.title = title
    super().__init__()
```

No `*args, **kwargs` forwarding here because we consume `title` and don't need to pass anything else down.

</details>

<details>
<summary>Hint 2 — how Loggable.emit chains into EventEmitter.emit</summary>

`Loggable` doesn't maintain subscribers or know how to dispatch events. It only knows how to log, and then defer to whatever `emit` comes after it in the MRO:

```python
class Loggable:
    def __init__(self, *args, **kwargs):
        self.log_buffer = []
        super().__init__(*args, **kwargs)

    def emit(self, event_name, *args):
        self.log_buffer.append((event_name, args))
        super().emit(event_name, *args)
```

For this to work, `EventEmitter` (which actually has the subscriber registry and dispatch) must come *after* `Loggable` in the MRO. That's why `Document` lists them as `(Loggable, Timestamped, EventEmitter)` — `Loggable` first, `EventEmitter` last among the mixins.

</details>

<details>
<summary>Hint 3 — reading and trusting the MRO</summary>

Before you write any tests, print your `Document.__mro__` and confirm it's `(Document, Loggable, Timestamped, EventEmitter, object)`. If the order is wrong, the cooperative chain runs in the wrong sequence and methods go to the wrong class. The MRO comes directly from your class declaration — if you wrote `class Document(EventEmitter, Timestamped, Loggable):` by accident, `Loggable.emit` never runs before `EventEmitter.emit` and nothing gets logged.

</details>

<details>
<summary>Hint 4 — emit with no subscribers</summary>

Don't raise `KeyError` if nobody has subscribed to an event. Test `emit("nobody-listening")` — it should be a silent no-op. A `dict.get(name, [])` or a `defaultdict(list)` inside the registry makes this trivial.

</details>

## Reference

See the lecture for concept refreshers: `../../content/modules/14-inheritance-mro/`
