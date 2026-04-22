from __future__ import annotations

import inspect

import pytest

from starter import InvalidTransition, make_state_machine


# A small traffic-light helper used by many tests below.
TRAFFIC_STATES = ["red", "green", "yellow"]
TRAFFIC_TRANSITIONS = {
    ("red", "go"): "green",
    ("green", "slow"): "yellow",
    ("yellow", "stop"): "red",
}


def make_traffic(initial: str = "red"):
    return make_state_machine(TRAFFIC_STATES, initial, TRAFFIC_TRANSITIONS)


# ---------- Construction / validation ----------

def test_factory_returns_four_callables():
    result = make_traffic()
    assert len(result) == 4
    for fn in result:
        assert callable(fn)


def test_factory_returns_get_state_send_history_reset_in_order():
    get_state, send, history, reset = make_traffic()
    # Verify each by behavior (not name) since closures may have various __name__ values.
    assert get_state() == "red"                # get_state returns state
    assert send("go") == "green"               # send returns new state
    assert history() == ["red", "green"]       # history returns list
    assert reset() is None                     # reset returns None


def test_initial_not_in_states_raises_valueerror():
    with pytest.raises(ValueError):
        make_state_machine(["a", "b"], "c", {})


def test_transition_source_state_not_in_states_raises_valueerror():
    with pytest.raises(ValueError):
        make_state_machine(["a", "b"], "a", {("c", "go"): "b"})


def test_transition_destination_state_not_in_states_raises_valueerror():
    with pytest.raises(ValueError):
        make_state_machine(["a", "b"], "a", {("a", "go"): "c"})


# ---------- get_state ----------

def test_get_state_reflects_after_send():
    get_state, send, _, _ = make_traffic("red")
    send("go")
    assert get_state() == "green"


# ---------- send: valid transitions ----------

def test_send_returns_new_state():
    _, send, _, _ = make_traffic("red")
    assert send("go") == "green"


def test_send_chain_red_green_yellow_red():
    _, send, _, _ = make_traffic("red")
    assert send("go") == "green"
    assert send("slow") == "yellow"
    assert send("stop") == "red"


def test_send_from_non_initial_starting_state():
    # Start the machine at "green" to verify no baked-in assumption about initial.
    get_state, send, _, _ = make_traffic("green")
    assert get_state() == "green"
    assert send("slow") == "yellow"


# ---------- send: invalid transitions ----------

def test_send_unknown_event_raises_invalid_transition():
    _, send, _, _ = make_traffic("red")
    with pytest.raises(InvalidTransition):
        send("stop")  # no ("red", "stop") mapping


def test_invalid_send_does_not_change_state():
    get_state, send, _, _ = make_traffic("red")
    try:
        send("stop")
    except InvalidTransition:
        pass
    assert get_state() == "red"


def test_invalid_send_does_not_append_to_history():
    _, send, history, _ = make_traffic("red")
    try:
        send("stop")
    except InvalidTransition:
        pass
    assert history() == ["red"]


# ---------- history ----------

def test_history_initial_is_single_element_list():
    _, _, history, _ = make_traffic("red")
    assert history() == ["red"]


def test_history_grows_on_each_valid_send():
    _, send, history, _ = make_traffic("red")
    send("go")
    send("slow")
    send("stop")
    assert history() == ["red", "green", "yellow", "red"]


def test_history_returns_a_copy_not_internal_list():
    _, send, history, _ = make_traffic("red")
    send("go")
    snapshot = history()
    snapshot.clear()
    # internal history must be untouched
    assert history() == ["red", "green"]


def test_history_after_cycle_and_reset_tracks_full_path_only_since_last_reset():
    _, send, history, reset = make_traffic("red")
    send("go"); send("slow"); send("stop")
    assert history() == ["red", "green", "yellow", "red"]
    reset()
    send("go")
    assert history() == ["red", "green"]


# ---------- reset ----------

