from dataclasses import dataclass
import random
from config import Config


@dataclass
class Storm:
    x: int
    y: int
    radius: int
    remaining: int

    def covers(self, x: int, y: int) -> bool:
        return abs(self.x-x) + abs(self.y-y) <= self.radius


class Weather:
    def __init__(self, config: Config, rng: random.Random):
        self.config = config
        self.rng = rng
        self.storms: list[Storm] = []

    def update(self):
        c, rng = self.config, self.rng
        for storm in self.storms:
            storm.remaining -= 1
            if storm.remaining > 0 and rng.random() < c.storm_move_probability:
                dx, dy = rng.choice([(1,0),(-1,0),(0,1),(0,-1)])
                storm.x = min(c.width-1, max(0, storm.x+dx))
                storm.y = min(c.height-1, max(0, storm.y+dy))
        self.storms = [s for s in self.storms if s.remaining > 0]
        if len(self.storms) < c.max_storms and rng.random() < c.storm_spawn_probability:
            self.storms.append(Storm(rng.randrange(c.width), rng.randrange(c.height),
                rng.randint(2, 4), rng.randint(c.storm_min_duration, c.storm_max_duration)))

    def storm_at(self, x: int, y: int) -> bool:
        return any(s.covers(x,y) for s in self.storms)
