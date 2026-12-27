# Statistical analysis of the final runs

December 25, 2026. Follows protocol Section 10 and the details logged in Section 14 before any test was computed, **but after the descriptive means had been seen**. All results come from an **emulated** network with real models and real TCP traffic. OTA is on-time accuracy; "points" are percentage points of OTA.

## Answer in short

1. **Adaptive placement (B6) beats always staying local, always edge and always cloud by at least 1 point in 2 of 6 capacity-limited cells**, both on WISDM (N2 and N8). It does not on WISDM N4, nor anywhere on Speech Commands, where the gains are real in N4 and N8 but only 0.5 to 0.7 points.
2. **With spare capacity it matches the best static policy within 1 point and saves 55 to 75% of the bytes** in 5 of 6 cells.
3. **It does not beat the strongest adaptive baseline, B5b, in any tested condition.** By the 1-point rule all six comparisons are ties, and B6 sends more bytes than B5b on Speech Commands (+14% to +314% over the eight conditions).
4. **Giving static policies the same fallback changes the verdict in 13 of 48 cells**, just over the required 12. All 13 are wins that become ties.
5. **Without a fallback, B6 is worse than B5b** by 1.4 to 4.2 points in five congested cells, and worse than local-only in four.

Under protocol Section 11, because B6 does not beat B5b, that is reported and the map of conditions becomes the main result.

## Verdicts

| Hypothesis | Result |
|---|---|
| H1. Beats every static policy by at least 1 point when capacity is limited | Supported in 2 of 6 cells: WISDM N2, N8 |
| H2. Within 1 point of static with at least 30% fewer bytes when capacity is spare | Supported in 5 of 6 cells. Not WISDM N5: the plain interval passes, the Holm correction does not |
| H3. Same fallback changes at least a quarter of verdicts | Met, narrowly: 13 of 48 (12 needed). Another 12 wins become unresolved and are not counted |
| H4. Never worse than local-only by more than 1 point | Supported on both datasets |
| H5. Smaller late-reply share than cloud-only | Supported in 11 of 12 cells. Not WISDM N5, where B6 is 1.3 points higher and the interval includes 0 |
| H6. B6 and B5b differ | Not supported in any of 6 cells |
| H7. Decision time P99 below 1 ms | Met: 0.22 ms in the worst cell, 0.27 ms in the worst run |

H3 needs care: a fallback can only raise a static policy, so only the size of the change is a finding. H3 and H7 are descriptive criteria without a test.

## Confirmatory tests (32 tests, one Holm correction at 5%)

### H1. B6 minus static, points of on-time accuracy (needs at least +1 against all three)

| Dataset | Condition | Estimate [95% interval] | p | Holm p | Verdict |
|---|---|---|---|---|---|
| wisdm | N2 | B1: +4.38 [2.98, 5.83]; B2: +1.88 [0.82, 3.04]; B3: +1.32 [0.51, 2.21] | 0.002 | 0.026 | **supported** |
| wisdm | N4 | B1: +2.36 [1.43, 3.38]; B2: +0.58 [-0.40, 1.88]; B3: +0.28 [-0.37, 1.16] | 0.474 | 1.000 | not supported |
| wisdm | N8 | B1: +4.85 [3.27, 6.27]; B2: +4.73 [3.39, 6.02]; B3: +4.56 [3.08, 5.94] | <0.001 | 0.006 | **supported** |
| speech | N2 | B1: +0.80 [0.37, 1.26]; B2: +0.35 [-0.03, 0.75]; B3: +0.43 [0.11, 0.77] | 0.068 | 0.544 | not supported |
| speech | N4 | B1: +0.65 [0.37, 0.94]; B2: +0.63 [0.35, 0.91]; B3: +0.66 [0.38, 0.95] | <0.001 | 0.006 | not supported |
| speech | N8 | B1: +0.53 [0.29, 0.77]; B2: +0.53 [0.29, 0.77]; B3: +0.53 [0.29, 0.77] | <0.001 | 0.006 | not supported |

### H2. B6 minus static (each lower bound above -1) and bytes saved (lower bound at least 30%)

