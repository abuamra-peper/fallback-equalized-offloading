# how often the 95% interval contains the truth, and false positives, for data shaped like ours: 5 runs, 15 or 250 people, run, person and interaction effects
import numpy as np, analysis as A
from scipy import stats
g=np.random.default_rng(5)
for P in (15,250):
  for sr,sp in ((.0,1.),(.3,1.),(.6,1.),(.6,0)):
    hit=t=0;N=400
    for k in range(N):
        n=np.full((5,P),3000/P); m=g.normal(0,sr,(5,1))+g.normal(0,sp*2/np.sqrt(1),(1,P))*1+g.normal(0,1.5*np.sqrt(P/15),(5,P)); W=A.draws(5,P,k,2000)
        e,v=A.boot(m*n,n,W); lo,hi=A.ci(v); hit+=lo<=0<=hi; x=m.mean(1); t+=abs(x.mean())<=stats.t.ppf(.975,4)*x.std(ddof=1)/5**.5
    print(P,"run sd",sr,"person sd",2*sp,"coverage bootstrap",hit/N,"t over runs",t/N)
