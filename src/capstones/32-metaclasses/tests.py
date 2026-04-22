from __future__ import annotations

from starter import MiniEnum


# A canonical enum used by most tests.
class Color(MiniEnum):
    RED = 1
    GREEN = 2
    BLUE = 3


# A second enum for cross-type tests.
class Direction(MiniEnum):
    NORTH = "n"
    SOUTH = "s"
    EAST = "e"
    WEST = "w"


# ---------- Member access ----------

def test_member_access_red():
    assert Color.RED is not None


def test_member_has_name_attribute():
    assert Color.RED.name == "RED"


def test_member_has_value_attribute():
    assert Color.RED.value == 1


def test_all_members_have_correct_values():
    assert Color.RED.value == 1
    assert Color.GREEN.value == 2
    assert Color.BLUE.value == 3


def test_string_valued_members():
    assert Direction.NORTH.value == "n"
    assert Direction.NORTH.name == "NORTH"


# ---------- Member is an instance of the enum class ----------

def test_member_is_instance_of_its_class():
    assert isinstance(Color.RED, Color)


def test_members_of_different_enums_are_different_types():
    assert not isinstance(Color.RED, Direction)


# ---------- Singleton identity ----------

def test_member_is_singleton():
    assert Color.RED is Color.RED


def test_separate_lookups_return_same_instance():
    a = Color.RED
    b = Color.RED
    assert a is b


def test_different_members_are_different_objects():
    assert Color.RED is not Color.GREEN


# ---------- Iteration order ----------

def test_list_iterates_members():
    members = list(Color)
    assert len(members) == 3


def test_iteration_order_matches_definition_order():
    names = [m.name for m in Color]
    assert names == ["RED", "GREEN", "BLUE"]


def test_iteration_preserves_order_for_different_enum():
    names = [m.name for m in Direction]
    assert names == ["NORTH", "SOUTH", "EAST", "WEST"]


def test_iterating_twice_works():
    first = list(Color)
    second = list(Color)
    assert first == second


# ---------- len ----------

def test_len_of_enum_class():
    assert len(Color) == 3


def test_len_of_different_enum():
    assert len(Direction) == 4


# ---------- Containment ----------

def test_member_in_enum_class():
    assert Color.RED in Color


def test_all_members_contained():
    assert Color.RED in Color
    assert Color.GREEN in Color
    assert Color.BLUE in Color


def test_foreign_member_not_in_enum():
    assert Direction.NORTH not in Color


def test_random_object_not_in_enum():
    assert 1 not in Color
    assert "RED" not in Color
    assert object() not in Color


# ---------- from_value ----------

def test_from_value_basic():
    assert Color.from_value(1) is Color.RED


def test_from_value_all_members():
    assert Color.from_value(1) is Color.RED
    assert Color.from_value(2) is Color.GREEN
    assert Color.from_value(3) is Color.BLUE


def test_from_value_round_trip():
    for member in Color:
        assert Color.from_value(member.value) is member


def test_from_value_string_values():
    assert Direction.from_value("n") is Direction.NORTH
    assert Direction.from_value("w") is Direction.WEST


def test_from_value_unknown_raises_value_error():
    try:
        Color.from_value(999)
    except ValueError:
        return
    assert False, "expected ValueError for unknown value"


# ---------- repr ----------

def test_repr_of_member():
    assert repr(Color.RED) == "Color.RED"


def test_repr_uses_class_name():
    assert repr(Direction.NORTH) == "Direction.NORTH"


# ---------- Cannot instantiate ----------

def test_calling_enum_class_no_args_raises():
    try:
        Color()
    except TypeError:
        return
    assert False, "expected TypeError when calling Color()"


def test_calling_enum_class_with_value_raises():
    # Unlike real Enum, MiniEnum does not support Color(1) — only from_value().
    try:
        Color(1)
    except TypeError:
        return
    assert False, "expected TypeError when calling Color(1)"


# ---------- Duplicate values rejected at class-define time ----------

def test_duplicate_value_raises_at_define_time():
    try:
        class Bad(MiniEnum):
            A = 1
            B = 1
    except ValueError:
        return
    assert False, "expected ValueError for duplicate value at class definition"


def test_duplicate_value_with_strings_raises():
    try:
        class Bad(MiniEnum):
            X = "same"
            Y = "same"
    except ValueError:
        return
    assert False, "expected ValueError for duplicate string value"


# ---------- Lowercase names and methods are not members ----------

def test_lowercase_names_not_treated_as_members():
    class Mixed(MiniEnum):
        ONE = 1
        TWO = 2
        helper = "not a member"

    assert len(Mixed) == 2
    names = [m.name for m in Mixed]
    assert names == ["ONE", "TWO"]


def test_methods_are_not_members():
    class Traffic(MiniEnum):
        RED = "stop"
        GREEN = "go"

        def describe(self):
            return f"{self.name} means {self.value}"

    assert len(Traffic) == 2
    # The method survives on the class and works on members.
    assert Traffic.RED.describe() == "RED means stop"
