import pytest
from testmg import create_app

@pytest.fixture
def client():
    app = create_app(); app.config["TESTING"] = True
    with app.test_client() as c: yield c

def test_index_shows_default_machine(client):
    r = client.get("/"); assert r.status_code == 200
    assert b"1011" in r.data and b"q0" in r.data

def test_form_run(client):
    r = client.post("/", data={"action": "run", "input": "1011", "max_steps": "1000"})
    assert b"accept" in r.data and b"1100" in r.data

def test_api_step_and_table(client):
    assert client.post("/api/reset", json={"input": "1"}).get_json()["tape"] == "1"
    assert client.post("/api/step").get_json()["head"] == 1
    bad = client.post("/api/table", json={"transitions": [
        {"state": "q0", "read": "0", "write": "0", "move": "X", "next_state": "q0"}]})
    assert bad.status_code == 400
