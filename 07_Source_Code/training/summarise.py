"""Development-set summary of the final models: macro-F1 and accuracy per tier, gaps with person-level bootstrap intervals. Usage: summarise.py MODELS_DIR
Held-out development people only. No test data."""
import sys,json,pathlib,numpy as np
M=pathlib.Path(sys.argv[1]); R={}
for ds in('wisdm','speech','ucihar'):
    Z=[np.load(M/ds/f'seed{k}/oof.npz') for k in range(1,6)]; y,s=Z[0]['y'],Z[0]['s']; us=np.unique(s); K=Z[0]['logits_edge'].shape[1]
    ts=[t for t in('local_small','local','local_BC','edge','cloud') if all('logits_'+t in z for z in Z)]
    P={t:[z['logits_'+t].argmax(1) for z in Z] for t in ts}
    CM=lambda p:np.array([np.bincount(K*y[s==u]+p[s==u],minlength=K*K).reshape(K,K) for u in us])
    def F(c): d=c.sum(-1)+c.sum(-2); return 100*np.where(d>0,2*np.diagonal(c,axis1=-2,axis2=-1)/np.maximum(d,1),0).mean(-1)
    W=np.random.default_rng(0).multinomial(len(us),np.ones(len(us))/len(us),size=10000).astype('f4')
    pt,bs={},{}
    for t in ts:
        cs=[CM(p) for p in P[t]]; pt[t]=np.array([F(c.sum(0)) for c in cs]); bs[t]=np.mean([F((W@c.reshape(len(us),-1).astype('f4')).reshape(-1,K,K)) for c in cs],0)
    R[ds]={'people':len(us),'items':len(y),'tiers':{t:{'macro_f1':round(pt[t].mean(),2),'macro_f1_by_seed':pt[t].round(2).tolist(),'accuracy':round(100*np.mean([(p==y).mean() for p in P[t]]),2)} for t in ts},
      'gaps_macro_f1':{f'{a} minus {b}':{'points':round((pt[a]-pt[b]).mean(),2),'by_seed':(pt[a]-pt[b]).round(2).tolist(),'ci95_people':np.quantile(bs[a]-bs[b],[.025,.975]).round(2).tolist()} for a in('edge','cloud') for b in ts if b.startswith('local')}|{'cloud minus edge':{'points':round((pt['cloud']-pt['edge']).mean(),2),'ci95_people':np.quantile(bs['cloud']-bs['edge'],[.025,.975]).round(2).tolist()}}}
(M/'development_summary.json').write_text(json.dumps(R,indent=1)); print(json.dumps(R))
