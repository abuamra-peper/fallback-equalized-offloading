import torch,torch.nn as nn,torch.nn.functional as F
class SSN(nn.Module):
    def __init__(s,c,S=5): super().__init__(); s.S=S; s.bn=nn.BatchNorm2d(c*S)
    def forward(s,x): n,c,f,t=x.shape; return s.bn(x.reshape(n,c*s.S,f//s.S,t)).reshape(n,c,f,t)
class Blk(nn.Module):
    def __init__(s,i,o,st,d):
        super().__init__(); s.tr=i!=o or st!=1
        s.pre=nn.Sequential(nn.Conv2d(i,o,1,bias=False),nn.BatchNorm2d(o),nn.ReLU()) if s.tr else nn.Identity()
        s.f2=nn.Sequential(nn.Conv2d(o,o,(3,1),(st,1),(1,0),groups=o,bias=False),SSN(o))
        s.f1=nn.Sequential(nn.Conv2d(o,o,(1,3),1,(0,d),dilation=(1,d),groups=o,bias=False),nn.BatchNorm2d(o),nn.SiLU(),nn.Conv2d(o,o,1,bias=False),nn.Dropout2d(.1))
    def forward(s,x):
        z=s.f2(s.pre(x)); y=z+s.f1(z.mean(2,keepdim=True)); return F.relu(y if s.tr else y+x)
class BCResNet1(nn.Module):
    """BC-ResNet-1 after arXiv 2106.04140, input (batch, 40 mel, time)."""
    def __init__(s,k):
        super().__init__(); L=[nn.Conv2d(1,16,5,(2,1),2,bias=False),nn.BatchNorm2d(16),nn.ReLU()]; i=16
        for n,c,st,d in((2,8,1,1),(2,12,2,2),(4,16,2,4),(4,20,1,8)):
            for j in range(n): L.append(Blk(i,c,st if j==0 else 1,d)); i=c
        s.n=nn.Sequential(*L,nn.Conv2d(20,20,5,1,(0,2),groups=20,bias=False),nn.Conv2d(20,32,1,bias=False),nn.BatchNorm2d(32),nn.ReLU(),nn.AdaptiveAvgPool2d(1),nn.Conv2d(32,k,1),nn.Flatten())
    def forward(s,x): return s.n(x[:,None])
