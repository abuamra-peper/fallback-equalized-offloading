# Final runs: integrity check and descriptive summaries

**Results are emulated**, measured on the emulated network with real models, real TCP connections and real queues. December 25, 2026.
**These are descriptive means over five runs per cell. They are not hypothesis tests.** The tests are in `10_Statistical_Analysis/README.md`. No claim of "better" or "worse" should be taken from this file.

## Integrity (checked before any accuracy was computed)

| Check | Result |
|---|---|
| Runs planned, finished, repeated | 955, 955, 0 |
| Failed or invalid runs | 0 |
| Chain interruptions | 0 (one start, December 23, 21:04 Saudi time) |
| Settings of each run match the frozen list | all 955 |
| Same requests and same network schedule for every policy in a cell | all 95 cells (dataset x condition x seed) |
| Server answers equal to running the model directly | 1,263,787 of 1,263,787 |
| Local answers equal to running the model directly | 2,708,848 of 2,708,848 |
| Generator lateness, worst P99 of any run | 2.70 ms (limit 5 ms) |
| Decision time, worst P99 of any run | 0.55 ms |
| Packets lost by the emulator itself | 0 |

**Emulator lateness was higher in some runs than in the acceptance test.** Packets left the emulator late by more than 1 ms at P99 in 49 of 955 runs. The worst run had 2.7 ms at P99 (`ucihar_N3_B4_s5`), against 0.38 ms in the acceptance test. Over all runs, 0.24% of packets were more than 1 ms late. Isolated packets were later: 114 runs had at least one packet over 5 ms late, 24 had one over 10 ms, and the largest was 43.7 ms (`speech_N6_B6.raw_confidence_s3`). The P99 stays inside the 5 ms acceptance limit and is not a reason for repetition under protocol Section 11, so no run was repeated. The paper should state it.

## Files

- `integrity.json`: the check above. `run_summaries.jsonl`: all outcomes of each of the 860 policy runs. `oracle.jsonl`: oracle for each of the 95 cells.
- `test_predictions.npz`: class given by every model to every test item. `runs.sha256`: hashes of all run files.
- Made by `07_Source_Code/finalize_runs.py`. B1 is computed from the logged local answers, averaged over the B2 runs.

## Known limits to carry into the paper

- Each configuration was tuned with one 120 s mixed run, and several tuned values lie at the edge of the tried range (list in protocol Section 14).
- Every run seed uses its own model seed, so differences between seeds mix training and network variation. On WISDM, B6 with seed 4 is 0.4 to 1.0 points below the best other adaptive policy in most conditions, while the other four seeds are mostly level or above.
- The speech test set has 271 groups of identical clips, none with conflicting labels and none shared between speakers.

### On-time accuracy with the local fallback (%)

| Dataset | Condition | B1 | B2 | B3 | B4 | B5a | B5b | B5c | B5d | B6 | Oracle |
|---|---|---|---|---|---|---|---|---|---|---|---|
| wisdm | N1 | 75.06 | 78.55 | 79.88 | 80.36 | 79.88 | 80.41 | 80.33 | 80.41 | 80.27 | 87.07 |
| wisdm | N2 | 74.75 | 77.25 | 77.81 | 78.96 | 78.35 | 79.09 | 78.73 | 78.65 | 79.13 | 86.88 |
| wisdm | N3 | 75.15 | 78.69 | 78.24 | 77.53 | 79.47 | 79.67 | 77.45 | 79.90 | 79.85 | 86.29 |
| wisdm | N4 | 75.09 | 76.86 | 77.16 | 77.39 | 76.55 | 76.94 | 77.21 | 76.50 | 77.44 | 83.18 |
| wisdm | N5 | 74.72 | 78.28 | 79.35 | 79.74 | 79.09 | 79.33 | 79.36 | 78.37 | 79.72 | 86.55 |
| wisdm | N6 | 75.13 | 78.29 | 78.99 | 79.58 | 78.83 | 79.40 | 79.35 | 78.98 | 79.44 | 86.41 |
| wisdm | N7 | 75.18 | 78.74 | 79.97 | 80.53 | 79.97 | 80.59 | 80.50 | 80.46 | 80.44 | 87.29 |
| wisdm | N8 | 75.08 | 75.20 | 75.37 | 79.76 | 78.13 | 79.70 | 79.24 | 79.25 | 79.93 | 87.15 |
| speech | N1 | 93.91 | 95.60 | 96.16 | 95.60 | 96.16 | 96.22 | 96.23 | 95.71 | 96.22 | 97.69 |
| speech | N2 | 93.66 | 94.11 | 94.04 | 94.32 | 94.17 | 94.44 | 94.28 | 94.44 | 94.46 | 96.67 |
| speech | N3 | 94.04 | 95.79 | 95.05 | 95.80 | 95.78 | 95.82 | 94.80 | 95.75 | 95.82 | 97.36 |
| speech | N4 | 94.14 | 94.16 | 94.13 | 94.52 | 94.46 | 94.58 | 94.60 | 94.63 | 94.79 | 96.26 |
| speech | N5 | 93.91 | 95.79 | 95.93 | 95.81 | 95.91 | 95.93 | 95.80 | 95.30 | 95.97 | 97.62 |
| speech | N6 | 94.20 | 95.93 | 96.13 | 95.91 | 96.10 | 96.14 | 96.21 | 95.92 | 96.17 | 97.77 |
| speech | N7 | 93.69 | 94.82 | 95.03 | 95.35 | 95.20 | 95.85 | 95.97 | 95.46 | 95.96 | 97.64 |
| speech | N8 | 93.97 | 93.97 | 93.97 | 93.97 | 93.97 | 94.37 | 93.97 | 94.74 | 94.50 | 95.29 |
| ucihar | N1 | 95.42 | 94.21 | 93.74 | 95.44 | 95.42 | 95.17 | 94.96 | 95.34 | 95.40 | 97.06 |
| ucihar | N3 | 95.48 | 94.13 | 94.45 | 95.48 | 95.48 | 95.33 | 95.28 | 95.46 | 95.46 | 97.01 |
| ucihar | N8 | 95.45 | 94.88 | 94.75 | 95.35 | 95.45 | 95.13 | 94.95 | 95.32 | 95.42 | 97.01 |

