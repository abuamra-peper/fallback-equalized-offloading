# fixed before any rerun: one confirmatory run per dataset x condition with policy and seed drawn at random, plus one UCI-HAR, one ablation and one probe run
import json,random,os
C=os.path.expanduser('~/audit/copy/08_Experiment_Configurations/'); g=random.Random(15); L=lambda f:[json.loads(l) for l in open(C+f+'.jsonl')]
P=[g.choice([x for x in L('confirmatory') if (x['dataset'],x['condition'])==(d,f'N{c}')]) for d in('wisdm','speech') for c in range(1,9)]
X=dict(confirmatory=P,no_gain=[g.choice(L('no_gain'))],ablation=[g.choice(L('ablation'))],oracle_probes=[g.choice(L('oracle_probes'))])
for k,v in X.items():
    open(os.path.expanduser(f'~/audit/rerun_{k}.jsonl'),'w').write(''.join(json.dumps(x)+'\n' for x in v))
    for x in v: print(k,x['dataset'],x['condition'],x['policy']+x.get('tag',''),x['seed'])
