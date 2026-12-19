import pytest

from testmg.app import create_app


@pytest.fixture
def client():
    app = create_app()
    app.config.update(TESTING=True)
    return app.test_client()


def test_index_shows_add_one_table(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"Add one (binary)" in resp.data
    assert b"1011" in resp.data


def test_step_then_run(client):
    client.post("/step")
    assert client.get("/api/run").get_json()["steps"] == 1
    client.post("/run", data={"max_steps": 1000})
    run = client.get("/api/run").get_json()
    assert run["halted"] is True
    assert run["output"] == "1100"  # default input 1011 + 1


def test_reset_with_new_input(client):
    client.post("/reset", data={"input": "11"})
    client.post("/run", data={"max_steps": 1000})
    assert client.get("/api/run").get_json()["output"] == "100"


def test_edit_transition_table_bad_then_good(client):
    bad = client.post("/machine", data={
        "name": "Bad", "start_state": "q0", "input": "0",
        "state": ["q0", "q0"], "read": ["0", "0"], "write": ["0", "1"],
        "move": ["R", "R"], "next_state": ["q0", "q0"],
    })
    assert bad.status_code == 302
    assert client.get("/api/machine").get_json()["name"] != "Bad"

    good = client.post("/machine", data={
        "name": "Identity", "start_state": "q0", "input": "010",
        "state": ["q0", "q0", "q0"], "read": ["0", "1", "_"],
        "write": ["0", "1", "_"], "move": ["R", "R", "S"],
        "next_state": ["q0", "q0", "accept"],
    })
    assert good.status_code == 302
    assert client.get("/api/machine").get_json()["name"] == "Identity"
    client.post("/run", data={"max_steps": 100})
    assert client.get("/api/run").get_json()["output"] == "010"
