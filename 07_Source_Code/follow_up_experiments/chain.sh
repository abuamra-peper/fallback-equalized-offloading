# tuning, choice, test; safe to start again (finished runs are skipped)
exec 9>/tmp/cr.lock; flock -n 9 || exit 0
cd /root/w/cr/src; C=/mnt/project-files/08_Experiment_Configurations; R=/root/w/cr/runs; echo "$(date) start" >> /root/w/cr/chain.log
for ds in wisdm speech; do mkdir -p $R/tune_$ds; python3 check_environment.py $R/tune_$ds/environment.json >/dev/null && python3 run_block.py /root/w/cr/plans/tuning_$ds.jsonl 7 --base $C/base.json --data-dir /root/w/fdata --models /root/w/final --out $R/tune_$ds >> /root/w/cr/tune_$ds.log 2>&1 || { echo "$(date) tune $ds stopped" >> /root/w/cr/chain.log; exit 1; }; done
if [ ! -e /root/w/cr/plans/test.jsonl ]; then for ds in wisdm speech; do python3 select_tuned.py /root/w/fdata $R/tune_$ds /root/w/cr/tuned_$ds.json || exit 1; done
python3 - <<'P' && python3 cra_plans.py /root/w/cr/plans /root/w/cr/tuned_cra.json || exit 1
import json
T=json.load(open("/mnt/project-files/10_Tuning/tuned.json")); D={d:{"B6":T[d]["B6"],**json.load(open(f"/root/w/cr/tuned_{d}.json"))[d]} for d in("wisdm","speech")}; json.dump(D,open("/root/w/cr/tuned_cra.json","w"),indent=1)
P
fi
mkdir -p $R/test; python3 check_environment.py $R/test/environment.json >/dev/null && python3 run_block.py /root/w/cr/plans/test.jsonl 0 --test --tuned /root/w/cr/tuned_cra.json --base $C/base.json --data-dir /root/w/tdata --models /root/w/final --out $R/test >> /root/w/cr/test.log 2>&1 && touch $R/all_done; echo "$(date) end" >> /root/w/cr/chain.log
