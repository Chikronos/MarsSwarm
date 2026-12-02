"""Each robot owns its own Contract Net state; the simulator only transports messages.
One deterministic manager per cell based on the publicly advertised active rover IDs.
Reliable broadcast, one-turn delay, bid window and leases; not a full FIPA stack.
"""
from agents.base_agent import distance

class ContractNet:
    def __init__(self, agent):
        self.agent=agent
        self.rounds={}
        self.leases={}
        self.offers={}
        self.assignment=None
        self.inbox=[]
        self.awards=0

    def tick(self, turn, members):
        a=self.agent; output=[]
        def send(kind,*args): output.append(('contract',a.id,kind,*args))
        active={ident for ident,role in members}
        rovers=sorted(ident for ident,role in members if role=='explorador')
        def owner(p): return rovers[(p[0]+p[1]*a.width)%len(rovers)] if rovers else None
        for sender,kind,*args in self.inbox:
            if kind=='cfp' and a.role=='extractor' and self.assignment is None:
                p,deadline=args
                if sender==owner(p) and p not in a.beliefs.depleted and turn<=deadline and not a.returning:
                    route=a.path(p); home=distance(p,a.base)
                    if route is not None and a.battery>3*(len(route)+home)+12:
                        cost=2*len(route)+.5*(2*(len(route)+home)+5)+10*int(a.weather.get(p,(0,False))[1])+5*sum(a.cargo.values())/a.capacity-2*a.beacons.get(p,0)
                        send('bid',sender,p,cost)
            elif kind=='bid' and a.role=='explorador':
                manager,p,cost=args
                if manager==a.id and p in self.rounds:
                    self.rounds[p][1][sender]=cost
            elif kind=='award' and a.role=='extractor':
                p,winner,expires=args
                if winner==a.id and self.assignment is None and sender==owner(p) and p not in a.beliefs.depleted:
                    self.assignment=(p,sender,expires); self.awards+=1; send('ack',sender,p)
                elif winner==a.id: send('release',sender,p)
            elif kind=='release' and a.role=='explorador':
                manager,p=args
                if manager==a.id and self.leases.get(p,(None,0))[0]==sender: self.leases.pop(p,None)
        self.inbox.clear()
        if a.role=='extractor' and self.assignment:
            p,manager,expires=self.assignment
            if turn>=expires or manager not in active or owner(p)!=manager or p in a.beliefs.depleted:
                send('release',manager,p); self.assignment=None
        if a.role=='explorador':
            for p,(winner,expires) in list(self.leases.items()):
                if winner not in active or turn>=expires or p in a.beliefs.depleted or owner(p)!=a.id: self.leases.pop(p,None)
            for p,(deadline,bids) in list(self.rounds.items()):
                if owner(p)!=a.id or p in a.beliefs.depleted:
                    self.rounds.pop(p); continue
                if turn>=deadline:
                    valid=[(cost,i) for i,cost in bids.items() if i in active]
                    if valid:
                        _,winner=min(valid); expires=turn+60
                        self.leases[p]=(winner,expires); send('award',p,winner,expires)
                    self.rounds.pop(p)
            candidates=[p for p,b in a.beliefs.values.items() if max(b[1:])>=a.threshold and p not in a.beliefs.depleted and owner(p)==a.id and p not in self.rounds and p not in self.leases and turn>=self.offers.get(p,0)]
            if candidates:
                p=min(candidates,key=lambda p:(distance(p,a.base),p)); self.rounds[p]=[turn+3,{}]; self.offers[p]=turn+10; send('cfp',p,turn+3)
        return output