### On-time accuracy without a fallback (%)

| Dataset | Condition | B1 | B2 | B3 | B4 | B5a | B5b | B5c | B5d | B6 |
|---|---|---|---|---|---|---|---|---|---|---|
| wisdm | N1 | 75.06 | 78.55 | 79.88 | 80.36 | 79.88 | 80.41 | 80.33 | 80.41 | 80.27 | 
| wisdm | N2 | 74.75 | 45.89 | 46.01 | 74.16 | 73.28 | 77.62 | 71.73 | 78.20 | 76.27 | 
| wisdm | N3 | 75.15 | 78.69 | 50.20 | 65.83 | 76.57 | 78.27 | 58.52 | 79.85 | 78.52 | 
| wisdm | N4 | 75.09 | 42.38 | 35.14 | 65.79 | 65.09 | 74.59 | 60.61 | 75.76 | 70.75 | 
| wisdm | N5 | 74.72 | 76.07 | 72.74 | 77.15 | 73.50 | 77.72 | 73.14 | 77.89 | 77.27 | 
| wisdm | N6 | 75.13 | 67.54 | 67.87 | 76.62 | 76.64 | 78.72 | 77.30 | 78.60 | 78.70 | 
| wisdm | N7 | 75.18 | 78.74 | 79.97 | 80.53 | 79.97 | 80.59 | 80.50 | 80.46 | 80.44 | 
| wisdm | N8 | 75.08 | 7.78 | 7.94 | 77.31 | 64.54 | 78.01 | 71.52 | 79.10 | 78.09 | 
| speech | N1 | 93.91 | 95.60 | 96.15 | 95.60 | 96.16 | 96.22 | 96.23 | 95.71 | 96.22 | 
| speech | N2 | 93.66 | 22.66 | 20.35 | 70.36 | 88.77 | 93.45 | 81.69 | 93.84 | 90.49 | 
| speech | N3 | 94.04 | 95.79 | 43.98 | 95.80 | 95.69 | 95.56 | 83.30 | 95.75 | 95.56 | 
| speech | N4 | 94.14 | 0.77 | 0.95 | 69.57 | 86.82 | 93.28 | 81.91 | 93.97 | 89.12 | 
| speech | N5 | 93.91 | 91.02 | 82.48 | 93.93 | 89.87 | 94.64 | 91.19 | 94.86 | 94.23 | 
| speech | N6 | 94.20 | 80.80 | 80.22 | 91.80 | 93.60 | 95.68 | 93.09 | 95.73 | 95.38 | 
| speech | N7 | 93.69 | 61.51 | 56.27 | 95.32 | 88.75 | 95.84 | 95.93 | 95.46 | 95.88 | 
| speech | N8 | 93.97 | 0.00 | 0.00 | 61.34 | 86.92 | 93.60 | 76.80 | 94.34 | 89.37 | 
| ucihar | N1 | 95.42 | 94.21 | 93.74 | 95.44 | 95.42 | 95.17 | 94.96 | 95.34 | 95.40 | 
| ucihar | N3 | 95.48 | 94.13 | 59.66 | 95.48 | 95.48 | 95.13 | 92.82 | 95.46 | 95.46 | 
| ucihar | N8 | 95.45 | 41.32 | 37.95 | 95.35 | 95.45 | 95.12 | 94.85 | 95.32 | 95.42 | 

