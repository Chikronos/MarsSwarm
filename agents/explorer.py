from agents.base_agent import BaseAgent, Action, distance
from decision.planner import scan_decision


class Explorer(BaseAgent):
    role = 'explorador'

    def decide(self):
        safety = self.safety()
        if safety:
            return safety
        # Scan current cell repeatedly only if its resource hypothesis is plausible.
        p = self.pos
        b = self.beliefs.at(p)
        n = self.beliefs.counts.get(p, 0)
        repeat = n < 6 and .12 <= max(b[1:]) < self.threshold
        if self.policy in ('mdp','pomdp') and p in self.closed: repeat = False
        if self.policy in ('mdp','pomdp') and n and n < 6 and p not in self.closed:
            action,self.plan_values = scan_decision(b,self.policy,self.storm_accuracy if self.storm else self.sensor_accuracy,self.gamma,self.horizon)
            repeat = action == 'scan'
            if not repeat: self.closed.add(p)
        if p != self.base and p not in self.beliefs.depleted and (n == 0 or repeat):
            self.target = p
            return Action('scan', p)
        # Prefer unexplored cells, with a deterministic sector preference per rover.
        candidates = [(x,y) for y in range(self.height) for x in range(self.width)
                      if (x,y) != self.base and self.known.get((x,y)) is not False
                      and self.beliefs.counts.get((x,y),0) == 0 and (x,y) not in self.beliefs.depleted]
        sector = int(self.id.split('-')[-1]) - 1
        candidates.sort(key=lambda q: (distance(p,q) + 2*self.beacons.get(q,0) + 3*(min(2, q[0]*3//self.width)!=sector), q[1],q[0]))
        for q in candidates:
            if self.path(q):
                return self.move_to(q)
        return Action('wait')