def test_reset_returns_none():
    _, _, _, reset = make_traffic("red")
    assert reset() is None


def test_reset_sets_state_back_to_initial():
    get_state, send, _, reset = make_traffic("red")
    send("go"); send("slow")
    reset()
    assert get_state() == "red"


def test_reset_resets_history_to_single_initial():
    _, send, history, reset = make_traffic("red")
    send("go"); send("slow"); send("stop")
    reset()
    assert history() == ["red"]


def test_reset_preserves_initial_not_current_state():
    # Starting at green, walk around the cycle, then reset — should go back to green.
    get_state, send, history, reset = make_traffic("green")
    send("slow"); send("stop"); send("go")
    reset()
    assert get_state() == "green"
    assert history() == ["green"]


# ---------- Independence: two machines do not share state ----------

def test_two_machines_have_independent_state():
    gs1, s1, _, _ = make_traffic("red")
    gs2, s2, _, _ = make_traffic("red")
    s1("go")
    assert gs1() == "green"
    assert gs2() == "red"  # second machine is unaffected


def test_two_machines_have_independent_histories():
    _, s1, h1, _ = make_traffic("red")
    _, s2, h2, _ = make_traffic("red")
    s1("go"); s1("slow")
    s2("go")
    assert h1() == ["red", "green", "yellow"]
    assert h2() == ["red", "green"]


def test_reset_on_one_machine_does_not_affect_the_other():
    gs1, s1, h1, r1 = make_traffic("red")
    gs2, s2, h2, _ = make_traffic("red")
    s1("go"); s2("go")
    r1()
    assert gs1() == "red"
    assert h1() == ["red"]
    # Second machine keeps its progress.
    assert gs2() == "green"
    assert h2() == ["red", "green"]


def test_completely_different_machines_dont_cross_talk():
    # Traffic light.
    tl_gs, tl_send, _, _ = make_traffic("red")
    # Unrelated machine with its own states, initial, and transitions.
    door_gs, door_send, _, _ = make_state_machine(
        ["closed", "open"],
        "closed",
        {("closed", "open"): "open", ("open", "close"): "closed"},
    )
    tl_send("go")
    door_send("open")
    assert tl_gs() == "green"
    assert door_gs() == "open"
    # And the door machine rejects a traffic-light event.
    with pytest.raises(InvalidTransition):
        door_send("slow")


# ---------- Structure: confirm closure-based, no classes ----------

def test_make_state_machine_is_a_function_not_a_class():
    # The spec requires a factory function, not a class.
    assert inspect.isfunction(make_state_machine)


def test_returned_callables_are_functions_with_closures():
    get_state, send, history, reset = make_traffic("red")
    for fn in (get_state, send, history, reset):
        # Each must be a plain function (not a bound method on a class instance),
        # and must have a non-empty __closure__ because it captures enclosing state.
        assert inspect.isfunction(fn), f"{fn!r} should be a function, not {type(fn)}"
        assert fn.__closure__ is not None, f"{fn!r} should capture enclosing state"
        assert len(fn.__closure__) >= 1


# ---------- Miscellaneous ----------

def test_non_string_states_work():
    # States can be any hashable value — integers here.
    gs, send, history, _ = make_state_machine(
        [0, 1, 2], 0, {(0, "next"): 1, (1, "next"): 2}
    )
    assert gs() == 0
    send("next"); send("next")
    assert gs() == 2
    assert history() == [0, 1, 2]


def test_self_transition_allowed():
    # ("a", "stay"): "a" — a loop back to the same state. Must still append to history.
    _, send, history, _ = make_state_machine(["a"], "a", {("a", "stay"): "a"})
    send("stay"); send("stay")
    assert history() == ["a", "a", "a"]


def test_invalid_transition_message_mentions_state_and_event():
    _, send, _, _ = make_traffic("red")
    with pytest.raises(InvalidTransition) as excinfo:
        send("stop")
    msg = str(excinfo.value)
    assert "red" in msg
    assert "stop" in msg
