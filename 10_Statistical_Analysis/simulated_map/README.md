# Simulated map and sensitivity to device speed

December 25, 2026. **Everything in this folder is SIMULATED and exploratory,** except the columns marked "emulated" in `validation.json`. It must stay separate from the emulated results in the parent folder. Method and plan were logged in protocol Section 14 before the comparison and before the runs.

## 1. Check against the emulator: passed

The simulator models every packet, the same link rules as the emulator, TCP with BBR version 1 and the servers. It runs the testbed's own policy and estimator code. It was built on development runs only, fixed, and then compared once with the 640 confirmatory runs.

| Quantity | Result |
|---|---|
| **B6 minus each of B1 to B5d within 1 point (required: 90%)** | **128 of 128 cells**, mean error 0.05, largest 0.46 points |
| Would pass if the simulator always said zero | 77%, so the required test is easy |
| Same side of the 1-point threshold (above +1, between, below -1) | 128 of 128 |
| Same, per deadline | 383 of 384, largest error 1.5 points |
| Same differences without a fallback | 113 of 128, mean error 0.4, largest 5.6 points (WISDM N8 against B2) |
| OTA of each policy | largest error 0.6 points |
| Late share of sent requests | mean error 1.0, largest 7.2 points |
| Requests sent | mean error 0.2, largest 3.2 points |
| Bytes | mean error 1.6%, largest 12.5% |

So the map can be used for differences in on-time accuracy with a fallback. Values without a fallback and late shares are rougher under overload.

**Do not use the simulator for latency.** A descriptive check of the reply times of B2 and B3, added after the runs (`latency_check.json`), shows:

- **Stable link (N1), median:** within 1.5 ms. On WISDM the simulated cloud reply is 1.4 ms too slow (55.8 against 54.4 ms).
- **Congestion or overload (N2, N4, N8), median:** wrong by 12 to 74%. Too slow on WISDM (worst N8, B2: 2.9 s against 1.7 s) and too fast on speech (N8: 16 s against 24 s).
- **P99:** wrong by up to 41%.

On-time accuracy with a fallback is much less affected, because the fallback limits what a late reply costs. The simulator was left unchanged, since tuning it on these runs would undo the frozen check.

## 2. Map

162 network points: access link 0.5 to 20 Mbit/s, wide-area delay 20 to 100 ms, bursty loss 0 to 5%, load 12.5 to 50 requests/s. With three deadlines this gives 486 cells per row, ten runs each.

| Main local model | win | tie | loss | unresolved |
|---|---|---|---|---|
| WISDM: B6 minus best of B1, B2, B3 | 137 | 26 | 0 | 323 |
| WISDM: B6 minus B1 | 459 | 21 | 0 | 6 |
| WISDM: B6 minus B5b | 22 | 373 | 4 | 87 |
| Speech: B6 minus best of B1, B2, B3 | 122 | 329 | 0 | 35 |
| Speech: B6 minus B1 | 274 | 196 | 0 | 16 |
| Speech: B6 minus B5b | 0 | 455 | 0 | 31 |

**The advantage over static placement appears when sending everything would exceed the access link.** Demand is load x bytes sent per request by always-send policies, divided by link rate:

| Demand / link rate | WISDM: wins, mean difference | Speech: wins, mean difference |
|---|---|---|
| under 0.5 | 0 of 243, +0.4 | 0 of 81, 0.0 |
| 0.5 to 1 | 2 of 81, +0.5 | 7 of 81, +0.4 |
| **1 to 2** | **81 of 81, +4.0** | **65 of 81, +1.5** |
| 2 to 4 | 45 of 54, +3.0 | 34 of 81, +0.9 |
| over 4 | 9 of 27, +1.5 | 16 of 162, +0.2 |

- **Below the limit,** always sending is as good within a point or unresolved, and B6 saves 54 to 61% of the bytes on WISDM and 73 to 78% on speech.
- **Far above the limit,** staying local is as good on speech, because hardly any reply can arrive in time.
- **B6 and B5b stay close.** The few WISDM differences go both ways: B6 is ahead by 1.0 to 2.0 points mostly at 150 ms with loss, and behind by 1.1 to 1.3 at 1,000 ms on the most overloaded link.
- **Without a fallback B5b is better more often:** 90 of 486 cells on WISDM (B6 better in 15) and 264 of 486 on speech (B6 better in none).

**Size of the local model** (full counts in `tables_simulated.md`). With the same device time, a larger local model removes the benefit. On speech no cell is a win over static placement, and on WISDM 69 are wins and 20 are losses. With the small speech model B6 beats B5b in 122 cells and loses in 22, but B5b's tuned capacity was chosen for the main model and was not tuned again, so this is not evidence that B6 is the better rule.

## 3. Slow devices weaken the conclusions

- **20 ms instead of 40 or 50 ms:** no verdict changes, all deadlines pooled.
- **130 ms:** B6 loses part of its advantage. On WISDM N2 the win over the best static policy (+1.4) becomes unresolved (+0.4). On speech N1 a tie becomes unresolved at -0.7. No verdict against B5b becomes a win or a loss.
- **Stronger speech model that needs 190 or 400 ms:** B6 is **worse** than always sending in 6 of 8 conditions, by 7 to 32 points at 190 ms and 15 to 64 at 400 ms. In N4 and N8 they tie. B5b, which also waits, is equally bad.
- **Large local models with their own device time in the map (235 and 275 ms):** B6 loses to static placement in 159 of 486 cells on WISDM and 108 of 486 on speech, by up to 80 and 96 points.

**Reason:** B6, B4, B5b, B5c and B5d wait for the local answer before deciding. If the local model needs longer than the deadline allows, the request is already lost, while B2 and B3 send at once. The benefit of B6 therefore holds only if the device answers well before the deadline. Sending early when the local model is slow would be a natural fix, but it was not designed or tested here.

## 4. Limits

1. **Beyond the emulated points.** Only four of the 162 network points correspond to emulated conditions (N1, N8, N5, and N3 without its jitter). Of the others, 50 combine emulated values that were never emulated together, and 108 use a steady load of 12.5 or 50 requests/s that was never emulated. The other local models and device times were never emulated either.
2. Policies keep the parameters tuned for the main local model at 25 requests/s. Calibration was refitted for each local model on development data.
3. Device times of other models are scaled from operation counts, not measured. A device can work on several requests at once, as on the testbed, so slow devices under high load would do worse than shown.
4. The TCP model leaves out policer detection in BBR, socket buffer limits and connection set-up. All results are for BBR.
5. No latency result should be taken from these runs (Section 1). The simulator code was written after the emulated results were known. Its development used only tuning and pilot runs, and it was not changed after the check.
6. Labels are not corrected for multiple comparisons.

Runs: 129,600 for the map, 2,560 for sensitivity, 640 for the check. None failed and none was repeated.

## Files

`map_simulated.csv`, `sensitivity_simulated.csv` (every cell, pooled and per deadline, with intervals), `tables_simulated.md`, `validation.json`, `latency_check.json`, `fig_map_simulated_draft.pdf` (88 x 48 mm; B6 minus best static, delay 20 ms, load 25; bold: win, ?: unresolved; the smallest text is 5.6 pt, so redraw it for the paper). Code: `07_Source_Code/simulator/`.
