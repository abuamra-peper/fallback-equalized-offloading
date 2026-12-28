# Check of the confirmatory statistics

December 27, 2026. **Exploratory, made after the results were known.** The frozen analysis and its files are unchanged. Emulated runs, except where marked as simulated.

## Answer in short

No confirmatory verdict changes, and the H3 count stays at 13. One small coding error was found, and the paper needs one more caveat: the ties behind H3 are not corrected for multiple comparisons.

| Question | What the frozen code does | Matches the protocol? | Effect of the alternative |
|---|---|---|---|
| Is the better static policy chosen again in each resample? | No. H1 and H2 need no choice: B6 is tested against B1, B2 and B3 separately and all must pass. H3, and the byte reference in H2, use a choice made once from the full data. | Yes (Sections 3 and 10; log entry of December 25) | Choosing again in each resample: H3 stays 13 of 48. One of the 96 labels changes (Speech N3 at 250 ms, without fallback, tie to unresolved) and does not affect the count. All 16 pooled labels stay the same. The byte reference in H2 was not re-chosen. |
| Are multiple comparisons corrected? | Yes. One Holm correction over 32 tests at 5%. Recomputed here with equal results. | Yes. The grouping into 32 tests was fixed after the means were seen but before any test. | See the next table |
| Is the tie rule a valid equivalence test? | Yes. A 90% interval inside -1 to +1 gives the same answer as two one-sided tests at 5% in all 48 cells. | Yes | Valid for one cell at a time. **No correction over cells is made** |
| Are people resampled correctly? | **Not exactly on WISDM and UCI-HAR**, see below | Small deviation | No confirmatory verdict or H3 label changes |

## Correction for multiple comparisons

| Alternative | Change in the 32 verdicts |
|---|---|
| Holm over all 76 single comparisons | H2 WISDM N1 fails (0.057) with the frozen draws and passes with the corrected ones |
| Bonferroni, stricter than Holm | H1 WISDM N2 and H2 WISDM N1 fail |
| No correction | H2 WISDM N5 and H6 WISDM N4 would pass |

H2 on WISDM N1 is the only fragile positive result. Its Holm p is 0.048 as published, 0.040 with 500,000 draws, and 0.024 with 500,000 draws of the 15 real people.

**H1 and the 1-point margin.** As the protocol says, H1 needs an estimate of at least 1 point and an interval above 0. That does not show that the true gain is at least 1 point. Only WISDM N8 shows that (lower limit 3.1). WISDM N2 does not (0.5).

## Ties

- **H6.** All six ties between B6 and B5b also hold with a Holm correction over the six (largest p 0.019). The tie is shown by the equivalence rule, not by the failure to find a difference.
- **H3.** The 13 wins that become ties hold cell by cell, and with a Holm correction within the 13. With a correction over all 48 cells, **7 of 13** remain, below the 12 needed. H3 was defined in the protocol as a count of uncorrected labels without a significance test, so its result stands, but it must be described that way.
- **The margin of H3 is thin.** Over 20 other sets of random draws the count was 13 in 18 and 12 in 2. Leaving out one of the five runs gives 12, 12, 12, 13, 13. Leaving out one WISDM person gives 13 or 14. It never falls below 12.
- **B6 against B5b by deadline.** 43 of 48 cells are ties; 23 remain after a Holm correction over 48.

## Coding error: people in the bootstrap

`analysis.py` and `simulator/mapruns.py` size the person axis by the largest person number instead of the number of people. WISDM numbers run up to 1650, so each resample draws 1,651 slots, of which 15 hold a test person. The number of real people in a resample then varies around 15 instead of always being 15. UCI-HAR has 25 slots for 9 people. Speech has 250 slots for 250 people and is not affected.

Estimates do not change, only intervals. Drawing the real people instead:

- moves no limit on the emulated runs by more than 0.17 points, mostly making WISDM intervals slightly narrower;
- changes none of the 32 verdicts and none of the 96 H3 labels;
- changes 6 of 628 exploratory labels, all by deadline (`other_labels.json`);
- in the **simulated** WISDM map, B6 against the best static policy still wins 137 cells and loses none. Against B5b, 373 ties, 22 wins and 4 losses become 378, 24 and 4.

`review/compact_payload.py` and `review/margin_recount.py` count real people and are not affected. The frozen files keep the original draws.

## Not checked

The number of runs and people cannot be increased here. With 15 people and five runs, a bootstrap interval is itself approximate; as a rough stricter check, a t interval with 4 degrees of freedom gives an uncorrected p of 0.06 for H2 on WISDM N1. The simulated map for the small and large local models was not recomputed.

## Files

`statistics_check.py` (tests, H3, equivalence), `other_labels.py` (exploratory tables), `map_real_people.py` and `compare_map.py` (simulated map), each with its JSON output. The first two stop if they do not first reproduce the frozen intervals and labels exactly.
