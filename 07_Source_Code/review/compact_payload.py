"""SIMULATED: N1 to N8 with the paper's payload and with a compact encoding of nearly equal accuracy, tuned parameters unchanged.
Exploratory, made for the simulated reviews (review_checks/pay.py, only the paths differ). Needs simulator/netsim.so and compact_inputs.py first.

compact_payload.py TEST_DATA TUNING_RUNS WORK BASE_JSON      TUNING_RUNS is 10_Tuning, TEST_DATA also holds the calibration files"""
import sys,json,glob,pathlib,numpy as np
H=pathlib.Path(__file__).resolve().parents[1]; sys.path[:0]=[str(H/'simulator'),str(H)]; D,TU,WK,BASE=sys.argv[1:5]
import simulate as S, workload
from run_sched import shifted
from policies import POLICIES
from analysis import boot,ci,draws,label
from concurrent.futures import ProcessPoolExecutor
POL=("B2","B3","B4","B5a","B5b","B5c","B5d","B6"); DL=(.15,.25,1.)
base=json.load(open(BASE)); tuned=json.load(open(TU+'/tuned.json'))
O=dict(np.load(WK+'/logits.npz')); meta={d:dict(np.load(f'{D}/{d}_test_meta.npz')) for d in('wisdm','speech')}
V={(d,j):np.concatenate([(lambda l:l[:,3]-l[:,2])(np.load(f)['log']) for f in sorted(glob.glob(f'{TU}/{d}/runs/{d}_MIX_B4.c*.server{j}.npz'))[:30]]) for d in('wisdm','speech') for j in(1,2)}
def job(a):
    ds,pay,enc,c,s=a; y,per=meta[ds]['y'],np.unique(meta[ds]['s'],return_inverse=True)[1]; n=per.max()+1; cfg=dict(base,device_time_s=base['device_time_s'][ds])
    w=workload.build(c,s,len(y),cfg); sc=shifted(c,cfg,s); L=O[f'{ds}|{s}|local|f32'].astype('f8').tolist(); P=np.stack([O[f'{ds}|{s}|local|f32'].argmax(1)]+[O[f'{ds}|{s}|{k}|{enc}'].argmax(1) for k in('edge','cloud')],1); cal=json.load(open(f'{D}/{ds}_cal_seed{s}.json')); r={}
    for p in POL:
        o=S.outcome(cfg,w,S.run(cfg,sc,w,POLICIES[p](cal,**tuned[ds].get(p,{})),None,L,[V[ds,1],V[ds,2]],pay,s),P,y); k=per[o['item']]*3+np.searchsorted(DL,o['deadline']-1e-9)
        r[p]=(np.stack([np.bincount(k,np.asarray(v,float),n*3).reshape(n,3) for v in(np.ones(len(k)),o['ota'],o['local'],o['nofb'])]),o['bytes'])
    return a,r
if __name__=='__main__':
    J=[(d,p,e,f'N{c}',s) for d,p,e in(('wisdm',4800,'f32'),('wisdm',2400,'i16'),('speech',32000,'f32'),('speech',3920,'u8mel')) for c in range(1,9) for s in range(1,6)]
    with ProcessPoolExecutor(4) as ex: R=dict(ex.map(job,J))
    for d,pay,e in sorted({j[:3] for j in J},reverse=True):
        n=len(np.unique(meta[d]['s'])); W=draws(5,n,5,4000); cnt={}
        for c in[f'N{i}' for i in range(1,9)]:
            X={p:np.stack([R[d,pay,e,c,s][p][0] for s in range(1,6)]) for p in POL}; X['B1']=X['B2'].copy(); X['B1'][:,1]=X['B1'][:,2]
            def dif(b,sl,f=1): a,v=boot((X['B6'][:,f]-X[b][:,f])[:,:,sl].sum(-1),X['B6'][:,0][:,:,sl].sum(-1),W); return 100*a,100*v
            lev=lambda p,sl:X[p][:,1][:,:,sl].sum()/X[p][:,0][:,:,sl].sum(); al=slice(None); st=max(('B1','B2','B3'),key=lambda p:lev(p,al)); a,v=dif(st,al); b,u=dif('B5b',al)
            for i in range(3):
                sl=slice(i,i+1); q=max(('B2','B3'),key=lambda p:lev(p,sl)); l=label(*dif(q,sl)); cnt[l]=cnt.get(l,0)+1
            by={p:np.mean([R[d,pay,e,c,s][p][1] for s in range(1,6)]) for p in POL}
            print(f"SIM {d} {pay}B {c} B6-best static({st}) {a:+.2f} [{ci(v)[0]:.2f},{ci(v)[1]:.2f}] {label(a,v)} | B6-B5b {b:+.2f} {label(b,u)} | bytes B6 vs {st}: {'' if st=='B1' else round(100*(1-by['B6']/by[st]))}% saved; B6 {by['B6']:.0f}B; B3 {by['B3']:.0f}B; B6 vs B5b bytes {100*(by['B6']/by['B5b']-1):+.0f}%")
        print('   48-cell style labels vs better of B2,B3 with fallback (24 cells):',cnt)
