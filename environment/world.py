from collections import deque
import random
from config import Config
from environment.terrain import Cell, Terrain
from environment.resources import Deposit, ResourceType
from environment.weather import Weather

Position = tuple[int, int]
DIRECTIONS = ((1,0),(-1,0),(0,1),(0,-1))


class World:
    """Estado real. Los agentes futuros deberán acceder a observaciones, no a toda la grilla."""
    def __init__(self, config: Config | None = None, seed: int = 42):
        self.config = config or Config()
        self.seed = seed
        self.rng = random.Random(seed)
        self.weather = Weather(self.config, random.Random(seed + 1))
        self.turn = 0
        self.base = (self.config.width//2, self.config.height//2)
        self.temperature = self.config.base_temperature
        self.pressure = self.config.base_pressure
        self.cells = {p: Cell(radiation=self.rng.uniform(0.1, 0.7),
                        temperature=self.temperature+self.rng.uniform(-8,8))
                      for p in self.positions()}
        self.deposits: dict[Position, Deposit] = {}
        self._generate()

    def positions(self):
        for y in range(self.config.height):
            for x in range(self.config.width):
                yield x,y

    def in_bounds(self, p: Position) -> bool:
        return 0 <= p[0] < self.config.width and 0 <= p[1] < self.config.height

    def neighbors(self, p: Position):
        for dx,dy in DIRECTIONS:
            q = p[0]+dx, p[1]+dy
            if self.in_bounds(q):
                yield q

    def reachable(self, start: Position | None = None) -> set[Position]:
        start = self.base if start is None else start
        if not self.in_bounds(start) or not self.cells[start].walkable:
            return set()
        seen, queue = {start}, deque([start])
        while queue:
            for q in self.neighbors(queue.popleft()):
                if q not in seen and self.cells[q].walkable:
                    seen.add(q)
                    queue.append(q)
        return seen

    def _generate(self):
        c = self.config
        # La base y sus cuatro vecinos quedan libres para recarga y acceso.
        reserved = {self.base, *self.neighbors(self.base)}
        candidates = [p for p in self.cells if p not in reserved]
        self.rng.shuffle(candidates)
        placed = 0
        # Evita islas de terreno inaccesibles desde la base.
        for p in candidates:
            if placed == c.obstacles:
                break
            self.cells[p].terrain = Terrain.OBSTACLE
            if len(self.reachable()) != len(self.cells) - placed - 1:
                self.cells[p].terrain = Terrain.NORMAL
                continue
            placed += 1
        if placed != c.obstacles:
            raise ValueError('No fue posible generar los obstáculos manteniendo conectividad')
        available = [p for p in candidates if self.cells[p].walkable]
        for p in self.rng.sample(available, c.rocky):
            self.cells[p].terrain = Terrain.ROCKY
        deposit_cells = self.rng.sample(available, c.ice_deposits+c.mineral_deposits)
        for i,p in enumerate(deposit_cells):
            kind = ResourceType.ICE if i < c.ice_deposits else ResourceType.MINERAL
            self.deposits[p] = Deposit(kind, self.rng.randint(c.min_resource,c.max_resource))

    @property
    def finished(self):
        return self.turn >= self.config.max_turns

    def step(self) -> bool:
        if self.finished:
            return False
        self.turn += 1
        self.weather.update()
        for p, cell in self.cells.items():
            storm = self.weather.storm_at(*p)
            cell.temperature = self.temperature + self.rng.uniform(-8,8) - (5 if storm else 0)
            cell.radiation = min(1.0,max(0.0,cell.radiation+self.rng.uniform(-0.025,0.025)))
            cell.beacon *= 0.95
        return True

    def extract(self, p: Position, amount: int) -> int:
        if amount < 0:
            raise ValueError('Cantidad negativa')
        deposit = self.deposits.get(p)
        if deposit is None:
            return 0
        actual = deposit.extract(amount)
        if deposit.amount == 0:
            del self.deposits[p]
            self.cells[p].beacon = 0
        return actual

    def resource_total(self, kind: ResourceType) -> int:
        return sum(d.amount for d in self.deposits.values() if d.kind is kind)

    def storm_coverage(self) -> float:
        return sum(self.weather.storm_at(*p) for p in self.cells)/len(self.cells)
