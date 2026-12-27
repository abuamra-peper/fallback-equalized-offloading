import torch,sys,os,glob,numpy as np
for f in sorted(glob.glob(sys.argv[1]+'/*.pt')):
    a=torch.load(f,weights_only=False); b=torch.load(sys.argv[2]+'/'+os.path.basename(f),weights_only=False)
    print(os.path.basename(f),'weights identical',all(torch.equal(a['state'][k],b['state'][k]) for k in a['state']),'logits identical',np.array_equal(a['logits'],b['logits']),'max logit diff',float(abs(a['logits']-b['logits']).max()),'same answers %',100*float((a['logits'].argmax(1)==b['logits'].argmax(1)).mean()),'acc',a['rec']['held_out_acc'],b['rec']['held_out_acc'],a['rec']['secs'])
