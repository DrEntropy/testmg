"""Flask UI for the Turing machine demo."""
from __future__ import annotations

import json

from flask import Flask, jsonify, render_template, request, session

from .machine import ADD_ONE, BLANK, Simulation, validate_input, validate_table

MAX_STEPS_DEFAULT = 1000


def create_app() -> Flask:
    app = Flask(__name__)
    app.secret_key = "testmg-dev-secret"

    def get_sim() -> Simulation:
        # Rebuild from the session so state survives across requests.
        data = session.get("sim")
        transitions = [dict(r) for r in data["transitions"]] if data else [t.to_dict() for t in ADD_ONE]
        sim = Simulation(validate_table(transitions), data["input"] if data else "1011")
        if data:
            sim.tape = {int(k): v for k, v in data["tape"].items()}
            sim.head, sim.state = data["head"], data["state"]
            sim.halted, sim.status, sim.trace = data["halted"], data["status"], data["trace"]
        return sim

    def save(sim: Simulation):
        session["sim"] = {
            "transitions": [t.to_dict() for t in sim.transitions],
            "input": sim.input_str, "tape": sim.tape, "head": sim.head,
            "state": sim.state, "halted": sim.halted, "status": sim.status,
            "trace": sim.trace,
        }
        session.modified = True

    def context(sim, error=None, notice=None):
        # Tape window: show head plus some context, blanks as _.
        lo, hi = min([0, sim.head] + list(sim.tape)), max([0, sim.head] + list(sim.tape))
        lo, hi = max(lo, sim.head - 6), min(hi, sim.head + 6)
        cells = [{"pos": i, "symbol": sim.tape.get(i, BLANK), "head": i == sim.head}
                 for i in range(lo, hi + 1)]
        return {"sim": sim, "cells": cells, "error": error, "notice": notice,
                "max_steps": MAX_STEPS_DEFAULT}

    def apply_action(action: str, sim: Simulation) -> tuple[str | None, str | None]:
        """Return (error, notice)."""
        if action == "reset":
            try:
                sim.reset(validate_input(request.form.get("input", sim.input_str)))
            except ValueError as exc:
                return str(exc), None
            return None, "Reset."
        if action == "step":
            if sim.halted:
                return None, f"Already halted ({sim.status}). Reset to run again."
            sim.step()
            return None, None
        if action == "run":
            try:
                limit = max(1, int(request.form.get("max_steps", MAX_STEPS_DEFAULT)))
            except ValueError:
                return "step limit must be an integer", None
            if not sim.halted:
                sim.run(limit)
            return None, None
        if action == "apply_table":
            try:
                rows = json.loads(request.form.get("transitions_json", "[]"))
                sim.transitions = validate_table(rows)
            except (json.JSONDecodeError, ValueError) as exc:
                return f"Invalid table: {exc} (previous machine kept)", None
            sim.reset()  # editing resets the run
            return None, "Transition table applied."
        return "unknown action", None

    @app.get("/")
    def index():
        return render_template("index.html", **context(get_sim()))

    @app.post("/")
    def index_post():
        sim = get_sim()
        error, notice = apply_action(request.form.get("action", ""), sim)
        save(sim)
        return render_template("index.html", **context(sim, error, notice))

    # JSON API mirroring the form actions (useful for tests / scripting).
    @app.post("/api/<action>")
    def api(action):
        sim = get_sim()
        payload = request.get_json(silent=True) or {}
        if action == "reset":
            try:
                sim.reset(validate_input(str(payload.get("input", sim.input_str))))
            except ValueError as exc:
                return jsonify(error=str(exc), status=sim.status), 400
        elif action == "step":
            sim.step()
        elif action == "run":
            sim.run(int(payload.get("max_steps", MAX_STEPS_DEFAULT)))
        elif action == "table":
            try:
                sim.transitions = validate_table(payload.get("transitions", []))
            except ValueError as exc:
                return jsonify(error=f"Invalid table: {exc}"), 400
            sim.reset()
        else:
            return jsonify(error="unknown action"), 404
        save(sim)
        return jsonify(input=sim.input_str, tape=sim.tape_string(), head=sim.head,
                       state=sim.state, halted=sim.halted, status=sim.status,
                       transitions=[t.to_dict() for t in sim.transitions], trace=sim.trace)

    return app


def main():
    create_app().run(host="127.0.0.1", port=5000)


if __name__ == "__main__":
    main()
