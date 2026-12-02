from agents.base_agent import BaseAgent, Action, distance
from decision.planner import extraction_values


class Extractor(BaseAgent):
    role = 'extractor'

    def decide(self):
        if self.pos == self.base and sum(self.cargo.values()):
            return Action('unload')
        safety = self.safety()
        if safety:
            return safety
        if sum(self.cargo.values()) >= self.capacity:
            return self.move_to(self.base, known_only=True)
        candidates = [p for p,b in self.beliefs.values.items() if max(b[1:]) >= self.threshold
                      and p not in self.beliefs.depleted and self.known.get(p) is not False]
        if self.coordination:
            assignment=self.contract.assignment
            candidates=[p for p in candidates if assignment and p==assignment[0]]
        # Temporary heuristic: keep an existing objective, otherwise choose nearest.
        candidates.sort(key=lambda p: (p != self.target, distance(self.pos,p)-2*self.beacons.get(p,0),p))
        for p in candidates:
            if p == self.pos:
                self.target = p
                if self.policy in ('mdp','pomdp'):
                    b=self.beliefs.at(p)
                    if self.policy=='mdp': b=tuple(float(i==max(range(3),key=lambda j:b[j])) for i in range(3))
                    self.plan_values=extraction_values(b,self.gamma,sum(self.cargo.values()),self.capacity,len(self.path(self.base,known_only=True) or []),self.horizon)
                    if max(self.plan_values,key=self.plan_values.get)=='return' and sum(self.cargo.values()):
                        return self.move_to(self.base,known_only=True)
                return Action('drill', p)
            if self.path(p):
                return self.move_to(p)
        if sum(self.cargo.values()) and self.pos != self.base:
            return self.move_to(self.base, known_only=True)
        self.target = None
        return Action('wait')