### Bytes on the wire per request

| Dataset | Condition | B1 | B2 | B3 | B4 | B5a | B5b | B5c | B5d | B6 |
|---|---|---|---|---|---|---|---|---|---|---|
| wisdm | N1 | 0 | 5278 | 5278 | 2170 | 5277 | 2371 | 3325 | 1924 | 2380 | 
| wisdm | N2 | 0 | 6180 | 6127 | 2241 | 4216 | 2074 | 3081 | 1495 | 2278 | 
| wisdm | N3 | 0 | 5278 | 5276 | 2175 | 5278 | 2323 | 3320 | 1923 | 2213 | 
| wisdm | N4 | 0 | 6179 | 6100 | 2528 | 3386 | 1284 | 3175 | 776 | 2097 | 
| wisdm | N5 | 0 | 5581 | 5576 | 2319 | 5466 | 2389 | 3487 | 1384 | 2467 | 
| wisdm | N6 | 0 | 5628 | 5572 | 2423 | 4691 | 2074 | 3159 | 1597 | 2197 | 
| wisdm | N7 | 0 | 5279 | 5277 | 2183 | 5277 | 2379 | 3326 | 1929 | 2397 | 
| wisdm | N8 | 0 | 5644 | 5633 | 2181 | 4502 | 2274 | 3211 | 1638 | 2324 | 
| speech | N1 | 0 | 33932 | 33931 | 13339 | 33932 | 7649 | 8029 | 6262 | 8981 | 
| speech | N2 | 0 | 27896 | 28497 | 15827 | 12248 | 3030 | 10659 | 2843 | 5892 | 
| speech | N3 | 0 | 33932 | 33921 | 13240 | 33931 | 7298 | 7913 | 6187 | 8340 | 
| speech | N4 | 0 | 25346 | 24961 | 15885 | 10457 | 2077 | 9423 | 2112 | 6655 | 
| speech | N5 | 0 | 35846 | 35863 | 13973 | 34301 | 6596 | 8425 | 3911 | 8838 | 
| speech | N6 | 0 | 34897 | 35112 | 14054 | 28707 | 6275 | 8532 | 4979 | 7925 | 
| speech | N7 | 0 | 39904 | 39754 | 13260 | 26651 | 6904 | 8068 | 6237 | 9004 | 
| speech | N8 | 0 | 7062 | 7411 | 7329 | 3438 | 1066 | 7617 | 1974 | 4408 | 
| ucihar | N1 | 0 | 5085 | 5085 | 242 | 30 | 272 | 432 | 247 | 74 | 
| ucihar | N3 | 0 | 5085 | 5084 | 246 | 30 | 280 | 437 | 251 | 76 | 
| ucihar | N8 | 0 | 5108 | 5101 | 248 | 30 | 276 | 438 | 233 | 74 | 

### Ablation (means over five runs)

| Dataset | Condition | Measure | full | two_tiers | no_byte_cost | mean_latency | no_deadline | raw_confidence |
|---|---|---|---|---|---|---|---|---|
| speech | N2 | On-time accuracy (%) | 94.46 | 94.51 | 94.26 | 94.52 | 94.24 | 94.42 |
| speech | N2 | Bytes per request | 5892 | 5458 | 13953 | 4928 | 11870 | 11373 |
| speech | N6 | On-time accuracy (%) | 96.17 | 95.81 | 96.16 | 96.11 | 96.21 | 96.17 |
| speech | N6 | Bytes per request | 7925 | 6909 | 23080 | 7637 | 9501 | 20322 |
| wisdm | N2 | On-time accuracy (%) | 79.13 | 78.58 | 79.04 | 79.05 | 78.82 | 79.02 |
| wisdm | N2 | Bytes per request | 2278 | 1966 | 2442 | 2101 | 2472 | 2762 |
| wisdm | N6 | On-time accuracy (%) | 79.44 | 78.97 | 79.44 | 79.18 | 79.54 | 79.44 |
| wisdm | N6 | Bytes per request | 2197 | 1814 | 2333 | 2081 | 2650 | 2783 |

**Correction, December 25:** the field `ota_arithmetic` was removed from `run_summaries.jsonl`. It counted replies that never arrived as wrong model answers, so it was too low wherever replies were lost. No other number used it. The correct comparison is in `10_Statistical_Analysis/exploratory_static_vs_arithmetic.csv`.
