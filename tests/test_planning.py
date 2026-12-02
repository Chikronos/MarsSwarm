from decision.planner import pomdp_values, value_iteration, extraction_values
from config import Config
from environment.world import World
from simulation.engine import Simulation
from environment.resources import ResourceType

def test_bellman():
    b=(.2,.7,.1)
    assert 'scan' not in pomdp_values(b,.8,.9,1)
    assert pomdp_values(b,.8,.99,5)['scan']>pomdp_values(b,.8,.5,5)['scan']
    assert max(value_iteration(.9)[1],key=value_iteration(.9)[1].get)=='report'
    assert max(value_iteration(.9)[0],key=value_iteration(.9)[0].get)=='leave'
    assert 'drill' in extraction_values((.05,.9,.05),.9,0,20,3)

def test_contract_and_open_system():
    s=Simulation(World(Config(dynamic_agents=True),42),policy='pomdp')
    while s.step(): pass
    assert s.joins==s.departures==1
    assert len(s.agents)==8 and s.contract_messages>0
    assert sum(a.contract.awards for a in s.agents)>0
    for k in ResourceType:
        assert s.initial[k.value]==s.world.resource_total(k)+sum(a.cargo[k.value] for a in s.agents)+s.processor.stock[k.value]+s.processor.processed[k.value]

def test_no_coordination():
    s=Simulation(World(Config(max_turns=80,coordination=False)),policy='pomdp')
    while s.step(): pass
    assert s.contract_messages==0 and not s.beacon_sources
