"""Deterministic single-tape Turing machine engine (no web dependencies)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

BLANK = "_"
ACCEPT = "accept"
REJECT = "reject"

_MOVES = {"L": -1, "R": 1, "S": 0, "<": -1, ">": 1, "STAY": 0}


def normalize_move(move: str) -> str:
    """Return 'L', 'R' or 'S'; raise ValueError for anything else."""
    key = move.strip().upper()
    if key not in _MOVES:
        raise ValueError(f"invalid move {move!r}: expected L, R or S")
    return {"L": "L", "<": "L", "R": "R", ">": "R", "S": "S", "STAY": "S"}[key]


@dataclass(frozen=True)
class Transition:
    state: str
    read: str
    write: str
    move: str  # "L", "R" or "S"
    next_state: str

    def __post_init__(self) -> None:
        if not self.state or not self.next_state:
            raise ValueError("state and next_state must be non-empty")
        if len(self.read) != 1 or len(self.write) != 1:
            raise ValueError("read and write must be single characters")
        if self.move not in ("L", "R", "S"):
            raise ValueError(f"invalid move {self.move!r}: expected L, R or S")


@dataclass
class TuringMachine:
    name: str
    transitions: list[Transition] = field(default_factory=list)
    start_state: str = "q0"
    blank: str = BLANK

    def __post_init__(self) -> None:
        if len(self.blank) != 1:
            raise ValueError("blank must be a single character")
        if not self.start_state:
            raise ValueError("start_state must be non-empty")
        seen: set[tuple[str, str]] = set()
        for t in self.transitions:
            key = (t.state, t.read)
            if key in seen:
                raise ValueError(f"duplicate transition for state {t.state!r} on {t.read!r}")
            seen.add(key)

    def transition_for(self, state: str, symbol: str) -> Transition | None:
        for t in self.transitions:
            if t.state == state and t.read == symbol:
                return t
        return None

    def states(self) -> list[str]:
        ordered = []
        for t in self.transitions:
            for s in (t.state, t.next_state):
                if s not in ordered:
                    ordered.append(s)
        return ordered

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "start_state": self.start_state,
            "blank": self.blank,
            "transitions": [
                {
                    "state": t.state,
                    "read": t.read,
                    "write": t.write,
                    "move": t.move,
                    "next_state": t.next_state,
                }
                for t in self.transitions
            ],
        }


def parse_transitions(rows: Iterable[dict | tuple]) -> list[Transition]:
    """Build transitions from dicts or 5-tuples (state, read, write, move, next).

    Accepts moves L/R/S (also <, >, STAY). Raises ValueError on bad input.
    """
    transitions = []
    for row in rows:
        if isinstance(row, dict):
            try:
                values = (row["state"], row["read"], row["write"], row["move"], row["next_state"])
            except KeyError as exc:
                raise ValueError(f"transition row missing key {exc}") from exc
        else:
            values = tuple(row)
            if len(values) != 5:
                raise ValueError("transition rows must have 5 fields: state, read, write, move, next_state")
        state, read, write, move, next_state = (str(v).strip() for v in values)
        transitions.append(
            Transition(state, read, write, normalize_move(move), next_state)
        )
    return transitions


def add_one_machine() -> TuringMachine:
    """Add one to a binary number written left-aligned on the tape.

    q0 skips to the blank, q1 fixes the rightmost bit, q2 carries left.
    Halting in 'accept' (via q2's fall-through handling) is signalled by
    reaching accept; the result is the tape contents before the first blank.
    """
    return TuringMachine(
        name="Add one (binary)",
        start_state="q0",
        transitions=parse_transitions(
            [
                ("q0", "0", "0", "R", "q0"),
                ("q0", "1", "1", "R", "q0"),
                ("q0", BLANK, BLANK, "L", "q1"),
                ("q1", "0", "1", "S", ACCEPT),
                ("q1", "1", "0", "L", "q2"),
                ("q1", BLANK, "1", "S", ACCEPT),
                ("q2", "1", "0", "L", "q2"),
                ("q2", "0", "1", "S", ACCEPT),
                ("q2", BLANK, "1", "S", ACCEPT),
            ]
        ),
    )


PRESETS: dict[str, TuringMachine] = {"add-one": add_one_machine()}


@dataclass
class TapeRun:
    """A single execution. Tape is a sparse dict: position -> symbol."""

    machine: TuringMachine
    tape: dict[int, str] = field(default_factory=dict)
    head: int = 0
    state: str = ""
    steps: int = 0
    history: list[dict] = field(default_factory=list)

    @classmethod
    def new(cls, machine: TuringMachine, input_text: str) -> TapeRun:
        if machine.blank in input_text:
            raise ValueError(f"input must not contain the blank symbol {machine.blank!r}")
        run = cls(machine=machine, state=machine.start_state)
        run.tape = dict(enumerate(input_text))
        return run

    @property
    def halted(self) -> bool:
        return self.state in (ACCEPT, REJECT)

    @property
    def output(self) -> str:
        """Non-blank symbols from the leftmost written cell onwards."""
        if not self.tape:
            return ""
        return "".join(
            self.tape.get(i, self.machine.blank)
            for i in range(min(self.tape), max(self.tape) + 1)
            if self.tape.get(i, self.machine.blank) != self.machine.blank
        ).rstrip(self.machine.blank)

    def symbol_under_head(self) -> str:
        return self.tape.get(self.head, self.machine.blank)

    def step(self) -> bool:
        """Apply one transition. Return False (no-op) once halted."""
        if self.halted:
            return False
        transition = self.machine.transition_for(self.state, self.symbol_under_head())
        record = {
            "step": self.steps + 1,
            "state": self.state,
            "head": self.head,
            "read": self.symbol_under_head(),
            "tape": self.tape_view(),
        }
        if transition is None:
            # No rule for this (state, symbol): halt as rejected.
            self.state = REJECT
            record.update({"write": None, "move": None, "next_state": REJECT, "result": "no transition"})
        else:
            self.tape[self.head] = transition.write
            self.head += {"L": -1, "R": 1, "S": 0}[transition.move]
            self.state = transition.next_state
            record.update(
                {
                    "write": transition.write,
                    "move": transition.move,
                    "next_state": transition.next_state,
                    "result": "ok",
                }
            )
        self.steps += 1
        self.history.append(record)
        return True

    def run(self, max_steps: int = 1000) -> TapeRun:
        for _ in range(max_steps):
            if self.halted or not self.step():
                break
        return self

    def tape_view(self, window: int = 12) -> list[tuple[int, str]]:
        """Cells around the head, padded with blanks (for display)."""
        if not self.tape:
            lo, hi = self.head - window // 2, self.head + window // 2
        else:
            lo, hi = min(min(self.tape), self.head), max(max(self.tape), self.head)
        return [(i, self.tape.get(i, self.machine.blank)) for i in range(lo, hi + 1)]
