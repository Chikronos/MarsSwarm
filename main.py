import argparse
import json
from config import Config
from environment.world import World
from simulation.engine import Simulation


def main():
    parser = argparse.ArgumentParser(description='MarsSwarm v1.0 - planificacion y coordinacion')
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--headless', action='store_true')
    parser.add_argument('--turns',type=int,default=500)
    parser.add_argument('--policy',choices=('bayes','reactive','mdp','pomdp'),default='pomdp')
    parser.add_argument('--accuracy',type=float,default=.8)
    parser.add_argument('--storm-accuracy',type=float,default=.6)
    parser.add_argument('--gamma',type=float,default=.9)
    parser.add_argument('--horizon',type=int,default=5)
    parser.add_argument('--storm-probability',type=float,default=.12)
    parser.add_argument('--no-coordination',action='store_true')
    parser.add_argument('--dynamic-agents',action='store_true')
    args=parser.parse_args()
    if args.turns<1 or not 0<=args.accuracy<=1 or not 0<=args.storm_accuracy<=1:
        parser.error('Turnos positivos y fiabilidades entre 0 y 1')
    world=World(Config(max_turns=args.turns,sensor_accuracy=args.accuracy,storm_sensor_accuracy=args.storm_accuracy,gamma=args.gamma,horizon=args.horizon,storm_spawn_probability=args.storm_probability,coordination=not args.no_coordination,dynamic_agents=args.dynamic_agents),args.seed)
    sim=Simulation(world,policy=args.policy)
    if args.headless:
        while sim.step():
            pass
        print(json.dumps(sim.summary(),indent=2))
    else:
        try:
            from simulation.renderer import run
        except ModuleNotFoundError as exc:
            if exc.name=='pygame':
                parser.exit(1,'Instala Pygame: python -m pip install -r requirements.txt\n')
            raise
        run(sim)


if __name__=='__main__':
    main()
