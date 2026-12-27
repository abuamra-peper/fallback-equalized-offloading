"""Log-mel features for Speech Commands, processing identical to pilot_accuracy_gap/code/prep_speech.py.
Usage: prep_speech.py RAW OUT. Decodes the official train and validation clips only; test clips are never opened.
feat(path) is the function the testbed must use for its input."""
import sys,pathlib,wave
import numpy as np
from multiprocessing import Pool
SR,N,H,M=16000,400,160,40
def fb():
    m=lambda f:2595*np.log10(1+f/700); p=700*(10**(np.linspace(m(20),m(7600),M+2)/2595)-1); f=np.linspace(0,SR/2,257)
    return np.stack([np.clip(np.minimum((f-p[i])/(p[i+1]-p[i]),(p[i+2]-f)/(p[i+2]-p[i+1])),0,None) for i in range(M)]).astype('f4')
FB,WIN=fb(),np.hanning(N).astype('f4')
def feat(path):
    w=wave.open(str(path)); assert (w.getframerate(),w.getnchannels(),w.getsampwidth())==(SR,1,2)
    a=np.frombuffer(w.readframes(SR),'<i2'); x=np.zeros(SR,'f4'); x[:len(a)]=a/32768
    fr=np.lib.stride_tricks.sliding_window_view(x,N)[::H]*WIN; S=np.abs(np.fft.rfft(fr,512))**2
    return np.log(S@FB.T+1e-6).astype('f2')
if __name__=='__main__':
    raw,out=pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2])
    words=sorted(p.name for p in raw.iterdir() if p.is_dir() and p.name[0]!='_'); L=lambda f:set((raw/f).read_text().split())
    va,te=L('validation_list.txt'),L('testing_list.txt'); tr=sorted(a for w in words for a in (f'{w}/{p.name}' for p in (raw/w).glob('*.wav')) if a not in va and a not in te)
    use=tr+sorted(va); sp=[u.split('/')[1].split('_nohash_')[0] for u in use]; ids={s:i for i,s in enumerate(sorted(set(sp)))}
    with Pool(4) as p: X=np.stack(p.map(feat,[raw/u for u in use],chunksize=500))
    np.save(out/'speech_X.npy',X); np.savez(out/'speech_meta.npz',y=np.array([words.index(u.split('/')[0]) for u in use]),s=np.array([ids[s] for s in sp]),nt=len(tr),names=words,files=np.array(use)); print(X.shape,len(tr),len(words))
