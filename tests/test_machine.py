import pytest
from testmg import ADD_ONE, Simulation, validate_table
from testmg.machine import validate_input

@pytest.mark.parametrize("inp,expected", [("0","1"),("1","10"),("1011","1100"),("111","1000"),("100","101")])
def test_add_one(inp, expected):
    sim = Simulation(ADD_ONE, inp); sim.run()
    assert (sim.status, sim.tape_string()) == ("accept", expected)

def test_step_and_missing_transition_rejects():
    sim = Simulation(ADD_ONE, "1"); assert sim.step()["next_state"] == "q0"
    sim = Simulation(ADD_ONE, "2")  # no transition for '2'
    sim.step(); assert (sim.status, sim.halted) == ("reject", True)

def test_step_limit():
    sim = Simulation(validate_table([{"state":"q0","read":"0","write":"0","move":"S","next_state":"q0"}]), "0")
    sim.run(5); assert sim.status == "limit"

@pytest.mark.parametrize("rows", [
    [{"state":"q0","read":"0","write":"0","move":"X","next_state":"q0"}],  # bad move
    [{"state":"q0","read":"00","write":"0","move":"R","next_state":"q0"}], # multi-char
    [{"state":"q0","read":"0","write":"0","move":"R","next_state":"q0"},
     {"state":"q0","read":"0","write":"1","move":"R","next_state":"q0"}],  # duplicate
])
def test_validate_table_rejects(rows):
    with pytest.raises(ValueError): validate_table(rows)

def test_validate_input():
    assert validate_input(" 101 ") == "101"
    with pytest.raises(ValueError): validate_input("102")
    with pytest.raises(ValueError): validate_input("")
