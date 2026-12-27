import json,os,glob,csv,collections,numpy as np
from concurrent.futures import ThreadPoolExecutor
R=os.path.expanduser('~/audit/copy/'); f=[p for b in('confirmatory','no_gain','ablation','oracle_probes') for p in glob.glob(R+f'09_Raw_Experimental_Results/{b}/*.emulator.json')]
E=[json.load(open(p)) for p in f]; p99=[e['egress_late_us']['p99'] for e in E]; print(len(E),'>1ms',sum(v>1000 for v in p99),'worst',max(p99),E[0]['egress_late_us'].keys(),'max packet',max(e['egress_late_us']['max'] for e in E))
S=[r for r in csv.DictReader(open(R+'10_Statistical_Analysis/simulated_map/map_simulated.csv')) if r['local']=='local']
full={d:max(float(r['bytes_B3']) for r in S if r['dataset']==d and r['deadline']=='all' and r['loss']=='0') for d in('wisdm','speech')}
G=collections.defaultdict(list)
for r in S:
    if r['deadline']!='all': G[r['dataset'],round(full[r['dataset']]*8*float(r['load'])/1e6/float(r['rate']),2)].append(r)
for k in sorted(G): v=G[k]; print(k,len(v),'wins',sum(r['B6_vs_best_static_label']=='win' for r in v),'mean',round(np.mean([float(r['B6_vs_best_static']) for r in v]),2))
A=[r for r in S if r['deadline']=='all']
for d in('wisdm','speech'):
    q=[1-float(r['bytes_B6'])/float(r['bytes_'+r['best_offload']]) for r in A if r['dataset']==d and full[d]*8*float(r['load'])/1e6/float(r['rate'])<.5]; print(d,'saving under .5',min(q),max(q))
print('loads not emulated',sum(float(r['load'])!=25 for r in A)/len(A))
Z=[r for r in csv.DictReader(open(R+'10_Statistical_Analysis/simulated_map/sensitivity_simulated.csv')) if r['deadline']=='all']
for d,t in(('wisdm','0.05'),('wisdm','0.02'),('wisdm','0.13'),('speech','0.04'),('speech','0.02'),('speech','0.13'),('speech','0.19'),('speech','0.4')):
    print(d,t,[(r['condition'],round(float(r['B6_vs_best_static']),1),r['B6_vs_best_static_label'][:3],round(float(r['B5b_vs_best_static']),1)) for r in Z if r['dataset']==d and r['device_time_s']==t])
L=json.load(open(R+'10_Statistical_Analysis/simulated_map/latency_check.json')); print('median err',max(abs(r['simulated_ms'][0]/r['emulated_ms'][0]-1) for r in L if np.isfinite(r['emulated_ms'][0])))
print('1-.95^18',1-.95**18)
