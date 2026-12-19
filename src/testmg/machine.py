"""Core Turing-machine model (no Flask dependency)."""

from __future__ import annotations

from dataclasses import dataclass, field

BLANK = "_"
START_STATE = "q0"
ACCEPT = "accept"
REJECT = "reject"
MOVES = ("L", "R", "S")
DEFAULT_STEP_LIMIT = 1000

# (state, read) -> (write, move, next_state)
Transition = tuple[tuple[str, str], tuple[str, str, str]]


class TableError(ValueError):
    """Raised when a transition table is invalid."""


def validate_table(rows: list[tuple[str, str, str, str, str]]) -> dict[tuple[str, str], tuple[str, str, str]]:
    """Validate raw (state, read, write, move, next) rows; return transition dict.

    Blank rows (all fields empty) are ignored. Raises TableError on
    duplicates, bad moves, empty states, or multi-character symbols.
    """
    transitions: dict[tuple[str, str], tuple[str, str, str]] = {}
    for i, row in enumerate(rows, start=1):
        if len(row) != 5:
            raise TableError(f"Row {i}: expected 5 fields, got {len(row)}")
        state, read, write, move, nxt = (str(c).strip() for c in row)
        if not any((state, read, write, move, nxt)):
            continue  # blank row
        if not state or not nxt:
            raise TableError(f"Row {i}: state and next state must not be empty")
        if len(read) != 1 or len(write) != 1:
            raise TableError(f"Row {i}: read and write must be exactly one character")
        if move not in MOVES:
            raise TableError(f"Row {i}: move must be one of L, R, S (got {move!r})")
        key = (state, read)
        if key in transitions:
            raise TableError(f"Row {i}: duplicate transition for state {state!r} reading {read!r}")
        transitions[key] = (write, move, nxt)
    if not transitions:
        raise TableError("Transition table is empty")
    return transitions


def rows_from_transitions(transitions: dict[tuple[str, str], tuple[str, str, str]]) -> list[tuple[str, str, str, str, str]]:
    return [(s, r, w, m, n) for (s, r), (w, m, n) in sorted(transitions.items())]


# Binary add-one: scan right to the blank, then propagate a carry left.
# q0: move right over 0/1; on blank switch to carry state.
# q1: 1 -> 0, move left (carry continues); 0 -> 1, halt accept;
#     blank -> 1, halt accept (input was empty / all ones handled above).
ADD_ONE_ROWS: list[tuple[str, str, str, str, str]] = [
    ("q0", "0", "0", "R", "q0"),
    ("q0", "1", "1", "R", "q0"),
    ("q0", BLANK, BLANK, "L", "q1"),
    ("q1", "1", "0", "L", "q1"),
    ("q1", "0", "1", "S", ACCEPT),
    ("q1", BLANK, "1", "S", ACCEPT),
]
ADD_ONE = validate_table(ADD_ONE_ROWS)


@dataclass
class Step:
    number: int
    state: str
    read: str
    write: str
    move: str
    next_state: str
    head: int  # head position after the move

    def as_dict(self) -> dict:
        return {
            "number": self.number, "state": self.state, "read": self.read,
            "write": self.write, "move": self.move, "next_state": self.next_state,
            "head": self.head,
        }


@dataclass
class Machine:
    transitions: dict[tuple[str, str], tuple[str, str, str]] = field(default_factory=lambda: dict(ADD_ONE))
    tape: dict[int, str] = field(default_factory=dict)  # sparse; missing = BLANK
    head: int = 0
    state: str = START_STATE
    status: str = "running"  # running | accept | reject | step-limit
    trace: list[Step] = field(default_factory=list)
    input_text: str = ""

    # -- construction -----------------------------------------------------
    @classmethod
    def from_rows(cls, rows, input_text: str = "") -> "Machine":
        return cls(transitions=validate_table(rows), input_text=input_text)

    def reset(self, input_text: str = "") -> None:
        self.input_text = input_text
        self.tape = {i: ch for i, ch in enumerate(input_text) if ch != BLANK}
        self.head = 0
        self.state = START_STATE
        self.status = "running"
        self.trace = []

    # -- inspection -------------------------------------------------------
    def read(self) -> str:
        return self.tape.get(self.head, BLANK)

    def tape_window(self, radius: int = 5) -> list[tuple[int, str]]:
        """Cells from head-radius to head+radius (blanks included)."""
        return [(i, self.tape.get(i, BLANK)) for i in range(self.head - radius, self.head + radius + 1)]

    def tape_string(self) -> str:
        if not self.tape:
            return BLANK
        lo, hi = min(self.tape), max(self.tape)
        return "".join(self.tape.get(i, BLANK) for i in range(lo, hi + 1))

    # -- execution --------------------------------------------------------
    def step(self) -> Step | None:
        """Apply one transition. Returns None if already halted."""
        if self.status != "running":
            return None
        key = (self.state, self.read())
        if key not in self.transitions:
            self.status = REJECT  # missing transition halts as reject
            return None
        write, move, nxt = self.transitions[key]
        read = self.read()
        if write == BLANK:
            self.tape.pop(self.head, None)
        else:
            self.tape[self.head] = write
        self.head += {"L": -1, "R": 1, "S": 0}[move]
        self.state = nxt
        if nxt == ACCEPT:
            self.status = ACCEPT
        elif nxt == REJECT:
            self.status = REJECT
        record = Step(len(self.trace) + 1, key[0], read, write, move, nxt, self.head)
        self.trace.append(record)
        return record

    def run(self, limit: int = DEFAULT_STEP_LIMIT) -> None:
        for _ in range(limit):
            if self.step() is None:
                return
        if self.status == "running":
            self.status = "step-limit"

    # -- (de)serialisation for Flask sessions -----------------------------
    def to_session(self) -> dict:
        return {
            "transitions": [[s, r, w, m, n] for (s, r), (w, m, n) in sorted(self.transitions.items())],
            "tape": {str(k): v for k, v in self.tape.items()},
            "head": self.head, "state": self.state, "status": self.status,
            "trace": [s.as_dict() for s in self.trace], "input_text": self.input_text,
        }

    @classmethod
    def from_session(cls, data: dict) -> "Machine":
        m = cls(transitions=validate_table([tuple(r) for r in data["transitions"]]))
        m.tape = {int(k): v for k, v in data.get("tape", {}).items()}
        m.head, m.state, m.status = data.get("head", 0), data.get("state", START_STATE), data.get("status", "running")
        m.trace = [Step(**s) for s in data.get("trace", [])]
        m.input_text = data.get("input_text", "")
        return m
