class Processor:
    role = 'procesador'
    id = 'P-1'

    def __init__(self, pos):
        self.pos = pos
        self.stock = {'hielo': 0, 'mineral': 0}
        self.processed = {'hielo': 0, 'mineral': 0}
        self.last_action = 'espera'
        self.active = True

    def receive(self, cargo):
        for k,v in cargo.items():
            self.stock[k] += v
            cargo[k] = 0

    def decide(self):
        # Fixed-rate utility policy: process up to 8 units/turn, both resources.
        result = {k:min(4,v) for k,v in self.stock.items()}
        for k,v in result.items():
            self.stock[k] -= v
            self.processed[k] += v
        self.last_action = 'procesar' if any(result.values()) else 'espera'
        return result
