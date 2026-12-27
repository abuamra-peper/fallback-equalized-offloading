"""Train one model. Usage: train_part.py DATASET TIER SEED PART DATA_DIR OUT_DIR
PART is a fold number 0-4 (WISDM, UCI-HAR: predicts the held-out development people) or "final" (all development people;
for Speech Commands: official train speakers, predicts the official validation speakers).
Recipe, folds and seeding are those of the pilot (train_mh.py, train_speech.py). Fixed epochs, last-epoch weights, no selection."""
import sys,time,os,pathlib,json
import numpy as np,torch,torch.nn.functional as F
from nets import build
torch.set_num_threads(1)
ds,tier,seed,part,data,out=sys.argv[1],sys.argv[2],int(sys.argv[3]),sys.argv[4],pathlib.Path(sys.argv[5]),pathlib.Path(sys.argv[6])
EP=int(os.environ.get('EPOCHS_FOR_SMOKE_TEST',{'wisdm':50,'speech':30,'ucihar':25}[ds])); BS=64
name=f'{ds}_{tier}_{seed}_{part}'; t0=time.time()
if ds=='speech':
    assert part=='final'; m=np.load(data/'speech_meta.npz'); X=torch.from_numpy(np.load(data/'speech_X.npy',mmap_mode='c')); nt=int(m['nt']); y=m['y']; K=len(m['names'])
    tr,va=np.arange(nt),np.arange(nt,len(y)); q=X[:nt:20].float(); mu,sd=q.mean((0,1)),q.std((0,1)); C,L,shift=40,98,10
    get=lambda i:((X[i].float()-mu)/sd).transpose(1,2); torch.manual_seed(seed)
else:
    d=np.load(data/f'{ds}_dev.npz'); A,y,s=d['X'],d['y'],d['s']; K=len(d['names']); dev=sorted(set(s))
    folds=[np.random.default_rng(7).permutation(dev)[i::5] for i in range(5)]; f=5 if part=='final' else int(part)
    v=np.isin(s,folds[f]) if f<5 else np.zeros(len(s),bool); tr,va=np.flatnonzero(~v),np.flatnonzero(v)
    mu,sd=A[tr].mean((0,1)),A[tr].std((0,1)); X=torch.tensor(((A-mu)/sd).transpose(0,2,1)); C,L=X.shape[1:]; shift=None
    get=lambda i:X[i]; torch.manual_seed(1000*seed+f)
Y=torch.tensor(y).long(); tr=torch.tensor(tr)
def aug(x):   # same for every tier: per-window scale, jitter, circular shift
    x=x*(1+.1*torch.randn(len(x),x.shape[1],1))+.05*torch.randn_like(x)
    return torch.roll(x,int(torch.randint(0,L,(1,)) if shift is None else torch.randint(-shift,shift+1,(1,))),2)
net=build(ds,tier,C,K); steps=len(tr)//BS; lr=4e-3 if tier.startswith('local') else 2e-3
o=torch.optim.AdamW(net.parameters(),1e-3,weight_decay=1e-2); sch=torch.optim.lr_scheduler.OneCycleLR(o,lr,total_steps=EP*steps)
ck=out/f'ck_{name}.pt'; e0=0; losses=[]
if ck.exists():
    z=torch.load(ck,weights_only=False); net.load_state_dict(z['n']); o.load_state_dict(z['o']); sch.load_state_dict(z['s']); torch.set_rng_state(z['r']); e0=z['e']+1; losses=z['l']; t0-=z['t']; print('resumed at epoch',e0,flush=True)
for e in range(e0,EP):
    net.train(); q=tr[torch.randperm(len(tr))]; S=0
    for i in range(steps):
        b=q[i*BS:(i+1)*BS]; l=F.cross_entropy(net(aug(get(b))),Y[b],label_smoothing=.05); o.zero_grad(); l.backward(); o.step(); sch.step(); S+=l.item()
    losses.append(S/steps); print(e,round(losses[-1],4),round(time.time()-t0,1),flush=True)
    if e%5==4 or ds=='speech': torch.save(dict(n=net.state_dict(),o=o.state_dict(),s=sch.state_dict(),r=torch.get_rng_state(),e=e,l=losses,t=time.time()-t0),f'{ck}.t'); os.replace(f'{ck}.t',ck)
net.eval()
with torch.no_grad():
    P=lambda idx:torch.cat([net(get(b)) for b in torch.as_tensor(idx).split(512)]).numpy()
    r=tr[:80000:16] if ds=='speech' else q[:2000]; ta=float((P(r).argmax(1)==y[r]).mean()); lv=P(va) if len(va) else np.zeros((0,K),'f4')
rec=dict(name=name,epochs=EP,params=sum(p.numel() for p in net.parameters()),train_items=len(tr),train_acc=ta,held_out_items=len(va),held_out_acc=float((lv.argmax(1)==y[va]).mean()) if len(va) else None,final_loss=losses[-1],secs=round(time.time()-t0),torch=torch.__version__)
torch.save(dict(state=net.state_dict(),mu=torch.as_tensor(mu).float(),sd=torch.as_tensor(sd).float(),va=va,logits=lv,losses=losses,rec=rec,shape=(L,C),K=K),out/f'{name}.t'); os.replace(out/f'{name}.t',out/f'{name}.pt'); ck.unlink(missing_ok=True); print(json.dumps(rec),flush=True)
