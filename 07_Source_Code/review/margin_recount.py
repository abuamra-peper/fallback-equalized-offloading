"""Margin recount: verdict counts at margins of 0.5 to 2 points, late shares and reply times, recomputed from the 640 confirmatory runs.
Shares no code with analysis.py on purpose. Exploratory, made for the simulated reviews (review_checks/indep.py, only the paths differ).

margin_recount.py RUNS TEST_DATA"""
import numpy as np, json, itertools, sys
from concurrent.futures import ProcessPoolExecutor
R=sys.argv[1]+'/confirmatory/'; D=sys.argv[2]; DL=[.15,.25,1.]; POL=['B2','B3','B4','B5a','B5b','B5c','B5d','B6']
M={d:dict(np.load(f'{D}/{d}_test_meta.npz')) for d in('wisdm','speech')}
def one(k):
    ds,c,p,s=k; b=f'{R}{ds}_{c}_{p}_s{s}'; cfg=json.load(open(b+'.config.json')); d=np.load(b+'.device.npz')
    m=(d['t']>=cfg['t_measure'])&(d['t']<cfg['t_stop']); g=lambda n:d[n][m]
    y=M[ds]['y'][g('item')]; per=M[ds]['s'][g('item')]; per=np.unique(M[ds]['s'],return_inverse=True)[1][g('item')]
    lat=g('t_reply')-g('t'); on=(g('tier')>0)&(np.nan_to_num(lat,nan=9e9)<=g('deadline')); sent=g('tier')>0
    loc=(g('local_pred')==y); ok=np.where(on,g('pred')==y,loc); nf=np.where(sent,on&(g('pred')==y),loc)
    P=len(np.unique(M[ds]['s'])); di=np.array([np.argmin(abs(np.array(DL)-x)) for x in g('deadline')]); idx=per*3+di
    f=lambda v:np.bincount(idx,v.astype(float),P*3).reshape(P,3)
    L=np.where(np.isnan(lat),np.inf,lat)[sent]
    return k,np.stack([f(np.ones(len(y))),f(ok),f(nf),f(loc),f(sent),f(sent&~on)]),L
if __name__=='__main__':
    K=list(itertools.product(('wisdm','speech'),[f'N{i}' for i in range(1,9)],POL,range(1,6)))
    with ProcessPoolExecutor(4) as e: Z=list(e.map(one,K,chunksize=10))
    A={k:a for k,a,_ in Z}; Lat={k:l for k,_,l in Z}
    rng=np.random.default_rng(9); B=10000; W={d:(rng.multinomial(5,[.2]*5,B)*1.,rng.multinomial(n,np.ones(n)/n,B)*1.) for d,n in(('wisdm',15),('speech',250))}
    def cube(ds,c,p): return np.stack([A[ds,c,p,s] for s in range(1,6)])
    C={(d,c,p):cube(d,c,p) for d in('wisdm','speech') for c in[f'N{i}' for i in range(1,9)] for p in POL}
    def dif(ds,c,a,b,fa,fb,dl):
        s=slice(None) if dl is None else slice(dl,dl+1); x=C[ds,c,a][:,fa][:,:,s].sum(-1)-C[ds,c,b][:,fb][:,:,s].sum(-1); n=C[ds,c,a][:,0][:,:,s].sum(-1)
        w1,w2=W[ds]; v=np.einsum('br,rp,bp->b',w1,x,w2,optimize=True)/np.einsum('br,rp,bp->b',w1,n,w2,optimize=True); return 100*x.sum()/n.sum(),100*v
    def lab(e,v,m=1.):
        q=np.quantile(v,[.025,.975,.05,.95]); return 'win' if e>=m and q[0]>0 else 'loss' if e<=-m and q[1]<0 else 'tie' if q[2]>-m and q[3]<m else 'unres'
    r=lambda ds,c,p,f,dl:C[ds,c,p][:,f][:,:,dl].sum()/C[ds,c,p][:,0][:,:,dl].sum()
    import collections
    for m in(.5,.75,1.,1.25,1.5,2.):
        h=collections.Counter();sym=collections.Counter();own=0;ownc=collections.Counter()
        for ds in('wisdm','speech'):
            for c in[f'N{i}' for i in range(1,9)]:
                for i in range(3):
                    b=max(('B2','B3'),key=lambda p:r(ds,c,p,1,i)); b0=max(('B2','B3'),key=lambda p:r(ds,c,p,2,i))
                    w=lab(*dif(ds,c,'B6',b,1,1,i),m); u=lab(*dif(ds,c,'B6',b,1,2,i),m); s=lab(*dif(ds,c,'B6',b,2,2,i),m); s0=lab(*dif(ds,c,'B6',b0,2,2,i),m)
                    h[u,w]+=1; sym[s,w]+=1; ownc[s0,w]+=1
        print('margin',m,'unequal->equal',dict(h)); print('   both without -> both with',dict(sym)); print('   both without, best static own',dict(ownc))
    print('H1/H6')
    for ds in('wisdm','speech'):
        for c in('N2','N4','N8','N6'):
            print(ds,c,[(b,)+tuple(np.round([e,*np.quantile(v,[.025,.975])],2)) for b in('B2','B3','B5b') for e,v in[dif(ds,c,'B6',b,1,1,None)]], 'P(diff>=1 vs best static)',[round(float((dif(ds,c,'B6',b,1,1,None)[1]>=1).mean()),2) for b in('B2','B3')])
    print('no fallback vs local / B5b / B5d')
    for ds in('wisdm','speech'):
        for c in('N2','N4','N8'):
            e,v=(lambda x:(100*x[0],100*x[1]))((0,np.zeros(1))); print(ds,c,'B6nf-B1',np.round(100*(C[ds,c,'B6'][:,2]-C[ds,c,'B6'][:,3]).sum()/C[ds,c,'B6'][:,0].sum(),2),[(b,)+tuple(np.round([e,*np.quantile(v,[.025,.975])],2)) for b in('B5b','B5d') for e,v in[dif(ds,c,'B6',b,2,2,None)]])
    print('late share of all requests (deadline miss without fallback), P50/P95/P99 remote latency ms')
    for ds in('wisdm','speech'):
        for c in[f'N{i}' for i in range(1,9)]:
            print(ds,c,' '.join(f"{p}:{100*C[ds,c,p][:,5].sum()/C[ds,c,p][:,0].sum():.1f}% {'/'.join(f'{1e3*x:.0f}' for x in np.quantile(np.concatenate([Lat[ds,c,p,s] for s in range(1,6)]),[.5,.95,.99],method='higher'))}" for p in('B3','B4','B5b','B5d','B6')))
    print('mean OTA over 8 conditions',{(ds,p):round(np.mean([100*r(ds,f'N{i}',p,1,slice(None)) for i in range(1,9)]),2) for ds in('wisdm','speech') for p in POL})
