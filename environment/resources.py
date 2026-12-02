from dataclasses import dataclass
from enum import Enum


class ResourceType(Enum):
    ICE = 'hielo'
    MINERAL = 'mineral'


@dataclass
class Deposit:
    kind: ResourceType
    amount: int

    def extract(self, requested: int) -> int:
        if requested < 0:
            raise ValueError('La cantidad solicitada no puede ser negativa')
        actual = min(self.amount, requested)
        self.amount -= actual
        return actual
