"""Model definitions, copied unchanged from the pilot (train_mh.py, train_speech.py)."""
import torch,torch.nn as nn,torch.nn.functional as F
from bcres import BCResNet1
class DS(nn.Module):
    def __init__(s,i,o,st):
        super().__init__(); s.n=nn.Sequential(nn.Conv1d(i,i,7,st,3,groups=i,bias=False),nn.BatchNorm1d(i),nn.ReLU(),nn.Conv1d(i,o,1,bias=False),nn.BatchNorm1d(o),nn.ReLU())
    def forward(s,x): return s.n(x)
class Res(nn.Module):
    def __init__(s,i,o,st):
        super().__init__(); s.a=nn.Sequential(nn.Conv1d(i,o,7,st,3,bias=False),nn.BatchNorm1d(o),nn.ReLU(),nn.Conv1d(o,o,5,1,2,bias=False),nn.BatchNorm1d(o)); s.b=nn.Sequential(nn.Conv1d(i,o,1,st,bias=False),nn.BatchNorm1d(o))
    def forward(s,x): return F.relu(s.a(x)+s.b(x))
class MicroHAR(nn.Module):
    """After arXiv 2612.11125, Section 4 and Table 2. Input (batch, sensors, time); every sensor shares the temporal encoder."""
    def __init__(s,c,k,F0=8,r=4):
        super().__init__(); cv=lambda i,o,st,g=1:nn.Conv2d(i,o,(5,1),(st,1),(2,0),groups=g,bias=False); nl=lambda o:[nn.BatchNorm2d(o),nn.ReLU()]
        s.a=nn.Sequential(cv(1,4,2),*nl(4),cv(4,4,2,4),nn.Conv2d(4,F0,1,bias=False),*nl(F0),cv(F0,F0,2),*nl(F0)); s.b=nn.Sequential(cv(F0,F0,1),*nl(F0),cv(F0,F0,1),*nl(F0))
        s.f=nn.Conv2d(F0,F0*r,(1,c),groups=F0,bias=False); s.n1,s.n2=nn.BatchNorm2d(F0*r),nn.BatchNorm2d(F0*r); s.l=nn.Linear(2*F0*r,k)
    def forward(s,x):
        u=s.a(x.transpose(1,2)[:,None]); v=s.b(u); g=lambda n,z:n(s.f(F.dropout(z,.3,s.training))).amax((2,3)); return s.l(torch.cat([g(s.n1,u),g(s.n2,v)],1))
def build(ds,tier,c,k):
    if ds=='speech' and tier in('local','local-small'):
        w=(24,40,48,56) if tier=='local' else (12,20,24,32)
        return nn.Sequential(nn.Conv1d(c,w[0],1,bias=False),nn.BatchNorm1d(w[0]),nn.ReLU(),DS(w[0],w[1],2),DS(w[1],w[2],2),DS(w[2],w[3],1),nn.AdaptiveAvgPool1d(1),nn.Flatten(),nn.Dropout(.1),nn.Linear(w[3],k))
    if tier=='local-BC': return BCResNet1(k)
    if ds=='wisdm' and tier in('local','local-small'): return MicroHAR(c,k,16 if tier=='local' else 8)
    if tier=='local':   # UCI-HAR
        w=(20,40,56,62); body=[nn.Conv1d(c,w[0],7,2,3,bias=False),nn.BatchNorm1d(w[0]),nn.ReLU()]+[DS(w[i],w[i+1],2 if i<2 else 1) for i in range(3)]; last=w[-1]; p=.1
    elif tier=='edge': body=[Res(c,32,2),Res(32,48,2),Res(48,64,2)]; last=64; p=.2
    elif tier=='cloud': body=[Res(c,48,2),Res(48,96,2),Res(96,96,1),Res(96,144,2),Res(144,144,1)]; last=144; p=.3
    return nn.Sequential(*body,nn.AdaptiveAvgPool1d(1),nn.Flatten(),nn.Dropout(p),nn.Linear(last,k))
