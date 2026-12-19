import pytest

from testmg.machine import ADD_ONE_ROWS, Machine, TableError, validate_table


def run_add_one(text):
    m = Machine()
    m.reset(text)
    m.run()
    return m


@pytest.mark.parametrize("inp,expected", [("1011", "1100"), ("0", "1"), ("1", "10"), ("111", "1000"), ("", "1"), ("10", "11")])
def test_add_one(inp, expected):
    m = run_add_one(inp)
    assert m.status == "accept"
    assert m.tape_string() == expected


def test_step_and_missing_transition_rejects():
    m = Machine()
    m.reset("2")  # no transition for q0 reading '2'
    assert m.step() is None
    assert m.status == "reject"


def test_step_limit():
    m = Machine(transitions=validate_table([("q0", "0", "0", "R", "q0"), ("q0", "_", "_", "L", "q0")]))
    m.reset("0")
    m.run(limit=3)
    assert m.status == "step-limit" and len(m.trace) == 3


@pytest.mark.parametrize("rows", [
    [("q0", "0", "0", "R", "q0"), ("q0", "0", "1", "L", "q0")],  # duplicate
    [("q0", "0", "0", "X", "q0")],  # bad move
    [("q0", "00", "0", "R", "q0")],  # multi-char read
    [("q0", "0", "00", "R", "q0")],  # multi-char write
    [("", "0", "0", "R", "q0")],  # empty state
    [],  # empty table
])
def test_invalid_tables(rows):
    with pytest.raises(TableError):
        validate_table(rows)


def test_blank_rows_ignored_and_default_table_valid():
    assert validate_table([("", "", "", "", "")] + ADD_ONE_ROWS)
