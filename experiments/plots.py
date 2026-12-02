"""Regenerar figuras del paper a partir del resumen experimental."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

def main():
    d=json.loads(Path('results/summary.json').read_text()); out=Path('docs/figures'); out.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'font.family':'DejaVu Sans','figure.dpi':160})
    def bars(keys,names,metric,ylabel,name):
        fig,ax=plt.subplots(figsize=(5.9,3.05)); x=range(len(keys)); m=[d[k][metric]['mean'] for k in keys]; sd=[d[k][metric]['sd'] for k in keys]
        ax.bar(x,m,yerr=sd,capsize=4,color=['#88543c','#607a8f','#c49b59','#268479'][:len(keys)],alpha=.94)
        ax.set_xticks(list(x),names); ax.set_ylabel(ylabel); ax.grid(axis='y',alpha=.22); ax.set_axisbelow(True); ax.set_ylim(bottom=0)
        fig.tight_layout(); fig.savefig(out/f'{name}.png',dpi=220,bbox_inches='tight'); plt.close(fig)
    keys=['reactive','mdp','bayes','pomdp']; names=['Reactiva','MDP','Bayes','POMDP']
    bars(keys,names,'processed_total','Unidades procesadas','policy_resources')
    bars(keys,names,'false_drills','Perforaciones vacías','policy_false')
    bars(['gamma_05','pomdp','gamma_099'],['0.5','0.9','0.99'],'processed_total','Unidades procesadas','gamma')
    bars(['sensor_60','pomdp','sensor_95'],['60 %','80 %','95 %'],'processed_total','Unidades procesadas','sensor')
    bars(['pomdp','no_coord'],['Con CNP + balizas','Sin CNP + balizas'],'duplicate_drills','Perforaciones simultáneas duplicadas','coordination')
if __name__=='__main__': main()
