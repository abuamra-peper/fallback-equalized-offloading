"""Integrity of the follow-up runs: planned = present, validity recomputed, parameters as planned and as tuned, same requests and network as the frozen runs of the cell, logged answers equal to the direct model run.
follow_up_integrity.py CODE_DIR PROJECT_DIR TEST_DATA"""
import sys,json,hashlib,collections,pathlib
from concurrent.futures import ProcessPoolExecutor
import numpy as np
CODE,PROJ,TD=sys.argv[1:4]; sys.path.insert(0,CODE)
from run import validity
P=pathlib.Path(PROJ); RAW=P/'09_Raw_Experimental_Results'; FR=RAW/'follow_up_experiments'; T=P/'10_Tuning/follow_up_experiments'; PL=P/'08_Experiment_Configurations/follow_up_experiments'
B=[('confroute_test',FR/'confroute',T/'tuned_cra.json')]+[(f'test_{b}',FR/f'batch_{b}',T/f'tuned_{b}.json') for b in 'abcdef']+[(f'confroute_tuning_{d}',T/f'confroute_{d}',None) for d in('wisdm','speech')]+[(f'tuning_{b}',T/f'tuning_{b}',None) for b in 'abcdef']
Q=dict(np.load(RAW/'summaries/test_predictions.npz'))
name=lambda x:f"{x['dataset']}_{x['condition']}_{x['policy']}{x.get('tag','')}_s{x['seed']}"
dig=lambda z:hashlib.sha256(b''.join(k.encode()+z[k].tobytes() for k in sorted(z.files))).hexdigest()
def one(j):
    n,d,x,test=j; o=f'{d}/{name(x)}'; c=json.load(open(o+'.config.json')); st=json.load(open(o+'.emulator.json')); D=np.load(o+'.device.npz')
    r=dict(plan=n,run=name(x),reasons=validity(o,[0],st,c),cfg=all(c[k]==x[k] for k in('dataset','condition','policy','params','seed','model_seed')) and c['split']==('test' if test else 'dev'))
    dec=D['decide_s'][np.isfinite(D['decide_s'])]; r['dec99']=float(np.quantile(dec,.99)*1e3); r['lag']=float(np.quantile(D['t_gen']-D['t'],.99)*1e3); r['egress']=st['egress_late_us']['p99']
    if test:
        blk='no_gain' if x['dataset']=='ucihar' else 'confirmatory'; q=f"{RAW}/{blk}/{x['dataset']}_{x['condition']}_B6_s{x['seed']}"
        r['same_req']=dig(np.load(o+'.workload.npz'))==dig(np.load(q+'.workload.npz')); r['same_net']=open(o+'.schedule.txt').read()==open(q+'.schedule.txt').read()
        A=np.stack([Q[f"{x['dataset']}_seed{x['model_seed']}_{m}"] for m in('local','edge','cloud')],1); k=(D['tier']>0)&np.isfinite(D['t_reply']); ok=np.isfinite(D['t_local'])
        r['ans']=int(k.sum()); r['diff']=int((D['pred'][k]!=A[D['item'][k],D['tier'][k]]).sum()); r['ldiff']=int((D['local_pred'][ok]!=A[D['item'][ok],0]).sum()); r['loc']=int(ok.sum())
    return r
if __name__=='__main__':
    J=[]; 
    for n,d,t in B:
        pl=[json.loads(l) for l in open(PL/f'{n}.jsonl')]; att=[json.loads(l) for l in open(d/'runs.jsonl')]; have={p.name[:-12] for p in d.glob('*.config.json')}
        tuned=json.load(open(t)) if t else None
        print(n,'planned',len(pl),'attempts',len(att),'invalid',sum(not a['valid'] for a in att),'present==planned',have=={name(x) for x in pl},'params as tuned',all(tuned[x['dataset']][x['policy']]==x['params'] for x in pl) if t else '-')
        J+=[(n,str(d),x,t is not None) for x in pl]
    with ProcessPoolExecutor(4) as e: R=list(e.map(one,J,chunksize=8))
    te=[r for r in R if 'ans' in r]
    print(len(R),len(te),'reasons',[r['run'] for r in R if r['reasons']],'cfg bad',[r['run'] for r in R if not r['cfg']],'req differ',sum(not r['same_req'] for r in te),'net differ',sum(not r['same_net'] for r in te))
    print('server answers',sum(r['ans'] for r in te),'diff',sum(r['diff'] for r in te),'local',sum(r['loc'] for r in te),'diff',sum(r['ldiff'] for r in te))
    for p in ('CRA','CHEN','UGSI_','UGSIP','B6E','B5'): print(p,'decision p99 max ms',max((r['dec99'] for r in te if p in r['run']),default=None))
    print('lag max',max(r['lag'] for r in R),'egress p99 max us',max(r['egress'] for r in R),'over 1000us',sum(r['egress']>1000 for r in R))
