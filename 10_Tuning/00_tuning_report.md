# Tuning report

**December 23, 2026.** Protocol Section 6, rule 3. Development people only, seed 1 models, network seed 101. Test people were not opened.

**Method: one mixed run per configuration.** Each of the 30 configurations per policy got one 120 s emulated run through all eight conditions, 15 s each. The best mean OTA over the eight parts wins; ties go to fewer bytes. The method was chosen by the project coordinator (Claude), not by the lead author (protocol Section 14).

540 runs, 19.6 h, no failed run. The cloud machine restarted once (December 23, about 03:47 Saudi time); the run in progress was repeated from the start. B5a used the approved version that does not wait for the local answer.

## Chosen parameters (`tuned.json`, SHA-256 `ba4be22bd0341c7a2677a6ae7d7038dc8a430e7b8f8f7673d0695642e73ab09d`)

OTA in percent, with the share of requests sent. **These are the best of 30 on the data used to choose them, so they are optimistic and are not results.**

| Policy | WISDM | Speech Commands | UCI-HAR |
|---|---|---|---|
| Local only | 70.64 | 93.56 | 94.02 |
| B4 | 73.48, 47% (theta 0.6, cloud) | 95.28, 35% (theta 0.925, edge) | 94.26, 4% (theta 0.65, edge) |
| B5a | 73.47, 83% (window 1, safety 0.9) | 95.06, 66% (window 5, safety 1.25) | 94.02, 0% (all 30 equal) |
| B5b | 74.22, 41% (capacity 4, margin 0) | 95.13, 13% (capacity 0.25, margin 0) | 93.82, 5% (capacity 0.5, margin 0.2) |
| B5c | 73.39, 61% (theta 0.2, slope 0.25) | 94.92, 21% (theta 0.05, slope 0) | 94.12, 8% (theta 0.3, slope 0) |
| B5d | 73.63, 32% (rho 0.35, time 0, bytes 0.1) | 95.01, 10% (rho 0.2, time 0.1, bytes 0) | 94.24, 4% (rho 1, time 0.1, bytes 0.2) |
| B6 | 74.21, 39% (tau 3, cost 0.005) | 95.22, 19% (tau 3, cost 0.005) | 94.12, 0.5% (tau 1, cost 0) |

## What to expect and what to check

- **B6 and B5b are level on WISDM (74.21 and 74.22), and B4 is level with B6 on speech.** The top policies differ by less than the 1-point threshold, so H1 comparisons with B1 to B3 and H6 may well end without a clear winner. The full experiments decide.
- **Some chosen values lie at an edge of their range** (corrected December 24; the first version named B5b only): B5a speech window 5 (highest); B5a ucihar safety 0.6 (lowest); B5a ucihar window 1 (lowest); B5a wisdm window 1 (lowest); B5b speech capacity 0.25 (lowest); B5b speech margin 0 (lowest); B5b ucihar margin 0.2 (highest); B5b wisdm margin 0 (lowest); B5c speech slope 0 (lowest); B5c ucihar slope 0 (lowest); B5d speech rho 0.2 (lowest); B5d speech w_bytes 0 (lowest); B5d ucihar rho 1 (highest); B5d ucihar w_bytes 0.2 (highest); B6 ucihar cost 0 (lowest); B6 ucihar tau 1 (lowest). Values of 0 are natural limits. All 30 B5a configurations tied on UCI-HAR. The ranges were fixed before any result and are not extended. Co-author A agreed, as reported by the lead author. The paper must state this.
- With 15 s per condition, differences of a few tenths of a point between configurations are within noise.
- Tuning used seed 1 only. Temperature and gain curves are fitted per seed (`calibration/`).

## Files

`tuned.json` (used by the test runs), `tuned_all.json` (all 540 scores), `<dataset>/runs/` (logs), `interruptions.log`.
Reproduce the choice: `select_tuned.py DATA RUN_DIR OUT.json`.
