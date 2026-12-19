# /// script
# requires-python = ">=3.12"
# dependencies = ["flask==3.1.3", "pytest==9.2.0"]
# ///
"""Check the two local builds, optionally including the archived pilot."""
import argparse
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import warnings

ROOT = Path(__file__).resolve().parent


def check_engine(provider):
    from testmg import machine as m

    for width in range(11):
        for value in range(2**width):
            bits = format(value, f"0{width}b") if width else ""
            expected = format(value + 1, "b").zfill(width)
            if provider == "openrouter":
                sim = m.TapeRun.new(m.add_one_machine(), bits)
                sim.run()
                status, output = sim.state, sim.output
            elif provider == "muse-inference":
                sim = m.Machine()
                sim.reset(bits)
                sim.run()
                status, output = sim.status, sim.tape_string()
            else:
                sim = m.Simulation(m.ADD_ONE, bits)
                sim.run()
                status, output = sim.status, sim.tape_string()
            assert (status, output) == ("accept", expected), (bits, status, output)
    print("Binary increment passed for 2,047 inputs including the empty tape.")


def check_cookie(provider):
    from testmg import create_app

    client = create_app().test_client()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        if provider == "ollama":
            reset = client.post("/", data={"action": "reset", "input": "1" * 300})
            run = client.post("/", data={"action": "run", "max_steps": 1000})
        else:
            reset = client.post("/reset", data={"input": "1" * 300})
            run = client.post("/run")
        assert reset.status_code in (200, 302) and run.status_code in (200, 302)
        size = len(run.headers.get("Set-Cookie", "").encode("latin1"))
        print(f"300 ones, run response Set-Cookie header value: {size:,} bytes")
        for warning in caught:
            print(warning.message)


def verify(include_pilot):
    runs = json.loads((ROOT / "runs.json").read_text())
    for name, run in runs.items():
        if name == "openrouter" and not include_pilot:
            continue
        print(f"\n{name}", flush=True)
        with tempfile.TemporaryDirectory() as tmp:
            if run["commit"]:
                archive = subprocess.check_output(
                    ["git", "archive", "--format=tar", run["commit"], "src", "tests"],
                    cwd=ROOT,
                )
                with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
                    tar.extractall(tmp, filter="data")
            else:
                shutil.copytree(ROOT / "archive" / name, tmp, dirs_exist_ok=True)

            # Each project uses the same import name. Keep their modules separate.
            env = dict(
                os.environ,
                PYTHONPATH=str(Path(tmp) / "src"),
                PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
            )
            for args in (
                ["-m", "pytest", "-q", "tests"],
                [str(Path(__file__).resolve()), "--probe", name],
            ):
                subprocess.run([sys.executable, *args], cwd=tmp, env=env, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--include-pilot", action="store_true", help="also check the OpenRouter archive"
    )
    parser.add_argument("--probe", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.probe:
        # Run inside the temporary project, even if another testmg is installed.
        sys.path.insert(0, str(Path.cwd() / "src"))
        check_engine(args.probe)
        check_cookie(args.probe)
    else:
        verify(args.include_pilot)
