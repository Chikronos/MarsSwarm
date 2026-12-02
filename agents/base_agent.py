from collections import deque
from dataclasses import dataclass
from decision.belief import BeliefMap


def distance(a, b):
    return abs(a[0]-b[0])+abs(a[1]-b[1])


@dataclass(frozen=True)
class Perception:
    terrain: dict  # local cells only: position -> walkable
    storm: bool
    weather: dict  # local atmospheric observations, including drone reports


@dataclass(frozen=True)
class Action:
    kind: str
    target: tuple | None = None


class BaseAgent:
    role = 'base'
    flying = False

    def __init__(self, ident, base, width, height, prior, threshold=.85):
        self.id, self.base, self.pos = ident, base, base
        self.width, self.height = width, height
        self.battery, self.wear = 100., 0.
        self.energy_used = 0.
        self.active = True
        self.cargo = {'hielo': 0, 'mineral': 0}
        self.capacity = 20
        self.known = {base: True}
        self.visited = {base}
        self.weather = {}
        self.beliefs = BeliefMap(prior)
        self.threshold = threshold
        self.last_action = 'inicio'
        self.target = None
        self.returning = False
        self.scans = 0
        self.last_observation = None
        self.local_scans = {}
        self.policy = "bayes"
        self.gamma = .9
        self.horizon = 5
        self.sensor_accuracy = .8
        self.storm_accuracy = .6
        self.coordination = False
        self.beacons = {}
        self.plan_values = {}
        self.closed = set()

    def neighbors(self, p):
        for dx, dy in ((1,0),(0,1),(-1,0),(0,-1)):
            q = p[0]+dx, p[1]+dy
            if 0 <= q[0] < self.width and 0 <= q[1] < self.height:
                yield q

    def perceive(self, observation):
        self.known.update(observation.terrain)
        self.weather.update(observation.weather)
        self.storm = observation.storm

    def path(self, target, known_only=False):
        if target == self.pos:
            return []
        previous = {self.pos: None}
        queue = deque([self.pos])
        while queue:
            p = queue.popleft()
            for q in self.neighbors(p):
                if q in previous or (not self.flying and (self.known.get(q) is False or (known_only and q not in self.known))):
                    continue
                previous[q] = p
                if q == target:
                    result = [q]
                    while previous[result[-1]] != self.pos:
                        result.append(previous[result[-1]])
                    return result[::-1]
                queue.append(q)
        return None

    def move_to(self, target, known_only=False):
        self.target = target
        route = self.path(target, known_only)
        return Action('move', route[0]) if route else Action('wait')

    def safety(self):
        if self.pos == self.base:
            if self.battery < 99.99 and (self.returning or self.battery < 65):
                self.returning = True
                return Action('charge')
            self.returning = False
        route = self.path(self.base, known_only=True)
        cost = (4.5 if self.flying else 3.) * len(route or [])
        if self.pos != self.base and (self.returning or self.battery <= cost * 1.5 + 14):
            self.returning = True
            return self.move_to(self.base, known_only=True)
        return None

    def decide(self):
        raise NotImplementedError
