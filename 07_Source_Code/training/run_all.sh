#!/bin/bash
# Train everything, 4 models at a time, seed 1 first and BC-ResNet-1 last. Finished parts are skipped; interrupted ones resume.
# Usage: run_all.sh CODE_DIR DATA_DIR PART_DIR BACKUP_DIR
cd "$1"; export D=$2 O=$3 B=$4 PY=${PY:-python}; mkdir -p "$O" "$B"
one(){ n=$1_$2_$3_$4; [ -s "$O/$n.pt" ] && exit 0; $PY train_part.py $1 $2 $3 $4 "$D" "$O" >> "$O/$n.log" 2>&1 && cp "$O/$n.pt" "$O/$n.log" "$B/" || echo "FAILED $n" >> "$O/failures.txt"; }; export -f one
{ for s in 1 2 3 4 5; do
    echo speech cloud $s final
    for t in cloud edge local local-small; do for p in final 0 1 2 3 4; do echo wisdm $t $s $p; done; [ $t != cloud ] && echo speech $t $s final; done
    for t in cloud edge local; do for p in final 0 1 2 3 4; do echo ucihar $t $s $p; done; done
  done; for s in 1 2 3 4 5; do echo speech local-BC $s final; done; } | xargs -P "${JOBS:-4}" -L1 bash -c 'one "$@"' _
echo done >> "$O/finished.txt"
