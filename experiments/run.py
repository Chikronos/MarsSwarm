"""Reproducible paired seed experiments. python -m experiments.run --episodes 10 --workers 4"""
import argparse,csv,json,statistics
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
from config import Config
from environment.world import World
from simulation.engine import Simulation
SCENARIOS=[('reactive','reactive',{}),('mdp','mdp',{}),('bayes','bayes',{}),('pomdp','pomdp',{}),('gamma_05','pomdp',{'gamma':.5}),('gamma_099','pomdp',{'gamma':.99}),('sensor_60','pomdp',{'sensor_accuracy':.6,'storm_sensor_accuracy':.4}),('sensor_95','pomdp',{'sensor_accuracy':.95,'storm_sensor_accuracy':.75}),('storm_25','pomdp',{'storm_spawn_probability':.25}),('no_coord','pomdp',{'coordination':False}),('dynamic','pomdp',{'dynamic_agents':True})]
METRICS=['reward','discounted_reward','processed_total','false_drills','energy_used','terraforming_pct','coverage_pct','mean_entropy_scanned_bits','active_robots','duplicate_drills','awards','decision_ms','contract_messages']
def run(job):
    name,policy,opts,seed,turns=job
    s=Simulation(World(replace(Config(max_turns=turns),**opts),seed),policy=policy)
    while s.step(): pass
    row=s.summary(); row['scenario']=name; row['processed_total']=sum(row['processed'].values()); row['extracted_total']=sum(row['extracted'].values()); row['decision_ms']=round(1000*s.decision_time/max(1,s.decision_count),5)
    return {k:v for k,v in row.items() if not isinstance(v,dict)} | {'processed_ice':row['processed']['hielo'],'processed_mineral':row['processed']['mineral']}
def main():
    p=argparse.ArgumentParser(); p.add_argument('--episodes',type=int,default=30); p.add_argument('--workers',type=int,default=4); p.add_argument('--turns',type=int,default=500); p.add_argument('--out',default='results'); args=p.parse_args()
    jobs=[(name,policy,opts,seed,args.turns) for name,policy,opts in SCENARIOS for seed in range(42,42+args.episodes)]
    out=Path(args.out); out.mkdir(exist_ok=True,parents=True)
    with ProcessPoolExecutor(max_workers=args.workers) as pool, (out/'episodes.csv').open('w',newline='',encoding='utf-8') as f:
        writer=None; rows=[]
        for row in pool.map(run,jobs,chunksize=1):
            if writer is None: writer=csv.DictWriter(f,fieldnames=list(row)); writer.writeheader()
            writer.writerow(row); f.flush(); rows.append(row)
            if len(rows)%args.episodes==0: print(f'{row["scenario"]}: {len(rows)}/{len(jobs)}',flush=True)
    summary={}
    for name,_,_ in SCENARIOS:
        group=[r for r in rows if r['scenario']==name]
        summary[name]={m:{'mean':round(statistics.mean(r[m] for r in group),4),'sd':round(statistics.stdev(r[m] for r in group),4) if len(group)>1 else 0} for m in METRICS}
    (out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print('Finalizado',flush=True)
if __name__=='__main__': main()
