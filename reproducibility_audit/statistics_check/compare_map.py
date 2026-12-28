"""Compares map_real.jsonl with the stored simulated tables. Run where 10_Statistical_Analysis/ and map_real.jsonl are both in the current folder."""
import json,csv,collections
P='10_Statistical_Analysis/simulated_map/'
R=[json.loads(l) for l in open('map_real.jsonl')]
fz={}
for n in('map','sensitivity'):
    for r in csv.DictReader(open(P+n+'_simulated.csv')): 
        if r['dataset']=='wisdm' and r['local']=='local': fz[(n,float(r['device_time_s']))+((r['condition'],) if n!='map' else tuple(float(r[k]) for k in('rate','delay','loss','load')))+(r['deadline'],)]=r
cnt=collections.defaultdict(lambda:[collections.Counter(),collections.Counter()]); out=[]; mx=0;chg=0;tot=0
for r in R:
    n='sensitivity' if 'condition' in r else 'map'
    for dl,x in r['results'].items():
        k=(n,r['device_time_s'])+((r['condition'],) if n!='map' else tuple(float(r[q]) for q in('rate','delay','loss','load')))+(dl,); f=fz[k]
        for c in('offload_vs_local','B6_vs_local','B6_vs_best_static','B6_vs_best_offload','B5b_vs_best_static','B6_vs_B5b','B6_vs_B5b_nofb'):
            assert abs(float(f[c])-x[c]['d'])<1e-9,(k,c); tot+=1
            mx=max(mx,abs(float(f[c+'_low'])-x[c]['ci'][0]),abs(float(f[c+'_high'])-x[c]['ci'][1]))
            if f[c+'_label']!=x[c]['label']: chg+=1; (n!='map') and out.append((k,c,f[c+'_label'],x[c]['label'],x[c]['d'],x[c]['ci'],f[c+'_low']))
            if n=='map' and dl!='all': cnt[c][0][f[c+'_label']]+=1; cnt[c][1][x[c]['label']]+=1
o=dict(simulated=True,points=len(R),comparisons=tot,labels_changed=chg,max_change_of_a_limit=mx,map_by_deadline={c:dict(frozen=dict(a),real_people=dict(b)) for c,(a,b) in cnt.items()},sensitivity_labels_changed=out)
json.dump(o,open('map_real_people.json','w'),indent=1); print(json.dumps(o))
