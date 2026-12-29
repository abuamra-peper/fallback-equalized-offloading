# batch e: B6E tuned with the budget of CHEN; safe to start again (finished runs are skipped)
exec 6>/tmp/cr3.lock; flock -n 6 || exit 0
W=/root/w/cr; R=$W/runs2; PL=$W/plans2; C=/mnt/project-files/08_Experiment_Configurations; log(){ echo "$(date) $*" >> $W/chain3.log; }
sysctl -qw net.ipv4.tcp_congestion_control=bbr; cd $W/src_follow; log start
block(){ mkdir -p $R/$1; python3 check_environment.py $R/$1/environment.json >/dev/null && python3 run_block.py $PL/$1.jsonl "${@:2}" --base $C/base.json --models /root/w/final --out $R/$1 >> $W/$1.log 2>&1 || { log "$1 stopped"; exit 1; }; log "$1 done"; }
block tuning_e 7 --data-dir /root/w/fdata
[ -e $PL/test_e.jsonl ] || python3 b6e_plans.py test $PL/test_e.jsonl $R/tuning_e $W/tuned_a.json $W/tuned_e.json >> $W/choose.log 2>&1 || { log "choice e failed"; exit 1; }
[ -s $PL/test_e.jsonl ] && block test_e 0 --test --tuned $W/tuned_e.json --data-dir /root/w/tdata
touch $R/all_done_e; log end
