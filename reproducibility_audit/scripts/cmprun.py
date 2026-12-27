# rerun against original, run by run: same requests and network schedule? how far apart are the outcomes?
import sys,os,json,numpy as np
R=os.path.expanduser('~/audit/'); sys.path.insert(0,R+'copy/07_Source_Code'); import metrics
O=R+'copy/09_Raw_Experimental_Results/'; N=R+'out/rerun/'; D=R+'copy/tdata'; rows=[]
S={}
for l in open(R+'out/summaries/run_summaries.jsonl'): s=json.loads(l); S.setdefault((s['dataset'],s['condition'],s['policy']+s['tag']),[]).append(s)
for b in('confirmatory','no_gain','ablation','oracle_probes'):
    for l in open(R+f'rerun_{b}.jsonl'):
        x=json.loads(l); n=f"{b}/{x['dataset']}_{x['condition']}_{x['policy']}{x.get('tag','')}_s{x['seed']}"
        if not os.path.exists(N+n+'.device.npz'): print('missing',n); continue
        w0,w1=np.load(O+n+'.workload.npz'),np.load(N+n+'.workload.npz'); same=all(np.array_equal(w0[k],w1[k]) for k in w0.files); sch=open(O+n+'.schedule.txt').read()==open(N+n+'.schedule.txt').read(); e0,e1=[json.load(open(p+n+'.emulator.json')) for p in(O,N)]
        r=dict(run=n,same_requests=same,same_network=sch,egress_p99_us=[e0['egress_late_us']['p99'],e1['egress_late_us']['p99']])
        if x['policy']=='PROBE':
            q=[]
            for p in(O,N): d=np.load(p+n+'.device.npz')['probes']; q.append([[round(float(v),1) for v in np.nanpercentile(1e3*(d[d[:,1]==j][:,2]-d[d[:,1]==j][:,0]),(50,99))] for j in(1,2)])
            r['probe_ms']=q
        else:
            a,z=metrics.summary(O+n,D),metrics.summary(N+n,D); (_,_,ra),(_,_,rz)=metrics.load(O+n,D),metrics.load(N+n,D)
            spread=[s['ota'] for s in S[x['dataset'],x['condition'],x['policy']+x.get('tag','')]]
            r.update(ota=[100*a['ota'],100*z['ota']],nofb=[100*a['ota_nofallback'],100*z['ota_nofallback']],sent=[100*a['sent_share'],100*z['sent_share']],late=[100*(a['late_share'] or 0),100*(z['late_share'] or 0)],bytes=[a['wire_bytes_per_request'],z['wire_bytes_per_request']],p50=[a['remote_ms'][0],z['remote_ms'][0]],p99=[a['remote_ms'][2],z['remote_ms'][2]],decide_p99_ms=[a['decision_us'][2]/1e3,z['decision_us'][2]/1e3],same_decision=float((ra['tier']==rz['tier']).mean()*100),local_pred_differ=int((ra['local_pred']!=rz['local_pred']).sum()),seed_sd=100*float(np.std(spread,ddof=1)))
        rows.append(r)
json.dump(rows,open(R+'out/rerun_comparison.json','w'),indent=1)
f=lambda v:f'{v[0]:.2f}>{v[1]:.2f}'
for r in rows:
    print(r['run'],'req',r['same_requests'],'net',r['same_network'],'egr',r['egress_p99_us'],*( [f"ota {f(r['ota'])} nofb {f(r['nofb'])} sent {f(r['sent'])} late {f(r['late'])} bytes {r['bytes'][1]/r['bytes'][0]-1:+.2%} p50 {r['p50'][0]:.1f}>{r['p50'][1]:.1f} p99 {r['p99'][0]:.0f}>{r['p99'][1]:.0f} dec {f(r['decide_p99_ms'])} samedec {r['same_decision']:.1f} seedSD {r['seed_sd']:.2f}"] if 'ota' in r else [r['probe_ms']]))
P=[r for r in rows if 'ota' in r]; d=lambda k:np.abs([r[k][1]-r[k][0] for r in P]); rel=lambda k:np.abs([r[k][1]/r[k][0]-1 for r in P])
for k in('ota','nofb','sent','late'): print(k,'abs diff mean',d(k).mean().round(3),'max',d(k).max().round(3))
for k in('bytes','p50','p99'): print(k,'rel diff mean',rel(k).mean().round(4),'max',rel(k).max().round(4))
T={r['run']:r for r in P}
