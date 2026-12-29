# 15 Reproducibility README

**Audit date:** December 25, 2026 (brought forward from December 30). **Audited:** `13_IEEE_Manuscript.pdf`, SHA-256 starting `98750be3` (later edited to `b8450fbd`: I compared the two LaTeX texts, and no checked number changed), and the source folder after the corrections listed in Section 5.
**Who did it:** a separate Claude thread of this project, on another cloud machine. This is an internal check, not an independent replication by another group.

## 1. Result

**Every number checked in the paper can be regenerated from the raw logs, and no wrong number was found.** A sample of repeated network runs came out close to the originals, but not identical, as expected from runs in real time.

| Step | Scope | Outcome |
|---|---|---|
| Raw logs unchanged | 7,644 files | All hashes match |
| Frozen code, run lists, parameters | 41 files | All hashes match, before and after the corrections |
| Public datasets downloaded again | 3 archives | SHA-256 equals `05_Dataset_Manifest.md` |
| Unit tests | 38, then 41 after the corrections | All pass |
| Calibration refitted from held-out predictions | 15 files | Identical values |
| Tuned parameters chosen again from the tuning logs | 540 runs | Identical scores and choices |
| Every logged answer against a direct model run | 1,263,787 server and 2,708,848 local answers | No difference |
| Run summaries and oracle | 860 and 95 rows | Identical files |
| Statistical analysis (Section 10 of the protocol) | 10 files | Identical files, byte for byte |
| Figures 2 and 3, Table V | | Same picture at 100 dpi; same table values |
| Simulator check against the emulator | 128 cells | Identical file |
| Simulated map | **486 of 1,620 points**: all those behind Fig. 3 and the paper's claim on a larger local speech model at the main device time | Identical values |
| Simulated device-time sensitivity | All 64 points | Identical values |
| Margin recount and smaller payloads (Sections VI-A and VI-F) | All | Identical output |
| Emulated runs repeated | **23 of 955** | Close, see Section 2 |
| Models trained again | **4 of 235** training runs (WISDM local and edge, UCI-HAR local and cloud; seed 1, fold 0) | Weights identical bit for bit |

**Follow-up experiments, checked on December 28 and 29, 2026.** These runs are exploratory and were planned after the main results were known. No follow-up run was repeated.

| Step | Scope | Outcome |
|---|---|---|
| Frozen code, run lists, parameters, checked again | 41 files | All hashes match |
| Raw logs, tuning logs and models of the main experiments | All, against the copy uploaded on December 27 | No file changed |
| Planned runs present and valid, checked from the logs | 1,071 runs (380 tuning, 691 test) | All present, all valid |
| Same requests and same network as the original runs | 691 test runs | Identical |
| Every logged answer against a direct model run | 635,368 server and 2,174,306 local answers | No difference |
| Parameters chosen again from the tuning logs | All eight batches | Identical scores and choices |
| Follow-up analysis | 7 folders, `differences.csv` and `levels.csv` | Identical values |
| Follow-up table in the paper | All 8 rows (version of December 29) | Matches |
| Unit tests | 41 original, 15 new | All pass |
| Wi-Fi test: results recomputed from the raw files, and compared with the paper | First run and repeat, 3,840 requests | Identical files; the numbers in the paper match |
| Wi-Fi test: code and plan logged before the first run | 6 files | Hash matches the protocol entry; plan and input samples rebuilt identically |
| Bootstrap, correction and tie rule of the main analysis | 32 tests, 48 cells | No confirmatory verdict changes; one coding error found, see `reproducibility_audit/statistics_check/README.md` |

## 2. Repeated emulated runs

Nineteen runs were drawn at random before any was repeated: one per main dataset and condition, plus one UCI-HAR, one ablation and one oracle probe run. Four B6 runs under limited capacity were then added by choice, because the paper is about B6. All 23 were valid at the first attempt, with the same requests and the same network schedule as the originals.

| Measure (22 policy runs) | Mean absolute difference | Largest |
|---|---|---|
| On-time accuracy with fallback | 0.06 points | 0.53 points (`wisdm_N5_B5c_s3`) |
| On-time accuracy without fallback | 0.20 points | 1.40 points (same run) |
| Requests sent | 0.17 points | 1.59 points |
| Late share of sent requests | 0.88 points | 4.13 points (`speech_N4_B6_s5`) |
| Bytes per request | 0.9% | 6.0% |
| P99 of remote latency (21 runs) | 2.2% | 9.6% |

