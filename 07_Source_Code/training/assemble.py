"""Export finished models to ONNX and collect held-out logits. Usage: assemble.py PART_DIR DATA_DIR MODELS_DIR [--partial]
Writes MODELS/{dataset}/seed{k}/{tier}.onnx (input x: raw float32 [batch,time,channels]; output logits) and oof.npz, skipping sets already complete."""
import sys,pathlib,json,shutil,hashlib,warnings,logging
import numpy as np,torch,onnx,onnxruntime as ort
from nets import build
warnings.filterwarnings('ignore'); logging.disable(logging.WARNING)
P,D,M=map(pathlib.Path,sys.argv[1:4]); T={'wisdm':['local','local-small','edge','cloud'],'speech':['local','local-small','edge','cloud','local-BC'],'ucihar':['local','edge','cloud']}
class Wrap(torch.nn.Module):
    def __init__(s,n,mu,sd): super().__init__(); s.n=n; s.register_buffer('mu',mu); s.register_buffer('sd',sd)
    def forward(s,x): return s.n(((x-s.mu)/s.sd).transpose(1,2))
rows=[json.loads(l) for l in open(M/'models.jsonl')] if (M/'models.jsonl').exists() else []; have={(r['dataset'],r['seed'],r['tier']) for r in rows}
for ds,ts in T.items():
    if ds=='speech': m=np.load(D/'speech_meta.npz'); nt=int(m['nt']); y,s=m['y'][nt:],m['s'][nt:]; X=np.load(D/'speech_X.npy',mmap_mode='r')[nt:]
    else: d=np.load(D/f'{ds}_dev.npz'); X,y,s=d['X'],d['y'],d['s']
    xs=np.asarray(X[np.random.default_rng(0).choice(len(X),512,replace=False)]).astype('f4')
    for k in range(1,6):
        o=M/ds/f'seed{k}'; L=dict(np.load(o/'oof.npz')) if (o/'oof.npz').exists() else dict(y=y,s=s,idx=np.arange(len(y)))
        for t in ts:
            parts=[P/f'{ds}_{t}_{k}_{p}.pt' for p in(['final'] if ds=='speech' else ['final',0,1,2,3,4])]
            if (ds,k,t) in have or not all(p.exists() for p in parts): continue
            z=[torch.load(p,weights_only=False) for p in parts]; f=z[0]; n=build(ds,t,f['shape'][1],f['K']); n.load_state_dict(f['state']); w=Wrap(n,f['mu'],f['sd']).eval()
            o.mkdir(parents=True,exist_ok=True); tmp=P/'export.onnx'
            torch.onnx.export(w,(torch.zeros(2,*f['shape']),),str(tmp),input_names=['x'],output_names=['logits'],dynamic_shapes=({0:torch.export.Dim('batch')},),opset_version=18,dynamo=True,external_data=False,verbose=False)
            onnx.checker.check_model(str(tmp)); so=ort.SessionOptions(); so.intra_op_num_threads=1; so.log_severity_level=3; se=ort.InferenceSession(str(tmp),so,providers=['CPUExecutionProvider'])
            with torch.no_grad(): a=w(torch.tensor(xs)).numpy()
            b=se.run(None,{'x':xs})[0]; one=np.concatenate([se.run(None,{'x':xs[i:i+1]})[0] for i in range(64)]); err=float(max(abs(a-b).max(),abs(a[:64]-one).max())); assert err<1e-3 and (a.argmax(1)==b.argmax(1)).all(),(ds,t,k,err)
            q=np.full((len(y),f['K']),np.nan,'f4')
            for g in z:
                if len(g['va']): q[g['va']-(nt if ds=='speech' else 0)]=g['logits']
            assert np.isfinite(q).all(); L['logits_'+t.replace('-','_')]=q; shutil.copyfile(tmp,o/f'{t}.onnx')
            if t=='edge' and ds!='ucihar': shutil.copyfile(tmp,o/'local-large.onnx')
            rows.append(dict(dataset=ds,seed=k,tier=t,params=f['rec']['params'],epochs=f['rec']['epochs'],held_out_accuracy=round(float((q.argmax(1)==y).mean()),5),final_model_train_accuracy=round(f['rec']['train_acc'],4),max_logit_difference_onnx_vs_torch=err,sha256=hashlib.sha256(tmp.read_bytes()).hexdigest(),train_secs=sum(g['rec']['secs'] for g in z))); print(rows[-1],flush=True)
            np.savez(P/'oof.npz',**L); shutil.copyfile(P/'oof.npz',o/'oof.npz')
            (M/'models.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
