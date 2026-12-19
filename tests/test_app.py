import pytest

from testmg.app import create_app


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def test_index_shows_default_table(client):
    assert b"add one" in client.get("/").data


def test_reset_step_run(client):
    client.post("/reset", data={"input": "1011"})
    assert b"running" in client.get("/").data
    client.post("/step")
    assert b"q0" in client.get("/").data
    client.post("/run", data={"step_limit": 1000})
    body = client.get("/").data
    assert b"accept" in body and b"1100" in body


def test_invalid_table_kept_and_reported(client):
    client.post("/reset", data={"input": "1"})
    resp = client.post("/apply_table", data={
        "input": "1", "state_0": "q0", "read_0": "0", "write_0": "0", "move_0": "X", "next_0": "q0",
    })
    assert resp.status_code == 302
    body = client.get("/").data
    assert b"move must be one of" in body
    # previous (add-one) machine still present
    assert b"q1" in body
