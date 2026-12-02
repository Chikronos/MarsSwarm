"""Simulation authority: observes and applies actions, never chooses for agents."""
from collections import deque
import random
from time import perf_counter
from coordination.contract import ContractNet
from agents.base_agent import Perception, distance
from agents.explorer import Explorer
from agents.extractor import Extractor
from agents.drone import Drone
from agents.processor import Processor
from decision.belief import STATES, entropy
from environment.resources import ResourceType


class Simulation:
    def __init__(self, world, bayesian=True, policy=None):
        self.world = world
        self.policy = policy or ("bayes" if bayesian else "reactive")
        self.bayesian = self.policy != "reactive"
        self.rng = random.Random(world.seed+2)
        c = world.config
        available = c.width*c.height-c.obstacles-5
        prior = (1-(c.ice_deposits+c.mineral_deposits)/available,
                 c.ice_deposits/available, c.mineral_deposits/available)
        self.agents = [cls(f'{prefix}-{i+1}',world.base,c.width,c.height,prior)
                       for cls,prefix,n in ((Explorer,'R',3),(Extractor,'E',2),(Drone,'D',2)) for i in range(n)]
        self.prior=prior
        for a in self.agents: self.configure(a)
        self.processor = Processor(world.base)
        self.reward=0.
        self.discounted_reward=0.
        self.decision_time=0.
        self.decision_count=0
        self.contract_messages=0
        self.duplicate_drills=0
        self.joins=0
        self.departures=0
        self.log = deque(maxlen=100)
        self.scan_log = deque(maxlen=100)
        self.scanned = set()
        self.scanned_before=set()
        self.confirmed=set()
        self.beacon_sources={}
        self.relay_queue=[]
        self.relayed=0
        self.extracted = {'hielo':0,'mineral':0}
        self.initial = {k.value: world.resource_total(k) for k in ResourceType}
        self.false_drills = 0
        self.messages = 0
        self.scan_count = 0
        self.storm_turns = 0
        self.coverage = 0.

    def configure(self,a):
        c=self.world.config
        a.policy=self.policy; a.gamma=c.gamma; a.horizon=c.horizon
        a.sensor_accuracy=c.sensor_accuracy; a.storm_accuracy=c.storm_sensor_accuracy
        a.coordination=c.coordination; a.contract=ContractNet(a)

    def join(self):
        c=self.world.config
        a=Explorer(f'R-{4+self.joins}',self.world.base,c.width,c.height,self.prior)
        self.configure(a); self.agents.append(a); self.joins+=1
        self._note(f'{a.id} se incorpora')

    def withdraw(self):
        a=next((a for a in self.agents if a.active and isinstance(a,Explorer)),None)
        if a:
            a.active=False; self.departures+=1; self._note(f'{a.id} se retira')

    def perception(self, agent):
        w = self.world
        radius = 2 if agent.flying else 1
        positions = [(x,y) for x in range(max(0,agent.pos[0]-radius), min(w.config.width,agent.pos[0]+radius+1))
                     for y in range(max(0,agent.pos[1]-radius), min(w.config.height,agent.pos[1]+radius+1))
                     if distance((x,y),agent.pos)<=radius]
        return Perception({p:w.cells[p].walkable for p in positions},w.weather.storm_at(*agent.pos),
                          {p:(w.turn,w.weather.storm_at(*p)) for p in positions})

    def _note(self, message):
        self.log.appendleft(f'T{self.world.turn:03} {message}')

    def _scan(self, agent, outbox):
        w,p = self.world,agent.pos
        dep = w.deposits.get(p)
        true = dep.kind.value if dep else 'vacio'
        accuracy = w.config.storm_sensor_accuracy if w.weather.storm_at(*p) else w.config.sensor_accuracy
        z = self.rng.choices(STATES,[accuracy if state==true else (1-accuracy)/2 for state in STATES])[0]
        self.scan_count += 1
        agent.scans += 1
        agent.local_scans[p] = agent.local_scans.get(p,0)+1
        self.scanned.add(p)
        event = (agent.id,self.scan_count)
        before = agent.beliefs.at(p)
        if p not in self.scanned_before: self.scanned_before.add(p); self.tick_reward+=2
        self._observe(agent,p,z,accuracy,event)
        after = agent.beliefs.at(p)
        agent.last_observation = (p,z,accuracy,before,after)
        self.scan_log.appendleft((w.turn,agent.id,p,z,accuracy,before,after))
        outbox.append(('scan',agent.id,p,z,accuracy,event))
        if max(before[1:]) < agent.threshold <= max(after[1:]):
            if p not in self.confirmed:
                self.confirmed.add(p)
                self.tick_reward += 15 if true == STATES[after.index(max(after))] else -15
                if w.config.coordination:
                    self.beacon_sources[p]=1.
            self._note(f'{agent.id} confirma {p}: {STATES[after.index(max(after))]} ({max(after):.0%})')

    def _observe(self, agent,p,z,accuracy,event):
        if self.bayesian:
            agent.beliefs.observe(p,z,accuracy,event)
        elif p not in agent.beliefs.depleted and event not in agent.beliefs.seen:
            agent.beliefs.seen.add(event)
            agent.beliefs.counts[p] = agent.beliefs.counts.get(p,0)+1
            agent.beliefs.values[p] = tuple(float(s==z) for s in STATES)

    def _apply(self, agent, action, outbox):
        w = self.world
        kind,p = action.kind,action.target
        agent.last_action = kind
        if kind=='charge' and agent.pos==w.base:
            agent.battery = min(100.,agent.battery+25)
            agent.wear = max(0.,agent.wear-2)
            return
        costs = {'move':3 if agent.flying else 2,'scan':1,'drill':5,'unload':1,'wait':.2}
        if kind not in costs:
            return
        storm = w.weather.storm_at(*agent.pos)
        temp = w.cells[agent.pos].temperature
        cost = costs[kind]*(1.5 if storm and kind!='unload' else 1.)
        if kind in ('move','drill') and temp < -70:
            cost *= 1.1
        if agent.battery < cost:
            agent.energy_used += agent.battery
            agent.battery = 0.
            agent.active = False
            self.tick_reward-=100
            self._note(f'{agent.id} sin bateria')
            return
        agent.battery -= cost
        agent.energy_used += cost
        self.tick_reward-=.5*cost
        if kind in ('move','drill'):
            agent.wear += .12 + .3*w.cells[agent.pos].radiation + (.25 if storm else 0.)
            if agent.wear >= 100:
                agent.active = False
                self.tick_reward-=150
                self._note(f'{agent.id} averiado')
                return
        if kind=='move' and p in w.neighbors(agent.pos):
            if not agent.flying and not w.cells[p].walkable:
                agent.known[p] = False
                self.tick_reward-=10
            elif self.rng.random() < (.70 if storm else .95):
                agent.pos = p
                agent.visited.add(p)
                agent.known[p] = w.cells[p].walkable
        elif kind=='scan' and isinstance(agent,Explorer) and p==agent.pos:
            self._scan(agent,outbox)
        elif kind=='drill' and isinstance(agent,Extractor) and p==agent.pos:
            dep = w.deposits.get(p)
            if dep is None:
                self.false_drills += 1
                self.tick_reward-=15
                self._note(f'{agent.id} perforacion vacia {p}')
                outbox.append(('empty',agent.id,p))
                agent.beliefs.mark_empty(p)
            else:
                resource = dep.kind.value
                amount = w.extract(p,min(5,agent.capacity-sum(agent.cargo.values())))
                agent.cargo[resource] += amount
                self.extracted[resource] += amount
                self.tick_reward+=3*amount
                if p not in w.deposits:
                    outbox.append(('empty',agent.id,p))
                    agent.beliefs.mark_empty(p)
                    self._note(f'{agent.id} agota deposito {p}')
        elif kind=='unload' and isinstance(agent,Extractor) and agent.pos==w.base:
            self._note(f'{agent.id} entrega {sum(agent.cargo.values())} u.')
            self.tick_reward+=5*sum(agent.cargo.values())
            self.processor.receive(agent.cargo)

    def step(self):
        if not self.world.step():
            return False
        self.storm_turns += bool(self.world.weather.storms)
        self.coverage += self.world.storm_coverage()
        self.tick_reward=0.
        for p in list(self.beacon_sources):
            self.beacon_sources[p]*=.95
            if self.beacon_sources[p]<.02: self.beacon_sources.pop(p)
        if self.world.config.coordination:
            for q,cell in self.world.cells.items(): cell.beacon=0.
            for p,v in self.beacon_sources.items():
                for dx in range(-3,4):
                    for dy in range(-3,4):
                        q=(p[0]+dx,p[1]+dy); d=abs(dx)+abs(dy)
                        if d<=3 and q in self.world.cells: self.world.cells[q].beacon=max(self.world.cells[q].beacon,v*(1-d/4))
        if self.world.config.dynamic_agents:
            if self.world.turn==100: self.join()
            if self.world.turn==250: self.withdraw()
        members=[(a.id,a.role) for a in self.agents if a.active]
        actions = []
        outbox = []
        # Geological events travel through one active drone when available.
        # The event ID is preserved, so relaying cannot multiply evidence.
        for msg in self.relay_queue:
            outbox.append(msg)
            self.relayed+=1
        self.relay_queue.clear()
        for agent in self.agents:
            if agent.active:
                observation = self.perception(agent)
                agent.perceive(observation)
                if agent.flying:
                    outbox.append(('weather',agent.id,observation.weather,observation.terrain))
                if self.world.config.coordination:
                    agent.beacons={p:self.world.cells[p].beacon for p in observation.terrain}
                    outbox.extend(agent.contract.tick(self.world.turn,members))
                start=perf_counter()
                actions.append((agent,agent.decide()))
                self.decision_time+=perf_counter()-start; self.decision_count+=1
        drills=[action.target for agent,action in actions if action.kind=='drill']
        self.duplicate_drills+=len(drills)-len(set(drills))
        for agent,action in actions:
            self._apply(agent,action,outbox)
        # Reliable broadcast at end of tick, with per-agent negotiation state.
        # Raw observation IDs avoid multiplying the same evidence twice.
        for message in outbox:
            kind,sender,*payload = message
            if kind=='scan':
                drones=[a for a in self.agents if a.active and a.flying]
                if drones:
                    relay=min(drones,key=lambda a:(distance(a.pos,payload[0]),a.id))
                    self._observe(relay,*payload)
                    self.messages+=1
                    self.relay_queue.append(('relay',relay.id,*payload))
                    continue
            if kind=='relay': kind='scan' 
            for agent in self.agents:
                if not agent.active or agent.id==sender:
                    continue
                if kind=='scan':
                    self._observe(agent,*payload)
                elif kind=='empty':
                    self.beacon_sources.pop(payload[0],None)
                    agent.beliefs.mark_empty(payload[0])
                elif kind=='contract':
                    agent.contract.inbox.append((sender,*payload)); self.contract_messages+=1
                elif kind=='weather':
                    agent.weather.update(payload[0])
                    agent.known.update(payload[1])
                self.messages += 1
        processed = self.processor.decide()
        self.world.temperature += .02*processed['mineral']
        self.world.pressure += .002*processed['hielo']
        self.tick_reward+=8*sum(processed.values())
        self.reward+=self.tick_reward
        self.discounted_reward+=self.world.config.gamma**(self.world.turn-1)*self.tick_reward
        return True

    @property
    def progress(self):
        r_t = min(1,max(0,(self.world.temperature-self.world.config.base_temperature)/(.02*self.world.config.target_mineral)))
        r_p = min(1,max(0,(self.world.pressure-self.world.config.base_pressure)/(.002*self.world.config.target_ice)))
        return 50*(r_t+r_p)

    def summary(self):
        w = self.world
        # Average over scan locations only; prior/unobserved entropy not included.
        rovers = [a for a in self.agents if isinstance(a,Explorer)]
        return {'seed':w.seed,'turns':w.turn,'policy':self.policy,'gamma':w.config.gamma,'coordination':w.config.coordination,
                'reward':round(self.reward,3),'discounted_reward':round(self.discounted_reward,3),
                'relayed_scans':self.relayed,'contract_messages':self.contract_messages,'duplicate_drills':self.duplicate_drills,
                'joins':self.joins,'departures':self.departures,'awards':sum(a.contract.awards for a in self.agents),
                'scans':self.scan_count,'cells_scanned':len(self.scanned),
                'coverage_pct':round(100*len(self.scanned)/len(w.cells),2),
                'extracted':self.extracted,'processed':self.processor.processed,
                'remaining':{k.value:w.resource_total(k) for k in ResourceType},
                'false_drills':self.false_drills,'messages_delivered':self.messages,
                'energy_used':round(sum(a.energy_used for a in self.agents),2),
                'mean_entropy_scanned_bits':round(sum(a.beliefs.mean_entropy(self.scanned) for a in rovers)/len(rovers),5),
                'active_robots':sum(a.active for a in self.agents),
                'temperature':round(w.temperature,3),'pressure':round(w.pressure,3),
                'terraforming_pct':round(self.progress,3),'turns_with_storms':self.storm_turns,
                'mean_storm_coverage_pct':round(100*self.coverage/max(1,w.turn),2)}