| Dataset | Condition | Estimate [95% interval] | p | Holm p | Verdict |
|---|---|---|---|---|---|
| wisdm | N1 | B1: +5.21 [3.30, 7.02]; B2: +1.72 [0.27, 3.48]; B3: +0.39 [-0.54, 1.64]; bytes saved vs B3: +54.91 [52.51, 57.52] | 0.004 | 0.048 | **supported** |
| wisdm | N3 | B1: +4.69 [2.97, 6.31]; B2: +1.15 [-0.09, 2.93]; B3: +1.60 [0.42, 2.96]; bytes saved vs B2: +58.08 [55.57, 60.20] | <0.001 | 0.008 | **supported** |
| wisdm | N5 | B1: +5.00 [3.41, 6.59]; B2: +1.44 [-0.10, 3.42]; B3: +0.36 [-0.81, 1.96]; bytes saved vs B3: +55.76 [53.74, 58.08] | 0.024 | 0.238 | not supported |
| speech | N1 | B1: +2.30 [1.71, 2.93]; B2: +0.62 [0.12, 1.09]; B3: +0.06 [-0.02, 0.14]; bytes saved vs B3: +73.53 [72.57, 74.43] | <0.001 | 0.006 | **supported** |
| speech | N3 | B1: +1.78 [1.22, 2.37]; B2: +0.03 [-0.20, 0.27]; B3: +0.77 [0.30, 1.24]; bytes saved vs B2: +75.41 [73.99, 77.27] | <0.001 | 0.006 | **supported** |
| speech | N5 | B1: +2.05 [1.45, 2.72]; B2: +0.17 [-0.33, 0.72]; B3: +0.03 [-0.26, 0.33]; bytes saved vs B3: +75.35 [74.55, 76.07] | <0.001 | 0.006 | **supported** |

### H4. B6 minus local-only (lower bound above -1 in all conditions)

| Dataset | Condition | Estimate [95% interval] | p | Holm p | Verdict |
|---|---|---|---|---|---|
| wisdm | all | N1: +5.21 [3.30, 7.02]; N2: +4.38 [2.98, 5.83]; N3: +4.69 [2.97, 6.31]; N4: +2.36 [1.43, 3.38]; N5: +5.00 [3.41, 6.59]; N6: +4.32 [2.60, 5.92]; N7: +5.15 [3.25, 7.02]; N8: +4.85 [3.27, 6.27] | <0.001 | 0.006 | **supported** |
| speech | all | N1: +2.30 [1.71, 2.93]; N2: +0.80 [0.37, 1.26]; N3: +1.78 [1.22, 2.37]; N4: +0.65 [0.37, 0.94]; N5: +2.05 [1.45, 2.72]; N6: +1.98 [1.46, 2.54]; N7: +2.29 [1.66, 2.94]; N8: +0.53 [0.29, 0.77] | <0.001 | 0.006 | **supported** |

### H5. Late-reply share of B3 minus that of B6, points

| Dataset | Condition | Estimate [95% interval] | p | Holm p | Verdict |
|---|---|---|---|---|---|
| wisdm | N2 | B3 minus B6: +29.16 [27.22, 31.18] | <0.001 | 0.006 | **supported** |
| wisdm | N3 | B3 minus B6: +32.26 [29.83, 34.59] | <0.001 | 0.006 | **supported** |
| wisdm | N4 | B3 minus B6: +15.42 [12.39, 18.83] | <0.001 | 0.006 | **supported** |
| wisdm | N5 | B3 minus B6: -1.27 [-3.01, 0.53] | 1.000 | 1.000 | not supported |
| wisdm | N6 | B3 minus B6: +11.36 [6.40, 19.38] | <0.001 | 0.006 | **supported** |
| wisdm | N8 | B3 minus B6: +82.17 [74.19, 90.03] | <0.001 | 0.006 | **supported** |
| speech | N2 | B3 minus B6: +47.72 [44.81, 50.65] | <0.001 | 0.006 | **supported** |
| speech | N3 | B3 minus B6: +53.12 [51.44, 54.72] | <0.001 | 0.006 | **supported** |
| speech | N4 | B3 minus B6: +51.66 [48.46, 54.87] | <0.001 | 0.006 | **supported** |
| speech | N5 | B3 minus B6: +5.30 [3.08, 7.52] | <0.001 | 0.006 | **supported** |
| speech | N6 | B3 minus B6: +12.63 [6.88, 20.76] | <0.001 | 0.006 | **supported** |
| speech | N8 | B3 minus B6: +41.43 [37.44, 45.64] | <0.001 | 0.006 | **supported** |

### H6. B6 minus B5b, points, two-sided

