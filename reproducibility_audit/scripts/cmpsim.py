import csv,json,sys,collections
def rows(R):
    CMP=("offload_vs_local","B6_vs_local","B6_vs_best_static","B6_vs_best_offload","B5b_vs_best_static","B6_vs_B5b","B6_vs_B5b_nofb"); o=[]
    for r in R:
        for n,x in r['results'].items():
            d={k:r[k] for k in("dataset","local","device_time_s","condition","rate","delay","loss","load") if k in r}; d['deadline']=n
            d.update({f'ota_{p}':v for p,v in x['ota'].items()}); d.update({f'nofb_{p}':v for p,v in x['nofb'].items()}); d.update(best_static=x['best_static'],best_offload=x['best_offload'])
            for c in CMP: d.update({c:x[c]['d'],c+'_low':x[c]['ci'][0],c+'_high':x[c]['ci'][1],c+'_label':x[c]['label']})
            if n=='all':
                for q in('bytes','sent','late'): d.update({f'{q}_{p}':v for p,v in r[q].items()})
            o.append({k:str(v) for k,v in d.items()})
    return o
K=("dataset","local","device_time_s","condition","rate","delay","loss","load","deadline"); key=lambda r:tuple(r.get(k,'') for k in K)
ref={key(r):r for r in csv.DictReader(open(sys.argv[2]))}; new=rows([json.loads(l) for l in open(sys.argv[1])]); bad=n=0
for r in new:
    q=ref[key(r)]
    for k,v in r.items():
        n+=1
        if q[k]!=v: bad+=1; bad<6 and print(key(r),k,v,q[k])
print('cells',len(new),'of',len(ref),'values',n,'different',bad)
C=collections.Counter((r['dataset'],r['local'],r['device_time_s'],c,r[c+'_label']) for r in new if r['deadline']!='all' for c in('B6_vs_best_static','B6_vs_B5b'))
if 'rate' in new[0]:
    for k in sorted(C): print(k,C[k])
