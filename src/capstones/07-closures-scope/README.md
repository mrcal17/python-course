# Module 7 Capstone: `make_state_machine`

## Goal

Build `make_state_machine(states, initial, transitions)` — a factory that returns a finite state machine as a **tuple of four closures**:

- `get_state()` — returns the current state name.
- `send(event)` — performs the transition if valid for `(current_state, event)`; otherwise raises `InvalidTransition`.
- `history()` — returns a list of states visited, including the current state. The initial state counts as the first entry; each successful `send` appends the new state.
- `reset()` — returns the machine to `initial` and resets history to just `[initial]`.

All four closures share access to the same enclosing-scope state variables. There are no classes — the point of the exercise is to see how far you can get with nothing but a factory function, `nonlocal`, and a set of returned closures.

## Why it matters

A finite state machine is the canonical "object with a few methods over shared state" — and that's also the canonical shape that can go either way between a class and a tuple of closures. The closure version is smaller and makes the state genuinely private (no way to reach in and mutate `current_state` without going through the closures). The class version is more discoverable. Which is clearer depends on the context, and building this by hand is the best way to develop taste for the trade-off.

Along the way you'll exercise every idea from the module: `nonlocal` for rebinding an enclosing variable, mutation of a captured container (the history list) without `nonlocal`, and the independence of two factory calls — two machines built from `make_state_machine(...)` must not share state.

## Specification

### `make_state_machine(states, initial, transitions)`

- `states`: an iterable of valid state names (any hashable). Must contain `initial`. Must contain every source and destination referenced in `transitions`.
- `initial`: a state name in `states`. The machine starts here.
- `transitions`: a mapping of `(state, event) -> next_state`. Every `state` and `next_state` must be in `states`.

If any of the invariants above are violated, `make_state_machine` raises `ValueError` with a message describing the problem. Validation happens once, at factory-call time, not on every `send`.

Returns `(get_state, send, history, reset)` — exactly those four callables, in that order.

### `send(event)`

- If `(current_state, event)` is in the transitions map, updates the current state to the mapped `next_state` and appends the new state to history. Returns the new state.
- If `(current_state, event)` is not in the transitions map, raises `InvalidTransition` with a message that mentions the current state and the event. The current state and history are left unchanged.

### `reset()`

- Sets the current state back to `initial`.
- Sets history back to `[initial]` (a fresh list — reset should not carry state across calls).
- Returns `None`.

### `history()`

- Returns a `list` of the states visited, in order, including the current state. The first element is always `initial`. Each successful `send` appends exactly one element.
- Returns a *copy* — mutating the returned list must not corrupt the machine's internal history.

### `InvalidTransition`

A module-level exception class (subclass of `Exception`). Defined in the starter; your job is to raise it with a helpful message.

## Example: traffic light

```python
states = ["red", "green", "yellow"]
transitions = {
    ("red", "go"): "green",
    ("green", "slow"): "yellow",
    ("yellow", "stop"): "red",
}
get_state, send, history, reset = make_state_machine(states, "red", transitions)

get_state()        # "red"
send("go")         # "green"
send("slow")       # "yellow"
send("stop")       # "red"
history()          # ["red", "green", "yellow", "red"]
send("go")         # "green"
send("stop")       # raises InvalidTransition — no ("green", "stop") mapping
reset()
history()          # ["red"]
```

## Rules

- Python 3.12+.
- Standard library only.
- **No classes.** The state machine must be implemented as a factory function returning four closures. The shared state lives in the enclosing scope and is accessed via `nonlocal` (for rebinding) and direct mutation (for the history list).
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

Or run it in Pyodide through the course runner (which discovers top-level `def test_*` functions in `tests.py`).

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — the skeleton</summary>

You'll want something shaped like:

```python
def make_state_machine(states, initial, transitions):
    # validation first — raise ValueError for bad inputs

    current = initial
    visited = [initial]

    def get_state(): ...
    def send(event): ...
    def history(): ...
    def reset(): ...

    return get_state, send, history, reset
```

All four inner functions reference `current` and `visited` in `make_state_machine`'s frame. Think about which functions *rebind* names (and therefore need `nonlocal`) versus which only mutate captured containers.

</details>

<details>
<summary>Hint 2 — when do you need `nonlocal`?</summary>

`send` changes `current` to a new state. That's a rebind — `current = <something new>` — and requires `nonlocal current`.

`send` also appends to the history list: `visited.append(new_state)`. That's a mutation of the list object, not a rebind of the name. No `nonlocal` needed.

`reset` is the tricky one. Setting `current = initial` is a rebind, so `nonlocal current`. Resetting history: you could do `visited.clear(); visited.append(initial)` (mutation, no `nonlocal`), or `visited = [initial]` (rebind, needs `nonlocal visited`). Either works — the tests only check behavior, not which approach you used. The spec mentions "a fresh list," but `clear` + `append` also produces correct behavior; what matters is that mutating `history()`'s return value after reset doesn't corrupt state.

</details>

<details>
<summary>Hint 3 — why `history()` must return a copy</summary>

If `history()` returns the internal `visited` list directly, a caller can do:

```python
h = history()
h.clear()
```

...and your machine's history is now empty. That's exactly the encapsulation failure closures are supposed to prevent. Return `list(visited)` (or `visited[:]`) to hand out a snapshot.

</details>

<details>
<summary>Hint 4 — independence of two machines</summary>

The last test family builds two state machines from two separate `make_state_machine(...)` calls and asserts one doesn't see the other's state. If this test fails, you've almost certainly reached for module-level state — a global dict, a class attribute, or anything at module scope. Each factory call must create a fresh frame with fresh `current` and `visited` bindings. Done correctly, this falls out automatically.

</details>

## Reference

See the lecture for concept refreshers: `../../content/modules/07-closures-scope/`
