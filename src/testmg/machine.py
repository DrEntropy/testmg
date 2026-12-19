"""Core Turing machine model, independent of Flask."""
from __future__ import annotations

from dataclasses import dataclass, field

BLANK = "_"
ACCEPT = "accept"
REJECT = "reject"
HALTING = {ACCEPT, REJECT}
MOVES = {"L", "R", "S"}


@dataclass(frozen=True)
class Transition:
    state: str
    read: str
    write: str
    move: str  # L, R, or S
    next_state: str

    def to_dict(self) -> dict:
        return {
            "state": self.state, "read": self.read, "write": self.write,
            "move": self.move, "next_state": self.next_state,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Transition":
        return cls(state=str(d.get("state", "")).strip(),
                   read=str(d.get("read", "")).strip(),
                   write=str(d.get("write", "")).strip(),
                   move=str(d.get("move", "")).strip().upper(),
                   next_state=str(d.get("next_state", "")).strip())


def validate_table(rows) -> list[Transition]:
    """Validate raw dicts; return Transition list or raise ValueError."""
    if not rows:
        raise ValueError("transition table is empty")
    seen = {}
    result = []
    for i, row in enumerate(rows, 1):
        try:
            t = Transition.from_dict(row)
        except Exception as exc:
            raise ValueError(f"row {i}: invalid transition ({exc})") from exc
        if not t.state:
            raise ValueError(f"row {i}: state is empty")
        if not t.next_state:
            raise ValueError(f"row {i}: next state is empty")
        if len(t.read) != 1:
            raise ValueError(f"row {i}: read symbol must be exactly one character")
        if len(t.write) != 1:
            raise ValueError(f"row {i}: write symbol must be exactly one character")
        if t.move not in MOVES:
            raise ValueError(f"row {i}: move must be L, R, or S")
        key = (t.state, t.read)
        if key in seen:
            raise ValueError(f"duplicate transition for state={t.state!r} read={t.read!r}")
        seen[key] = t
        result.append(t)
    return result


# Binary add-one: q0 scans right to the blank, q1 carries left.
ADD_ONE: list[Transition] = [
    Transition("q0", "0", "0", "R", "q0"),
    Transition("q0", "1", "1", "R", "q0"),
    Transition("q0", BLANK, BLANK, "L", "q1"),
    Transition("q1", "0", "1", "R", ACCEPT),
    Transition("q1", "1", "0", "L", "q1"),
    Transition("q1", BLANK, "1", "R", ACCEPT),
]


@dataclass
class Simulation:
    transitions: list[Transition]
    input_str: str
    tape: dict[int, str] = field(default_factory=dict)
    head: int = 0
    state: str = "q0"
    halted: bool = False
    status: str = "running"  # running | accept | reject | limit
    trace: list[dict] = field(default_factory=list)

    def __post_init__(self):
        self.reset()

    def reset(self, input_str: str | None = None):
        if input_str is not None:
            self.input_str = input_str
        self.tape = {i: ch for i, ch in enumerate(self.input_str) if ch != BLANK}
        self.head = 0
        self.state = "q0"
        self.halted = False
        self.status = "running"
        self.trace = []

    def lookup(self, state: str, symbol: str) -> Transition | None:
        for t in self.transitions:
            if t.state == state and t.read == symbol:
                return t
        return None

    def current_symbol(self) -> str:
        return self.tape.get(self.head, BLANK)

    def tape_string(self) -> str:
        if not self.tape:
            return BLANK
        return "".join(self.tape.get(i, BLANK) for i in range(min(self.tape), max(self.tape) + 1))

    def step(self) -> dict | None:
        """Advance one transition. Return trace entry, or None if already halted."""
        if self.halted:
            return None
        symbol = self.current_symbol()
        t = self.lookup(self.state, symbol)
        entry = {
            "step": len(self.trace) + 1, "state": self.state, "head": self.head,
            "read": symbol, "write": None, "move": None, "next_state": None,
            "tape": self.tape_string(),
        }
        if t is None:
            self.halted, self.status = True, REJECT
            entry["result"] = "no transition -> reject"
        else:
            entry.update(write=t.write, move=t.move, next_state=t.next_state)
            if t.write == BLANK:
                self.tape.pop(self.head, None)
            else:
                self.tape[self.head] = t.write
            self.head += {"L": -1, "R": 1, "S": 0}[t.move]
            self.state = t.next_state
            entry["tape"] = self.tape_string()
            if t.next_state in HALTING:
                self.halted, self.status = True, t.next_state
                entry["result"] = f"halt: {t.next_state}"
        self.trace.append(entry)
        return entry

    def run(self, max_steps: int = 1000) -> None:
        for _ in range(max_steps):
            if self.halted:
                break
            self.step()
        if not self.halted:
            self.halted, self.status = True, "limit"
            self.trace.append({
                "step": len(self.trace) + 1, "state": self.state, "head": self.head,
                "read": self.current_symbol(), "write": None, "move": None,
                "next_state": None, "tape": self.tape_string(),
                "result": f"step limit ({max_steps}) exceeded",
            })


def validate_input(s: str) -> str:
    s = s.strip()
    if not s:
        raise ValueError("input must not be empty")
    if any(ch not in "01" for ch in s):
        raise ValueError("input must be a binary number (only 0 and 1)")
    return s
