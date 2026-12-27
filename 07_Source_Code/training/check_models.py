"""Read every delivered model back and check it. Usage: check_models.py 1,2,3,4,5 [bc]      reads ../../models"""
import numpy as np,onnxruntime as ort,sys,hashlib,json,pathlib
M=str(pathlib.Path(__file__).resolve().parents[2]/'models')+'/'; T={'wisdm':('local local-small local-large edge cloud',(200,6)),'speech':('local local-small local-large edge cloud'+(' local-BC' if len(sys.argv)>2 else ''),(98,40)),'ucihar':('local edge cloud',(128,9))}
rows={(r['dataset'],r['seed'],r['tier']):r for r in map(json.loads,open(M+'models.jsonl'))}
for k in map(int,sys.argv[1].split(',')):
    for ds,(ts,sh) in T.items():
        o=np.load(M+f'{ds}/seed{k}/oof.npz'); w=[]
        for t in ts.split():
            f=M+f'{ds}/seed{k}/{t}.onnx'; assert hashlib.sha256(open(f,'rb').read()).hexdigest()==rows[ds,k,'edge' if t=='local-large' else t]['sha256'],f
            s=ort.InferenceSession(f,providers=['CPUExecutionProvider']); assert (s.get_inputs()[0].name,s.get_outputs()[0].name)==('x','logits')
            for b in(1,3): assert np.isfinite(s.run(None,{'x':np.random.randn(b,*sh).astype('f4')})[0]).all()
            if t!='local-large': z=o['logits_'+t.replace('-','_')]; assert np.isfinite(z).all(); w.append(f'{t} {100*(z.argmax(1)==o["y"]).mean():.1f}')
        print('seed',k,ds,len(o['y']),'rows OK; held-out accuracy',', '.join(w))
