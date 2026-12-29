import sys,json,random,subprocess
sys.path.insert(0,'/mnt/project-files/07_Source_Code')
from estimator import Tier; from policies import Adaptive
P='/mnt/project-files/'; W=P+'wifi_test/app/web/'; plan=json.load(open(W+'plan.json')); rnd=random.Random(1); traces=[]; exp=[]
for k in range(200):
    ds=rnd.choice(['wisdm','speech']); C=18 if ds=='wisdm' else 35; pay=4800 if ds=='wisdm' else 32000; t=100.; ev=[]; pend=[]; hb=[]; i=h=0
    e=Tier(pay,2e7,.0105,.002,5); b6=Adaptive(plan['cal'][ds],**plan['b6'][ds],tiers=[1]); out=[]; slow=rnd.choice([.01,.05,.3,2])
    for _ in range(300):
        t+=rnd.expovariate(6); u=rnd.random()
        if u<.25: e.heartbeat_sent(h,t); ev.append(['hs',h,t]); hb.append(h); h+=1
        elif u<.45 and hb: x=hb.pop(rnd.randrange(len(hb))); e.heartbeat_reply(x,t); ev.append(['hr',x,t])
        elif u<.7 and pend and rnd.random()<min(1,.05/slow+.2): x=pend.pop(0); e.reply(x,t,.001); ev.append(['r',x,t])
        else:
            s=rnd.choice([.3,1,3]); z=[rnd.gauss(0,1)*s for _ in range(C)]; b=rnd.choice([.15,.25,1])-rnd.random()*.05; j=b6.decide(z,b,t,{1:e},0); p=e.p_on_time(t,b,3); ev.append(['d',z,b,t]); out.append([j,p])
            if j or rnd.random()<.3: e.sent(i,t); ev.append(['s',i,t]); pend.append(i); i+=1
    traces.append([ds,ev]); exp.append(out)
json.dump(traces,open('/root/wifi/tr.json','w'))
js='''import fs from 'fs';import {Tier,decideB6} from '%spolicy.mjs';const plan=JSON.parse(fs.readFileSync('%splan.json'));const o=[];
for(const [ds,ev] of JSON.parse(fs.readFileSync('/root/wifi/tr.json'))){const e=new Tier(ds=='wisdm'?4800:32000,2e7,.0105,.002,5),r=[];for(const v of ev){if(v[0]=='hs')e.heartbeatSent(v[1],v[2]);else if(v[0]=='hr')e.heartbeatReply(v[1],v[2]);else if(v[0]=='r')e.reply(v[1],v[2]);else if(v[0]=='s')e.sent(v[1],v[2]);else r.push([decideB6(plan.cal[ds],plan.b6[ds],v[1],v[2],v[3],e),e.pOnTime(v[3],v[2],3)])}o.push(r)}console.log(JSON.stringify(o))'''%('/root/wifi/',W)
import shutil; shutil.copy(W+'policy.js','/root/wifi/policy.mjs'); open('/root/wifi/c.mjs','w').write(js)
got=json.loads(subprocess.run(['node','/root/wifi/c.mjs'],capture_output=True,text=True,check=True).stdout)
n=sum(map(len,exp)); bad=sum(a[0]!=b[0] for x,y in zip(exp,got) for a,b in zip(x,y)); mx=max(abs(a[1]-b[1]) for x,y in zip(exp,got) for a,b in zip(x,y)); print('decisions',n,'sent',sum(a[0] for x in exp for a in x),'differ',bad,'max p diff',mx,'mixed p share',sum(0<a[1]<1 for x in exp for a in x)/n)
