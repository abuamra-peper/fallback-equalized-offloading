# batch f: B6C on WISDM, after batch e; safe to start again
exec 6>/tmp/cr4.lock; flock -n 6 || exit 0
W=/root/w/cr; R=$W/runs2; PL=$W/plans2; C=/mnt/project-files/08_Experiment_Configurations; log(){ echo "$(date) $*" >> $W/chain4.log; }
sysctl -qw net.ipv4.tcp_congestion_control=bbr; until [ -e $R/all_done_e ]; do sleep 20; done; cd $W/src_b6c; log start
block(){ mkdir -p $R/$1; python3 check_environment.py $R/$1/environment.json >/dev/null && python3 run_block.py $PL/$1.jsonl "${@:2}" --base $C/base.json --models /root/w/final --out $R/$1 >> $W/$1.log 2>&1 || { log "$1 stopped"; exit 1; }; log "$1 done"; }
block tuning_f 7 --data-dir /root/w/fdata
[ -e $PL/test_f.jsonl ] || python3 b6c_plans.py test $PL/test_f.jsonl $R/tuning_f $W/tuned_e.json $W/tuned_f.json >> $W/choose.log 2>&1 || { log "choice f failed"; exit 1; }
[ -s $PL/test_f.jsonl ] && block test_f 0 --test --tuned $W/tuned_f.json --data-dir /root/w/tdata
touch $R/all_done_f; log end
