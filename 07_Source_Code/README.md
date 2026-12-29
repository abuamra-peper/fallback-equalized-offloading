# Source code: policies and emulated testbed

Implements protocol v1.0, Sections 6 to 9. The design is in `06_Algorithm_Design.md`. All results from this code are **emulated**.

## Where to look when reviewing

| Question | File |
|---|---|
| Are the policies fair and correct? | `policies.py` (one class per policy, tuning grids at the end) |
| Do all policies see the same information? | `estimator.py` |
| What is learned from development data? | `calibrate.py` |
| Is the same fallback applied to all? | `metrics.py`, function `outcomes` |
| Who waits for the local answer, and how is time counted? | `device.py`, `ARRIVE` and `DECIDE` |
| Are requests identical across policies? | `workload.py` |
| When is a run repeated? | `run.py`, function `validity` |

Other files: `server.py` (edge and cloud), `wire.py` (messages), `features.py` (speech input), `run_block.py` (many runs, resumes), `netemu.c` and `conditions.py` (unchanged copies of the accepted emulator), `prepare_dev_data.py` and `prepare_inputs.py` (inputs), `standin_models.py` (random weights, timing only), `check_environment.py` (machine and TCP check).

## Set up

Python 3.13. Run every command from this folder. `P=..` is the project folder; `DATA`, `TESTDATA`, `RUNS` and `OUT` are folders of your choice.

    apt-get install iproute2 util-linux gcc; pip install -r requirements.txt
    gcc -O2 -o netemu netemu.c -lm
    python3 -m pytest -q tests                      # no root or network emulation needed
    mkdir -p DATA PREP TESTDATA OUT WORK

**TCP congestion control matters.** The reported runs used BBR version 1, the kernel default of our machine. Linux often defaults to CUBIC, which may give different results under loss and congestion. `run.py` neither sets nor records it, so always start runs through the check below. It stops with an error if TCP is not BBR, and it writes what it found to a file.

    modprobe tcp_bbr; sysctl -w net.ipv4.tcp_congestion_control=bbr      # as root, if the check asks for it

## Try one run on development data

    python3 prepare_dev_data.py speech RAW DATA     # see the script header for the other datasets
    python3 prepare_inputs.py speech DATA/speech_dev.npz DATA 1 $P/models/speech/seed1/oof.npz
    python3 check_environment.py OUT/environment.json && python3 run.py --data-dir DATA --models $P/models --out OUT --dataset speech --condition N4 --policy B6 --params '{"tau":3,"cost":0.01}' --seed 900
    python3 metrics.py DATA OUT/*.device.npz        # ignore its field ota_arithmetic: wrong when replies are lost, dropped by finalize_runs.py

## Repeat the final runs on test data

1. **Test inputs and calibration.** Download and unpack the archives in `05_Dataset_Manifest.md`. `RAW_*` is the folder that holds the unpacked archive. Both UCI downloads contain a second zip, which must be unpacked too, so that `RAW_WISDM/wisdm-dataset/` and `RAW_UCIHAR/UCI HAR Dataset/` exist.

       pip install -r training/requirements.txt      # best in a separate environment, only for prep_sensor.py and training
       python3 training/prep_sensor.py wisdm RAW_WISDM PREP --split test
       python3 training/prep_sensor.py ucihar RAW_UCIHAR PREP --split test
       python3 prepare_test_data.py wisdm PREP/wisdm_test.npz TESTDATA
       python3 prepare_test_data.py ucihar PREP/ucihar_test.npz TESTDATA
       python3 prepare_test_data.py speech RAW_SPEECH TESTDATA
       cp $P/10_Tuning/calibration/*.json TESTDATA/      # needed by the runs and by the simulator

2. **Runs**, about 35 hours in total, one at a time. A stopped block continues where it stopped.

       for b in confirmatory no_gain oracle_probes ablation; do mkdir -p RUNS/$b
         python3 check_environment.py RUNS/$b/environment.json && python3 run_block.py $P/08_Experiment_Configurations/$b.jsonl 0 --test --tuned $P/10_Tuning/tuned.json --data-dir TESTDATA --models $P/models --out RUNS/$b || break; done

3. **Results.** To start from our logs, use `$P/09_Raw_Experimental_Results` as `RUNS`.

       python3 finalize_runs.py RUNS $P/08_Experiment_Configurations TESTDATA OUT/summaries $P/models      # integrity check first, then summaries and oracle
       python3 analysis.py RUNS $P/08_Experiment_Configurations TESTDATA OUT/summaries OUT/analysis        # protocol Section 10
       python3 report.py OUT/analysis/results.json OUT/analysis

4. **Simulator:** `simulator/README.md`.
5. **Figures and table bodies of the paper:** `mkdir -p OUT/figures; python3 $P/11_Figures/make_figures.py $P/10_Statistical_Analysis OUT/figures`. Uses Times New Roman or a similar font if installed.
6. **Exploratory checks added for the simulated reviews**, in `review/`:

       python3 review/margin_recount.py RUNS TESTDATA                                                       # verdicts at other margins, independent of analysis.py
       python3 review/compact_inputs.py $P/models TESTDATA $P/09_Raw_Experimental_Results/summaries WORK    # accuracy with smaller payloads
       gcc -O2 -shared -fPIC -o simulator/netsim.so simulator/netsim.c -lm
       python3 review/compact_payload.py TESTDATA $P/10_Tuning WORK $P/08_Experiment_Configurations/base.json      # SIMULATED

## Notes

`run.py` needs root and 4 cores, and nothing else heavy may run at the same time.

## Development and test data

By default the runs use development people. The models have seen those people, so policies and metrics use the logged **out-of-fold** predictions, while the models still run to take real time. `--test` switches to live answers. For tuned policies it also refuses to start unless `--tuned` names a file with exactly those parameters.

## Known issue

**People in the bootstrap.** `analysis.py` (`cube`) and `simulator/mapruns.py` (`point`) size the person axis by the largest person number, not by the number of people. WISDM therefore has 1,651 slots for 15 people and UCI-HAR 25 for 9, so the number of real people varies between resamples. Speech Commands is not affected. Estimates do not change. Interval limits of the emulated runs move by at most 0.17 points, and no confirmatory verdict or H3 label changes; 6 of 628 exploratory labels do. The frozen files keep the original draws. Later analyses (`review/`, `follow_up_experiments/`) draw the real people. Details: `reproducibility_audit/statistics_check/README.md`.

## Follow-up Experiments (exploratory)

`follow_up_experiments/`: policies adapted from ConfRoute, Chen and UGSI, and the wider tuning ranges, added on December 27, 2026, after the confirmatory results. They are not part of the frozen protocol, and the frozen files are unchanged. `make_source.sh` builds the source folder, `chain.sh` and `run_all_container.sh` run the batches (their paths are those of our container), `follow_analysis.py` computes the results and `follow_report.py` writes the tables. Results and limits: `10_Statistical_Analysis/follow_up_experiments/README.md`.

Two batches were added on December 28, 2026, at the lead author's request: **e** tunes B6 limited to local and edge (B6E), and **f** tunes B6 limited to local and cloud (B6C) on WISDM. `b6e_plans.py` and `b6c_plans.py` make the run lists and choose the settings, `chain3.sh` and `chain4.sh` run the batches, and `policies_with_b6c.py` is the `policies.py` of the separate build folder used for batch f only (it adds the policy B6C). `control_check.py` compares repeated control runs with the earlier ones.
