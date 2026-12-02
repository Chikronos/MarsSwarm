from config import Config
from environment.world import World
from environment.resources import ResourceType
from simulation.engine import Simulation
from agents.explorer import Explorer
from agents.extractor import Extractor
from agents.drone import Drone


def test_fleet_and_partial_observation():
    sim=Simulation(World())
    assert len(sim.agents)==7
    assert sum(isinstance(a,Explorer) for a in sim.agents)==3
    assert sum(isinstance(a,Extractor) for a in sim.agents)==2
    assert sum(isinstance(a,Drone) for a in sim.agents)==2
    assert len(sim.perception(sim.agents[0]).terrain)==5
    assert not hasattr(sim.agents[0],'world')


def test_full_episode_conservation_and_belief_normalization():
    sim=Simulation(World(seed=42))
    while sim.step(): pass
    assert sim.scan_count>0 and sum(sim.processor.processed.values())>0
    assert sim.world.turn==500
    for kind in ResourceType:
        k=kind.value
        assert sim.initial[k]==sim.world.resource_total(kind)+sum(a.cargo[k] for a in sim.agents)+sim.processor.stock[k]+sim.processor.processed[k]
    for a in sim.agents:
        assert 0<=a.battery<=100 and sum(a.cargo.values())<=a.capacity
        assert all(abs(sum(b)-1)<1e-9 and min(b)>=0 for b in a.beliefs.values.values())
        assert sim.world.in_bounds(a.pos)
        if not a.flying: assert sim.world.cells[a.pos].walkable
    assert 0<=sim.progress<=100


def test_seed_reproducibility():
    sims=[Simulation(World(Config(max_turns=100),seed=7)) for _ in range(2)]
    for sim in sims:
        while sim.step(): pass
    assert sims[0].summary()==sims[1].summary()


def test_environment_independent_of_policy():
    sims=[Simulation(World(Config(max_turns=80),seed=7),bayes) for bayes in (True,False)]
    for sim in sims:
        while sim.step(): pass
    assert sims[0].storm_turns==sims[1].storm_turns
    assert sims[0].coverage==sims[1].coverage
