from dataclasses import replace
from config import Config
from environment.world import World
from environment.resources import ResourceType
from environment.terrain import Terrain
from environment.weather import Storm


def signature(w):
    return ([(p,c.terrain,c.temperature,c.radiation) for p,c in w.cells.items()],
            [(p,d.kind,d.amount) for p,d in w.deposits.items()],
            [(s.x,s.y,s.radius,s.remaining) for s in w.weather.storms])


def test_map_counts_and_connectivity():
    for seed in range(5):
        w=World(seed=seed)
        assert len(w.cells)==400
        assert sum(c.terrain is Terrain.OBSTACLE for c in w.cells.values())==40
        assert sum(c.terrain is Terrain.ROCKY for c in w.cells.values())==55
        assert len(w.reachable())==360
        assert all(p in w.reachable() for p in w.deposits)
        for kind in ResourceType:
            assert sum(d.kind is kind for d in w.deposits.values())==8
        assert w.base not in w.deposits
        assert all(40<=d.amount<=100 for d in w.deposits.values())


def test_reproducibility():
    a,b=World(seed=42),World(seed=42)
    for _ in range(25): a.step(); b.step()
    assert signature(a)==signature(b)
    assert signature(a)!=signature(World(seed=43))


def test_extraction_conserves_resources():
    w=World()
    p,d=next(iter(w.deposits.items()))
    kind,amount=d.kind,d.amount
    total=w.resource_total(kind)
    assert w.extract(p,amount+10)==amount
    assert w.extract(p,1)==0
    assert p not in w.deposits
    assert w.resource_total(kind)==total-amount


def test_weather_lifecycle_and_turn_limit():
    cfg=replace(Config(),storm_spawn_probability=0,max_turns=2)
    w=World(cfg)
    w.weather.storms=[Storm(0,0,2,1)]
    assert w.weather.storm_at(0,0)
    assert w.step() and not w.weather.storms
    assert w.step() and w.finished
    assert not w.step() and w.turn==2


def test_dynamic_storms_and_radiation_bounds():
    w=World(replace(Config(),storm_spawn_probability=1))
    for _ in range(35):
        w.step()
        assert 0<len(w.weather.storms)<=w.config.max_storms
        assert 0<=w.storm_coverage()<=1
        assert all(w.in_bounds((s.x,s.y)) for s in w.weather.storms)
        assert all(0<=c.radiation<=1 for c in w.cells.values())
