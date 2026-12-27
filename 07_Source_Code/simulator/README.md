# Simulator (all output is simulated)

`netsim.c` models links, TCP and servers. `simulate.py` runs the testbed's own policies and estimator on it. From this folder, with `P=../..`. `TESTDATA` must hold the test inputs **and the calibration files** (step 1 in `../README.md`). `RUNS` and `SUMMARIES` are `$P/09_Raw_Experimental_Results` and its `summaries/` folder.

    export PYTHONPATH=..:.
    gcc -O2 -shared -fPIC -o netsim.so netsim.c -lm
    python3 answers.py $P/models TESTDATA $P/10_Tuning SUMMARIES TABLES      # look-up tables, about 10 min
    python3 validate.py RUNS TESTDATA TABLES TABLES                          # check against the emulator, 15 s
    python3 check_latency.py RUNS TESTDATA TABLES OUT.json                   # reply times, descriptive: poor under congestion
    python3 mapruns.py map TESTDATA TABLES $P/10_Tuning/tuned.json $P/08_Experiment_Configurations/base.json map.jsonl      # about 45 min on 4 cores
    python3 mapruns.py sensitivity TESTDATA TABLES $P/10_Tuning/tuned.json $P/08_Experiment_Configurations/base.json sensitivity.jsonl
    python3 mapreport.py map.jsonl sensitivity.jsonl TABLES/validation.json OUT