| Dataset | Condition | Estimate [95% interval] | p | Holm p | Verdict |
|---|---|---|---|---|---|
| wisdm | N2 | B6 minus B5b: +0.04 [-0.33, 0.37] (tie by the 1-point rule) | 0.797 | 1.000 | not supported |
| wisdm | N4 | B6 minus B5b: +0.51 [0.08, 0.97] (tie by the 1-point rule) | 0.024 | 0.238 | not supported |
| wisdm | N6 | B6 minus B5b: +0.04 [-0.43, 0.44] (tie by the 1-point rule) | 0.816 | 1.000 | not supported |
| speech | N2 | B6 minus B5b: +0.03 [-0.23, 0.31] (tie by the 1-point rule) | 0.864 | 1.000 | not supported |
| speech | N4 | B6 minus B5b: +0.21 [-0.08, 0.49] (tie by the 1-point rule) | 0.148 | 1.000 | not supported |
| speech | N6 | B6 minus B5b: +0.03 [-0.15, 0.22] (tie by the 1-point rule) | 0.730 | 1.000 | not supported |

**Checks**

- The random draws were repeated with two other seeds. All 32 verdicts and the H3 count stay the same. **H2 on WISDM N1 is close to the limit:** its Holm p is 0.048, 0.046 and 0.042 over the three draws.
- Counting H4 as 16 tests instead of 2 changes no verdict. Choosing the better static policy separately with and without fallback also gives 13 of 48 for H3.
- On simulated data shaped like these runs, the 95% interval contained the true value in 93.5 to 99.3% of 400 cases. A t-interval over only the five runs ignores that the same people appear in every run and was often too narrow (60 to 95%), so it is kept in `results.json` only for comparison.

## Exploratory findings (no significance claimed)

- **Sending everything is arithmetic here.** The on-time accuracy of B2 and B3 differs by less than 0.5 points from "accuracy gap times on-time share" in all 38 cells.
- **UCI-HAR, where the cloud adds nothing.** B6 sends 0.9% of requests (predicted: under 10%) and is 0.03 points below local-only. B2 and B3 lose 0.6 to 1.7 points while sending everything.
- **Against the simpler adaptive policies,** B6 wins on WISDM N3 against B4 (+2.3) and B5c (+2.4), WISDM N5 against B5d (+1.4), WISDM N8 against B5a (+1.8) and Speech N3 against B5c (+1.0). It loses to none by the 1-point rule. Most other cells are ties or unresolved.
- **Ablation.** No variant changes accuracy by 1 point or more. What B6's parts mainly save is bytes: on Speech Commands, removing the byte cost adds 137 to 191%, and uncalibrated confidence adds 93 to 156%. Using the mean latency instead of its distribution costs no clear accuracy and sends 4 to 16% fewer bytes, so **the latency distribution is not shown to help**. Removing the cloud tier lowers the estimate by 0.4 to 0.6 points in three of four cells, with intervals that include 0.
- **Failure cases of B6.** Under congestion on Speech Commands (N2, N4, N8) 31 to 59% of what it sends comes back late, against 16 to 36% for B5b. In the first second after an outage begins or ends, about 40% of its replies are late. Offloading also turns some right answers wrong: 1.7 to 4.0% of all requests on WISDM and 0.2 to 1.2% on Speech Commands, always fewer than the wrong answers it corrects.

## Limitations the paper must state

1. **Tuning.** Each configuration was tuned with one 120 s mixed run. Several chosen values lie at the edge of the tried range, for B5a, B5b, B5c, B5d and for B6 on UCI-HAR (list in protocol Section 14), so baselines might do better with a wider range.
2. **Emulator lateness.** Packets left the emulator more than 1 ms late at P99 in 49 of 955 runs, worst 2.7 ms, within the 5 ms acceptance limit. Single packets were up to 43.7 ms late.
3. **Few runs and people.** Five runs per cell, each with its own model seed, and 15 test people on WISDM. Intervals for bytes and P99 latency resample only the five runs and may be too narrow. Unresolved cells are not ties.
4. **Analysis details were fixed after the descriptive means were seen,** though before any test (protocol Section 14).
5. **TCP congestion control** was BBR version 1, the kernel default, not a design choice. Loss and congestion results may differ with CUBIC.
6. **Slow devices.** Simulated runs show that B6 becomes much worse than always sending when the local model needs longer than the deadline allows (`simulated_map/README.md`, Section 3).

The simulated map and the device-time sensitivity, first listed here as not done, are now in `simulated_map/`, kept apart from the emulated results.

## Files

| File | Content |
|---|---|
| `confirmatory_tests.csv`, `confirmatory_tables.md` | Every part of the 32 tests |
| `H3_cells.csv` | The 48 cells of H3 |
| `exploratory_tables.md`, `exploratory_*.csv` | Everything exploratory, kept apart |
| `results.json` | All numbers. Made by `07_Source_Code/analysis.py` and `report.py` |

In N7 the number of requests differs between runs. Here runs are pooled by request, while `09_Raw_Experimental_Results/summaries/` averages run means, so N7 values differ by up to 0.2 points.