- On-time accuracy differed by at most 0.15 points in 21 of 22 runs. In the other one, the difference was larger than the spread between the five original seeds (0.27 points).
- In `wisdm_N6_B5c_s2` the P99 is not comparable: in the original, more than 1% of replies never came; in the repeat the P99 was 32.9 s.
- The P99 decision time was at most 0.24 ms per run, against the limit of 1 ms.
- Runs with loss, background traffic or outages vary most, because small timing changes alter which packets are dropped.
- **Single runs cannot confirm the hypothesis verdicts.** Those rest on the original 955 runs.

Plan, comparison and logs: `reproducibility_audit/`.

## 3. What was not reproduced

- 932 of the 955 emulated runs, and all 540 tuning runs (their logs were re-analysed, not repeated).
- 231 of the 235 training runs, including every Speech Commands model.
- 1,134 of the 1,620 simulated map points: other local model sizes, except the one named above. The paper gives no number from them.
- All 1,071 follow-up runs (their logs were re-analysed, not repeated) and the phone timing.
- The emulator acceptance test and the dataset pilot. The paper's numbers were compared with the stored reports only.
- The literature claims, and the PDF build from the LaTeX source.
- **Another kind of machine.** The audit machine had the same kernel version, BBR and four cores, at a slightly lower clock speed. Results on other hardware, kernels or with CUBIC are unknown.

## 4. How to reproduce

Needed: Linux, root, 4 cores, Python 3.13, gcc, iproute2, and TCP BBR version 1 for the emulated runs. Full commands are in `07_Source_Code/README.md`; the simulator has its own `README.md`. They were followed in an empty folder with new environments, except that the full 35-hour block of runs was replaced by the sample above.

| Goal | Command section | Time on 4 cores |
|---|---|---|
| Tests | Set up | seconds |
| Test inputs from the public archives | Step 1 | under 1 min after download (2.8 GB) |
| Summaries and statistics from our logs | Step 3 | about 8 min |
| Figures 2 and 3, table bodies | Step 5 | seconds |
| Margin recount and payload check | Step 6 | about 1 min |
| Simulator tables, check, sensitivity | `simulator/README.md` | about 11 min |
| Full simulated map | `simulator/README.md` | about 45 min |
| One emulated run | Try one run | 2 min 11 s |
| All emulated runs | Step 2 | about 35 h |
| Training | `training/README.md` | many hours |

The two UCI downloads contain a second zip file inside. Unpack that as well.

Expected results: `integrity.json` reports 955 checked runs and no invalid run, `finalize_runs.py` reports 0 different answers, and the analysis files equal those in `10_Statistical_Analysis/`. Hashes for the test inputs built here:

| File | SHA-256 |
|---|---|
| `wisdm_test_X.npy` | `c2dfc68866da1de998ef82632ea6ce30ba5784ba4bc1cb0fa7d8de9366c2df15` |
| `speech_test_X.npy` | `3d902c671341920869d7d005e360a70704b5fd198e69c917b5fc789827139562` |
| `ucihar_test_X.npy` | `a0972815affe3f0b34301ece2853b74c0c731a22bc7533841e58cead1b33be6a` |

## 5. Problems found in the instructions, all corrected on December 25

With the first version of the READMEs the analysis could not be repeated without reading the code. None of these problems changed a result.

1. The steps for test inputs, calibration files, model folder and test runs were missing.
2. `simulator/answers.py` looked for the tuning logs in the wrong folder and stopped after about 9 minutes.
3. `finalize_runs.py` wrote back the field `ota_arithmetic`, which had been withdrawn as wrong. `metrics.py`, which is frozen, still prints it when run by itself: ignore it.
4. `matplotlib` was in no requirements file.
5. Nothing checked for BBR. `check_environment.py` now does. `run.py` itself does not, so always run the check first.
6. The margin recount and payload scripts had fixed temporary paths. They are now in `07_Source_Code/review/`.
