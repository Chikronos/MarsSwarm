"""Discrete Bayesian filter for the geological state of each cell."""
from math import log2

STATES = ('vacio', 'hielo', 'mineral')


def likelihood(state, observation, accuracy):
    if state not in STATES or observation not in STATES or not 0 <= accuracy <= 1:
        raise ValueError('Observacion, estado o fiabilidad invalida')
    return accuracy if state == observation else (1 - accuracy) / 2


def update(prior, observation, accuracy):
    if len(prior) != 3 or any(p < 0 for p in prior) or abs(sum(prior)-1) > 1e-8:
        raise ValueError('Creencia invalida')
    weights = tuple(p * likelihood(s, observation, accuracy) for p, s in zip(prior, STATES))
    total = sum(weights)
    # An impossible observation under a degenerate model cannot be conditioned on.
    return tuple(w / total for w in weights) if total else tuple(prior)


def entropy(belief):
    return -sum(p * log2(p) for p in belief if p > 0)


class BeliefMap:
    def __init__(self, prior=(0.9, 0.05, 0.05)):
        self.prior = prior
        self.values = {}
        self.counts = {}
        self.seen = set()
        self.depleted = set()

    def at(self, pos):
        return self.values.get(pos, self.prior)

    def observe(self, pos, observation, accuracy, event_id):
        if event_id in self.seen or pos in self.depleted:
            return False
        self.seen.add(event_id)
        self.values[pos] = update(self.at(pos), observation, accuracy)
        self.counts[pos] = self.counts.get(pos, 0) + 1
        return True

    def mark_empty(self, pos):
        # Extraction makes a known deposit empty permanently in this environment.
        self.depleted.add(pos)
        self.values[pos] = (1., 0., 0.)

    def mean_entropy(self, positions):
        positions = list(positions)
        return sum(entropy(self.at(p)) for p in positions)/len(positions) if positions else 0.
