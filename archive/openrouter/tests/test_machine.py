import pytest

from testmg.machine import (
    TapeRun,
    add_one_machine,
    parse_transitions,
    TuringMachine,
)


@pytest.mark.parametrize(
    ("input_text", "expected"),
    [("", "1"), ("0", "1"), ("1", "10"), ("10", "11"), ("11", "100"),
     ("1000", "1001"), ("1011", "1100"), ("111", "1000"), ("1111", "10000")],
)
def test_add_one_binary(input_text, expected):
    run = TapeRun.new(add_one_machine(), input_text).run()
    assert run.halted
    assert run.state == "accept"
    assert run.output == expected


def test_step_by_step_stops_at_halt():
    run = TapeRun.new(add_one_machine(), "1")
    assert run.step() is True  # q0: skip the 1
    assert run.step() is True  # q0 -> q1 on the blank
    assert run.step() is True  # q1: 1 -> 0, move left
    assert run.step() is True  # q2: write 1 on blank, accept
    assert run.halted
    assert run.step() is False
    assert run.output == "10"


def test_missing_transition_rejects():
    machine = TuringMachine("empty", transitions=[])
    run = TapeRun.new(machine, "0").run()
    assert run.state == "reject"
    assert run.output == "0"


def test_duplicate_transition_rejected():
    with pytest.raises(ValueError, match="duplicate"):
        TuringMachine("dup", transitions=parse_transitions(
            [("q0", "0", "0", "R", "q0"), ("q0", "0", "1", "R", "q0")]
        ))


def test_invalid_move_rejected():
    with pytest.raises(ValueError, match="invalid move"):
        parse_transitions([("q0", "0", "0", "X", "q0")])


def test_blank_in_input_rejected():
    with pytest.raises(ValueError, match="blank"):
        TapeRun.new(add_one_machine(), "1_0")
