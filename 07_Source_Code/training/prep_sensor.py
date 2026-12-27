"""Windowed arrays for one group of people. Processing is identical to pilot_accuracy_gap/code/prep.py.
Usage: prep_sensor.py {ucihar|wisdm} RAW_DIR OUT_DIR [--split dev|test]
The default reads development people only: files of test people are never opened. --split test is for the final runs."""
import pathlib,argparse
import numpy as np,pandas as pd
a_=argparse.ArgumentParser(); a_.add_argument('name'); a_.add_argument('raw',type=pathlib.Path); a_.add_argument('out',type=pathlib.Path); a_.add_argument('--split',default='dev',choices=('dev','test')); A_=a_.parse_args()
WISDM_TEST=[1601,1602,1609,1618,1620,1621,1623,1632,1636,1637,1642,1643,1646,1649,1650]
def save(X,y,s,names):
    f=A_.out/f'{A_.name}_{A_.split}.npz'; np.savez(f,X=X.astype('f4'),y=y,s=s,names=np.array(names)); print(f,X.shape,len(set(s)),'people')
if A_.name=='ucihar':
    r=A_.raw/'UCI HAR Dataset'; p={'dev':'train','test':'test'}[A_.split]
    ch=[f'{a}_{b}' for a in('body_acc','body_gyro','total_acc') for b in'xyz']; rd=lambda f:pd.read_csv(f,sep=r'\s+',header=None).values
    save(np.stack([rd(r/p/'Inertial Signals'/f'{c}_{p}.txt') for c in ch],-1),rd(r/p/f'y_{p}.txt')[:,0]-1,rd(r/p/f'subject_{p}.txt')[:,0],[l.split()[1] for l in open(r/'activity_labels.txt')])
else:
    r=A_.raw/'wisdm-dataset'; key=dict((l.split('=')[1].strip(),l.split('=')[0].strip()) for l in open(r/'activity_key.txt') if '=' in l)
    codes=sorted(key); FS,W=20,200; Xs,ys,ss=[],[],[]
    def load(sub,k):
        d=pd.read_csv(r/'raw'/'watch'/k/f'data_{sub}_{k}_watch.txt',header=None,names=['s','a','t','x','y','z'],dtype={'z':str})
        d['z']=d.z.str.rstrip(';').astype(float); return d.drop_duplicates().drop_duplicates(['a','t'])
    def lowpass(d):   # some watches logged at 50-100 Hz: average before resampling to avoid aliasing
        k=int(round(1e9/np.median(np.diff(d.t))/FS))
        if k>1: d=d.copy(); d[['x','y','z']]=d[['x','y','z']].rolling(k,center=True,min_periods=1).mean()
        return d
    def segs(t): b=np.flatnonzero(np.diff(t)>1e9); return list(zip(np.r_[t[0],t[b+1]],np.r_[t[b],t[-1]]))   # split at gaps over 1 s
    for sub in range(1600,1651):
        if (sub in WISDM_TEST)!=(A_.split=='test'): continue
        A,G=load(sub,'accel'),load(sub,'gyro')
        for ci,c in enumerate(codes):
            if sub==1649 and c in 'MO': continue   # same raw readings under both labels; see the dataset manifest
            a,g=(d[d.a==c].sort_values('t') for d in(A,G))
            if len(a)<W or len(g)<W: continue
            a,g=lowpass(a),lowpass(g); ta,tg=a.t.values,g.t.values
            for p,q in segs(ta):
                for u,v in segs(tg):
                    lo,hi=max(p,u),min(q,v)
                    for w0 in np.arange(lo,hi-W/FS*1e9+1,W/FS*1e9):
                        t=w0+np.arange(W)*1e9/FS
                        Xs.append(np.stack([np.interp(t,ta,a[k].values) for k in'xyz']+[np.interp(t,tg,g[k].values) for k in'xyz'],-1)); ys.append(ci); ss.append(sub)
    save(np.array(Xs),np.array(ys),np.array(ss),[key[c] for c in codes])
