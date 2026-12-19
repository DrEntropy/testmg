# testmg — Turing Machine demo

A simple project using Python and Flask to demonstrate how Turing machines
work. It ships with an **add one** machine for binary numbers, and the state
transition table can be edited in the browser.

## Run

```sh
uv run testmg        # http://127.0.0.1:5000
```

## Use

- Enter a binary input (e.g. `1011`), then **Reset**, **Step** through one
  transition at a time, or **Run** to halt (with a step limit).
- The tape shows the highlighted cell under the head, the current state, and
  a trace of every step. A missing transition halts as `reject`; entering
  `accept`/`reject` as a next state halts explicitly.
- Edit the transition table (state, read, write, move `L`/`R`/`S`, next
  state) and **Apply table** to try your own machine. Invalid tables
  (duplicates, bad moves, multi-character symbols) are rejected with a
  message and the previous machine is kept. Editing resets the run.

## Layout

- `src/testmg/machine.py` — dependency-free engine: `TuringMachine`,
  `TapeRun`, transition parsing/validation, and the add-one preset.
- `src/testmg/app.py` — Flask app factory, routes, and JSON endpoints
  (`GET /api/machine`, `GET /api/run`).
- `tests/` — engine and web tests: `uv run pytest -q`.
