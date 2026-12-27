"""Accuracy of the edge and cloud models when the input is sent in fewer bytes, and the logits for compact_payload.py. No emulator.
Exploratory, made for the simulated reviews (review_checks/enc.py, only the paths differ).

compact_inputs.py MODELS TEST_DATA SUMMARIES WORK      writes WORK/logits.npz"""
import numpy as np, onnxruntime as ort, sys, pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from features import model_input
from concurrent.futures import ProcessPoolExecutor
M_,D,SU,W=sys.argv[1:5]; D+='/'; pathlib.Path(W).mkdir(parents=True,exist_ok=True)
X={}
def net(p):
    o=ort.SessionOptions(); o.intra_op_num_threads=o.inter_op_num_threads=1; return ort.InferenceSession(p,o,providers=['CPUExecutionProvider'])
def job(a):
    ds,s,m,enc=a; f=f'{M_}/{ds}/seed{s}/{m}.onnx'; n=net(f); Z=np.load(f'{W}/{ds}_in_{enc}.npy',mmap_mode='r'); out=[]
    for i in range(0,len(Z),256): out.append(n.run(None,{'x':np.asarray(Z[i:i+256],'f4')})[0])
    return a,np.concatenate(out)
if __name__=='__main__':
    x=np.load(D+'wisdm_test_X.npy'); np.save(W+'/wisdm_in_f32.npy',x); 
    q=np.clip(np.round(x/ (np.abs(x).max((0,1),keepdims=True)/32767)),-32767,32767)*(np.abs(x).max((0,1),keepdims=True)/32767); np.save(W+'/wisdm_in_i16.npy',q.astype('f4'))
    a=np.load(D+'speech_test_X.npy',mmap_mode='r'); m=np.stack([model_input('speech',np.asarray(v))[0] for v in a]).astype('f4'); np.save(W+'/speech_in_f32.npy',m)
    lo,hi=-14.,8.; u=np.clip(np.round((m-lo)/(hi-lo)*255),0,255)/255*(hi-lo)+lo; np.save(W+'/speech_in_u8mel.npy',u.astype('f4')); print('mel range',m.min(),m.max())
    J=[(d,s,k,e) for d,E in(('wisdm',('f32','i16')),('speech',('f32','u8mel'))) for s in range(1,6) for k in('local','edge','cloud') for e in E if not(k=='local' and e!='f32')]
    O={}
    with ProcessPoolExecutor(4) as ex:
        for a,z in ex.map(job,J): O['|'.join(map(str,a))]=z
    np.savez(W+'/logits.npz',**O); T=np.load(SU+'/test_predictions.npz')
    for d,e in(('wisdm','i16'),('speech','u8mel')):
        y=np.load(D+d+'_test_meta.npz')['y']
        for k in('edge','cloud'):
            b=[O[f'{d}|{s}|{k}|f32'].argmax(1) for s in range(1,6)]; c=[O[f'{d}|{s}|{k}|{e}'].argmax(1) for s in range(1,6)]
            print(d,k,'match stored',[int((b[s-1]!=T[f'{d}_seed{s}_{k}']).sum()) for s in range(1,6)],'acc full',round(100*np.mean([(v==y).mean() for v in b]),2),'encoded',e,round(100*np.mean([(v==y).mean() for v in c]),2))
