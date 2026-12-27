import json,os,numpy as np,sys,collections,csv
R=os.path.expanduser('~/audit/'); sys.path.insert(0,R+'copy/07_Source_Code'); import analysis as A
r=json.load(open(R+'out/stats/results.json')); E=r['exploratory']; L={(x['dataset'],x['condition'],x['policy']):x for x in E['levels']}
H=r['H3']; print('H3',H['primary'],H['check_best_chosen_separately'],'max d_without',max(c['d_without'] for c in H['cells'])); print(' ties by ds',collections.Counter(c['dataset'] for c in H['cells'] if c['without']=='win' and c['with_']=='tie'),'with',collections.Counter(c['with_'] for c in H['cells']))
print('arith max',max(abs(x['estimate']) for x in E['static_vs_arithmetic']),len(E['static_vs_arithmetic']))
for ds in('wisdm','speech'):
    g=[L[ds,f'N{i}','B6']['ota'][0]-L[ds,f'N{i}','B1']['ota'][0] for i in range(1,9)]; print(ds,'gain over local',min(g),max(g)); print('  N1 cloud-local',L[ds,'N1','B3']['ota'][0]-L[ds,'N1','B1']['ota'][0],'N1 late B3',L[ds,'N1','B3']['late_of_sent'])
print('speech N8 B4 sent/late',L['speech','N8','B4']['sent'],L['speech','N8','B4']['late_of_sent'],'B2,B3 late',L['speech','N8','B2']['late_of_sent'],L['speech','N8','B3']['late_of_sent'])
for p in('B1','B2','B3','B6'): print('uci',p,[round(L['ucihar',c,p]['ota'][0]-L['ucihar',c,'B1']['ota'][0],2) for c in('N1','N3','N8')],[round(L['ucihar',c,p].get('sent',0),2) for c in('N1','N3','N8')])
print('uci larger models worse:');P=np.load(R+'out/summaries/test_predictions.npz')
for ds in('ucihar','wisdm','speech'):
    y=np.load(R+f'work/tdata/{ds}_test_meta.npz')['y'];print(' ',ds,[round(100*np.mean([(P[f'{ds}_seed{s}_{t}']==y).mean()-(P[f'{ds}_seed{s}_local']==y).mean() for s in range(1,6)]),2) for t in('edge','cloud')])
print('TAIL');
for q in('remote_p99_ms',):
    for p in('B5b','B5d','B6'): print(p,[round(L[d,c,p][q][0]/1e3,2) for d in('wisdm','speech') for c in('N2','N4','N8')],[round(L[d,c,p]['sent']*L[d,c,p]['late_of_sent']/100,1) for d in('wisdm','speech') for c in('N2','N4','N8')],[round(L[d,c,p]['late_of_sent'],1) for d in('wisdm','speech') for c in('N2','N4','N8')])
print('P99 ratio speech',[round(100*(L['speech',c,'B6']['remote_p99_ms'][0]/L['speech',c,'B5b']['remote_p99_ms'][0]-1),1) for c in('N2','N4','N8')])
bt={(x['dataset'],x['condition'],x['against']):x for x in E['B6_vs_each']}
for ds in('wisdm','speech'): print(ds,'bytes B6 vs B5b %',[round(-bt[ds,f'N{i}','B5b']['byte_saving'][0]) for i in range(1,9)],'vs static saving',[round(max(bt[ds,c,b]['byte_saving'][0] for b in('B2','B3')),1) for c in('N1','N3','N5')])
print('adaptive wins/losses',[(k,round(v['estimate'],2),v['label']) for k,v in bt.items() if k[2] in('B4','B5a','B5c','B5d') and v['label'] in('win','loss')])
print('speech N7 vs static',{b:(round(bt['speech','N7',b]['estimate'],2),[round(z,2) for z in bt['speech','N7',b]['ci95']],bt['speech','N7',b]['label']) for b in('B2','B3')})
print('wins vs best static, 16 cond:',[(d,f'N{i}') for d in('wisdm','speech') for i in range(1,9) if all(bt[d,f'N{i}',b]['label']=='win' for b in(('B1','B2','B3') if 0 else ('B2' if L[d,f'N{i}','B2']['ota'][0]>L[d,f'N{i}','B3']['ota'][0] else 'B3',)))])
print('no fallback B6-B5b loss',[(k[:2],round(v['without_fallback_both']['estimate'],2),v['without_fallback_both']['label']) for k,v in bt.items() if k[2]=='B5b' and v['without_fallback_both']['estimate']<-1])
for d,c in(('wisdm','N2'),('wisdm','N4'),('speech','N2'),('speech','N4'),('speech','N8')):
    nf={p:L[d,c,p]['nofallback'][0] for p in A.POL}; print('  ',d,c,'B6-B1',round(nf['B6']-L[d,c,'B1']['ota'][0],2),'best',max(nf,key=nf.get))
S=[json.loads(l) for l in open(R+'out/summaries/run_summaries.jsonl')]; F=collections.defaultdict(list); cpu=[]
for s in S:
    F[s['dataset'],s['condition'],s['policy']+(s['tag'] or '')].append(s['macro_f1']); cpu.append((max(s['cpu']['edge'],s['cpu']['cloud']),s['run']))
print('macroF1 B6-B5b',{k[:2]:round(100*(np.mean(F[k])-np.mean(F[k[0],k[1],'B5b'])),2) for k in F if k[2]=='B6'}); print('cpu max',max(cpu)); print('H7',r['H7']['worst'],r['H7']['worst_single_run'])
print('ablation',[(x['dataset'],x['condition'],x['variant'],round(x['estimate'],2),[round(z,2) for z in x['ci95']],round(x['byte_change'][0])) for x in E['ablation']])
print('after change N6 B6',[(x['dataset'],[round(v,1) for v in x['late_of_sent']]) for x in E['after_network_change'] if x['condition']=='N6' and x['policy']=='B6'])
for d in('wisdm','speech'): print('harm',d,sorted(round(L[d,f'N{i}','B6']['harmed'],2) for i in range(1,9)),'help>harm',all(L[d,f'N{i}','B6']['helped']>L[d,f'N{i}','B6']['harmed'] for i in range(1,9)))
ig=json.load(open(R+'out/summaries/integrity.json'));print('requests',ig['requests'])
n=[s['requests'] for s in S if s['block']=='confirmatory'];print('req/cell',5*np.mean(n))
