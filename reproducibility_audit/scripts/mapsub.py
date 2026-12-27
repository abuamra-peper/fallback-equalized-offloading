# runs mapruns.point unchanged on chosen points only: main local model (both datasets) and the large speech model at the main device time
import sys,os,json,random; S=os.path.expanduser('~/audit/copy/07_Source_Code/simulator'); sys.path[:0]=[S+'/..',S]
from concurrent.futures import ProcessPoolExecutor,as_completed
import mapruns as M
R=os.path.expanduser('~/audit/'); P=(R+'copy/tdata',R+'out/sim',R+'copy/10_Tuning/tuned.json',R+'copy/08_Experiment_Configurations/base.json')
if __name__=='__main__':
    J=[j for j in M.plan('map') if j['local']=='local' or (j['dataset']=='speech' and j['local']=='local-large' and j['device_time_s']==.04)]; print(len(J),flush=True)
    with ProcessPoolExecutor(4) as e,open(R+'out/sim/map_sub.jsonl','w') as f:
        for n,r in enumerate(as_completed([e.submit(M.point,j,*P) for j in J])):
            f.write(json.dumps(r.result())+'\n'); f.flush()
    print('MAPDONE')
