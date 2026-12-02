from dataclasses import dataclass
from enum import Enum


class Terrain(Enum):
    NORMAL = 'normal'
    ROCKY = 'rocoso'
    OBSTACLE = 'obstaculo'


@dataclass
class Cell:
    terrain: Terrain = Terrain.NORMAL
    radiation: float = 0.0
    temperature: float = -63.0
    beacon: float = 0.0

    @property
    def walkable(self):
        return self.terrain is not Terrain.OBSTACLE
