import sys,json,numpy as np,os
sys.path.insert(0,os.path.expanduser('~/audit/copy/07_Source_Code'))
import calibrate
from concurrent.futures import ProcessPoolExecutor
def f(k):
    ds,s=k; q=np.load(f'../models/{ds}/seed{s}/oof.npz'); c=calibrate.fit(*(q['logits_'+t] for t in('local','edge','cloud')),q['y']); r=json.load(open(f'../10_Tuning/calibration/{ds}_cal_seed{s}.json'))
    c=json.loads(json.dumps(c)); g=lambda d:np.array([d['temperature'],*d['accuracy'],*sum((x for x in d['gain'] if x),[])],float)
    return k,c==r,float(np.abs(g(c)-g(r)).max())
if __name__=='__main__':
    with ProcessPoolExecutor(4) as e:
        for r in e.map(f,[(d,s) for d in('wisdm','speech','ucihar') for s in range(1,6)]): print(r)
