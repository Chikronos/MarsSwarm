from agents.base_agent import BaseAgent, Action, distance


class Drone(BaseAgent):
    role = 'dron'
    flying = True

    def decide(self):
        safety = self.safety()
        if safety:
            return safety
        # Sweep unvisited sectors; atmospheric observations are collected every turn.
        sector = int(self.id.split('-')[-1])-1
        candidates = [(x,y) for y in range(self.height) for x in range(self.width)
                      if (x,y) not in self.visited]
        if candidates:
            candidates.sort(key=lambda p:(distance(self.pos,p)+3*(p[1]*2//self.height!=sector),p))
            return self.move_to(candidates[0])
        return Action('wait')
