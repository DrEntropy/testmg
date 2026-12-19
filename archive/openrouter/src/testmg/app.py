"""Flask front end: step/run a Turing machine and edit its transition table."""

from __future__ import annotations

from flask import Flask, abort, flash, redirect, render_template, request, url_for

from .machine import PRESETS, TapeRun, TuringMachine, parse_transitions


def _fresh_run(machine: TuringMachine, input_text: str) -> TapeRun | None:
    try:
        return TapeRun.new(machine, input_text)
    except ValueError as exc:
        flash(str(exc))
        return None


def create_app() -> Flask:
    app = Flask(__name__)
    app.secret_key = "testmg-demo"  # single-user demo; flashes only
    app.extensions["machine"] = PRESETS["add-one"]
    app.extensions["run"] = _fresh_run(app.extensions["machine"], "1011")

    @app.get("/")
    def index():
        return render_template(
            "index.html",
            machine=app.extensions["machine"],
            run=app.extensions["run"],
            presets=PRESETS,
        )

    @app.post("/preset")
    def preset():
        name = request.form.get("preset", "")
        if name not in PRESETS:
            abort(404)
        app.extensions["machine"] = PRESETS[name]
        app.extensions["run"] = _fresh_run(app.extensions["machine"], request.form.get("input", ""))
        return redirect(url_for("index"))

    @app.post("/reset")
    def reset():
        app.extensions["run"] = _fresh_run(
            app.extensions["machine"], request.form.get("input", "")
        )
        return redirect(url_for("index"))

    @app.post("/step")
    def step():
        run = app.extensions["run"]
        if run is not None:
            run.step()
        return redirect(url_for("index"))

    @app.post("/run")
    def run_all():
        run = app.extensions["run"]
        if run is not None:
            try:
                run.run(max_steps=int(request.form.get("max_steps", 1000)))
            except ValueError:
                flash("max_steps must be a whole number")
        return redirect(url_for("index"))

    @app.post("/machine")
    def edit_machine():
        # Table is submitted as parallel lists, one row per transition.
        rows = [
            {
                "state": s,
                "read": r,
                "write": w,
                "move": m,
                "next_state": n,
            }
            for s, r, w, m, n in zip(
                request.form.getlist("state"),
                request.form.getlist("read"),
                request.form.getlist("write"),
                request.form.getlist("move"),
                request.form.getlist("next_state"),
            )
        ]
        # Skip fully-blank rows (the "add a row" affordance).
        rows = [r for r in rows if any(v.strip() for v in r.values())]
        try:
            machine = TuringMachine(
                name=request.form.get("name", "Custom machine") or "Custom machine",
                transitions=parse_transitions(rows),
                start_state=request.form.get("start_state", "q0") or "q0",
            )
        except ValueError as exc:
            flash(f"Invalid transition table: {exc}")
            return redirect(url_for("index"))
        app.extensions["machine"] = machine
        app.extensions["run"] = _fresh_run(machine, request.form.get("input", ""))
        flash("Transition table updated.")
        return redirect(url_for("index"))

    @app.get("/api/machine")
    def api_machine():
        return app.extensions["machine"].to_dict()

    @app.get("/api/run")
    def api_run():
        run = app.extensions["run"]
        if run is None:
            return {"run": None}, 404
        return {
            "state": run.state,
            "head": run.head,
            "steps": run.steps,
            "halted": run.halted,
            "output": run.output,
            "tape": run.tape_view(),
            "history": run.history,
        }

    return app


def main() -> None:
    create_app().run(host="127.0.0.1", port=5000, debug=True)


if __name__ == "__main__":
    main()
