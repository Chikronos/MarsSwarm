"""Finite-horizon local POMDP and fully observed MDP baseline.
Hidden state: resource class at current cell. Scan preserves state; leave/report terminate.
Safety, navigation and task allocation are separate layers, not globally optimal planning.
"""
from functools import lru_cache
from decision.belief import STATES, likelihood, update, entropy

ACTIONS = ('leave', 'report', 'scan')

@lru_cache(maxsize=100000)
def pomdp_values(b, accuracy, gamma, horizon):
    # Report the most probable resource class; incorrect reports are costly.
    report = 15*max(b[1:])-15*(1-max(b[1:]))
    vals = {'leave': 0., 'report': report if max(b[1:]) >= .85 else -30.}
    if horizon > 1:
        future = info = 0.
        for z in STATES:
            pz = sum(p*likelihood(s,z,accuracy) for p,s in zip(b,STATES))
            if pz <= 0: continue
            post = update(b,z,accuracy)
            info += pz*entropy(post)
            future += pz*max(pomdp_values(post,accuracy,gamma,horizon-1).values())
        vals['scan'] = -.5 + 2*(entropy(b)-info) + gamma*future
    return vals

@lru_cache(maxsize=32)
def value_iteration(gamma, tolerance=1e-9):
    """Fully observed three-state model plus terminal. Scan is a self-loop."""
    v = [0.]*3
    for _ in range(10000):
        q = [{'leave':0., 'report':15. if i else -15., 'scan':-.5+gamma*v[i]} for i in range(3)]
        new = [max(row.values()) for row in q]
        if max(abs(a-b) for a,b in zip(v,new)) < tolerance:
            return q
        v = new
    raise RuntimeError('Value iteration did not converge')


def scan_decision(b, policy, accuracy, gamma, horizon):
    if policy == 'pomdp':
        values = pomdp_values(tuple(b),accuracy,gamma,horizon)
    elif policy == 'mdp':
        values = value_iteration(gamma)[max(range(3),key=lambda i:b[i])]
    else:
        raise ValueError(policy)
    return max(values,key=values.get), values


def extraction_values(b, gamma, cargo, capacity, distance_home, horizon=5):
    """Local belief rollout: drill now vs return. Resource presence stays fixed
    for the short horizon, a successful drill reveals presence; load is bounded.
    Return terminal value discounts delivery by estimated travel steps.
    """
    p = sum(b[1:])
    @lru_cache(None)
    def solve(prob, load, h):
        ret = 5*load*gamma**(distance_home+1)-distance_home
        if h<=0 or load>=capacity: return {'return':ret}
        n=min(5,capacity-load)
        yes=3*n+gamma*max(solve(1.,load+n,h-1).values())
        no=-15+gamma*max(solve(0.,load,h-1).values()) if prob<1 else 0
        drill=prob*yes+(1-prob)*no-2.5
        return {'return':ret,'drill':drill}
    return solve(p,cargo,horizon)
