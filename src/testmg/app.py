"""Flask web UI for the Turing-machine demo."""

from __future__ import annotations

import os

from flask import Flask, redirect, render_template, request, session, url_for

from .machine import (
    ADD_ONE_ROWS,
    DEFAULT_STEP_LIMIT,
    Machine,
    TableError,
    rows_from_transitions,
    validate_table,
)

SESSION_KEY = "machine"


def _load() -> Machine:
    if SESSION_KEY in session:
        try:
            return Machine.from_session(session[SESSION_KEY])
        except (TableError, KeyError, ValueError, TypeError):
            pass
    return Machine()


def _save(machine: Machine) -> None:
    session[SESSION_KEY] = machine.to_session()
    session.modified = True


def _parse_table_form() -> list[tuple[str, str, str, str, str]]:
    """Collect rows from state_0/read_0/... form fields, in index order."""
    indices = sorted(
        {int(k.rsplit("_", 1)[1]) for k in request.form if k.startswith("state_") and k.rsplit("_", 1)[1].isdigit()}
    )
    return [
        tuple(request.form.get(f"{field}_{i}", "") for field in ("state", "read", "write", "move", "next"))
        for i in indices
    ]


def create_app() -> Flask:
    app = Flask(__name__)
    app.secret_key = os.environ.get("TESTMG_SECRET_KEY", "testmg-dev-secret")

    @app.get("/")
    def index():
        machine = _load()
        return render_template(
            "index.html",
            machine=machine,
            rows=rows_from_transitions(machine.transitions),
            error=session.pop("error", None),
            step_limit=DEFAULT_STEP_LIMIT,
        )

    @app.post("/reset")
    def reset():
        machine = _load()
        machine.reset(request.form.get("input", ""))
        _save(machine)
        return redirect(url_for("index"))

    @app.post("/step")
    def step():
        machine = _load()
        if machine.status == "running":
            machine.step()
        _save(machine)
        return redirect(url_for("index"))

    @app.post("/run")
    def run():
        machine = _load()
        if machine.status == "running":
            try:
                limit = max(1, int(request.form.get("step_limit", DEFAULT_STEP_LIMIT)))
            except ValueError:
                limit = DEFAULT_STEP_LIMIT
            machine.run(limit)
        _save(machine)
        return redirect(url_for("index"))

    @app.post("/apply_table")
    def apply_table():
        machine = _load()
        try:
            transitions = validate_table(_parse_table_form())
        except TableError as exc:
            session["error"] = str(exc)  # keep previous machine
            session.modified = True
            return redirect(url_for("index"))
        machine = Machine(transitions=transitions)
        machine.reset(request.form.get("input", machine.input_text))
        _save(machine)
        return redirect(url_for("index"))

    @app.post("/restore_default")
    def restore_default():
        machine = Machine(transitions=validate_table(ADD_ONE_ROWS))
        machine.reset(request.form.get("input", ""))
        _save(machine)
        return redirect(url_for("index"))

    return app


app = create_app()
