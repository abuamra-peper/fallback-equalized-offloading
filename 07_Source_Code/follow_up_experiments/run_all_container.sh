# follow-up batches after CR-A; safe to start again (finished runs are skipped)
exec 8>/tmp/cr2.lock; flock -n 8 || exit 0
W=/root/w/cr; R=$W/runs2; PL=$W/plans2; C=/mnt/project-files/08_Experiment_Configurations; OLD=/mnt/project-files/10_Tuning/tuned.json; log(){ echo "$(date) $*" >> $W/chain2.log; }
until [ -e $W/runs/all_done ]; do sleep 60; done
cd $W/src_follow; mkdir -p $R; log start
block(){ mkdir -p $R/$1; python3 check_environment.py $R/$1/environment.json >/dev/null && python3 run_block.py $PL/$1.jsonl "${@:2}" --base $C/base.json --models /root/w/final --out $R/$1 >> $W/$1.log 2>&1 || { log "$1 stopped"; exit 1; }; log "$1 done"; }
if [ ! -e $R/smoke/ok ]; then mkdir -p $R/smoke; for x in 'UGSI {"tau0":0.2,"b_min":1,"tier":1}' 'UGSIP {"tau0":0.2,"b_min":1,"tier":1}' 'CHEN {"bins":10,"window":10,"n_max":10}' 'B6E {"tau":3,"cost":0.005}'; do set -- $x
  python3 run.py --base $C/base.json --models /root/w/final --out $R/smoke --data-dir /root/w/fdata --dataset speech --condition N2 --policy $1 --params "$2" --seed 900 --set '{"measure_s":20}' >> $R/smoke/out.txt 2>&1 || { log smoke failed; exit 1; }; done
  [ "$(grep -c '"valid": true' $R/smoke/out.txt)" = 4 ] && touch $R/smoke/ok || { log smoke invalid; exit 1; }; fi
for b in a b c d; do
  # hours needed by the whole batch at 131 s per run (tuning + tests at most); batches c and d must end before 03:00 Saudi time on December 29
  case $b in c) H=5.2;; d) H=2.2;; *) H=0;; esac
  if [ $H != 0 ] && [ ! -e $R/tuning_$b ] && python3 -c "import time,sys; sys.exit(0 if time.time()+$H*3600 < 1798502400 else 1)"; then :; elif [ $H != 0 ] && [ ! -e $R/tuning_$b ]; then log "batch $b dropped for time"; continue; fi
  block tuning_$b 7 --data-dir /root/w/fdata
  if [ ! -e $PL/test_$b.jsonl ]; then python3 $W/choose.py $b $R/tuning_$b $W/tuned_$b.json >> $W/choose.log 2>&1 && python3 follow_plans.py $PL test $b $W/tuned_$b.json $OLD >> $W/choose.log 2>&1 || { log "choice $b failed"; exit 1; }; fi
  [ -s $PL/test_$b.jsonl ] && block test_$b 0 --test --tuned $W/tuned_$b.json --data-dir /root/w/tdata
done; touch $R/all_done; log end
