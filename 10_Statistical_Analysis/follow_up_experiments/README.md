# Follow-up Experiments: results

**Exploratory.** These runs were planned on December 27, 2026, after the confirmatory results were known. They were logged in Section 14 of the research protocol before they ran, and they are not part of the frozen protocol. All numbers are measured on the emulated testbed, not on a real network. The frozen results are unchanged.

| Folder | Content | State |
|---|---|---|
| `confroute/` | CR-A, our adaptation of ConfRoute | final, December 27 |
| `chen_ugsi/` | adapted Chen policy (CHEN), B6 limited to local and edge (B6E), corrected UGSI | final, December 28 |
| `b6e_tuned/` | B6E tuned with the budget of CHEN, against CHEN, B6, UGSI and UGSIP | final, December 29 |
| `b6c_tuned/` | B6 limited to local and cloud (B6C), tuned, against UGSI, UGSIP, B6 and B5b on WISDM | final, December 29 |
| `wider_tuning/` | B5d on speech with its new setting | final for WISDM and speech, December 28 |
| `wider_tuning_ucihar/` | B5b on UCI-HAR with its new setting | final, December 28 |
| `ugsi_as_printed/` | UGSI with Eq. 14 as printed (UGSIP) | final, December 28 |

Each folder has `tables.md` (read this first), `differences.csv`, `levels.csv` and `log.txt`. Policies ending in `/new` ran in the follow-up batch; the others are the runs of the frozen protocol. Fresh runs of the full B6 were made side by side with CR-A only; there, fresh and old B6 differ by at most 0.23 points in any cell. CHEN and UGSI ran beside B6E and four B6 control runs, and are compared with the full B6 through the B6 runs of the CR-A batch. In `chen_ugsi/`, B6E uses the parameters of the full B6; `b6e_tuned/` has the version tuned on its own.

Labels use the 1-point margin of the protocol. Intervals resample runs and real people together. They are not corrected for multiple comparisons.

## CR-A (adapted ConfRoute)

**This is not the original ConfRoute algorithm.** Kept: its conformal risk estimate, violation queues, drift-plus-penalty rule and exploration. Changed: expected error replaces energy, classes are deadlines, the network estimator is the one shared by all our policies, and the decision comes after the local answer. With energy as the cost, the original rule would nearly always stay on the device in our setting, so that form was not run.

Tuned on development data only: WISDM V 10, epsilon 0.2; speech V 3, epsilon 0.2. V = 10 is the highest value tried, and the range was not extended.

- **With the local answer as fallback, CR-A and B6 tie in all 16 cells** (largest difference 0.55 points, in favour of B6, on WISDM N4). CR-A and B5b also tie in all 16.
- **Without the fallback, CR-A beats B6 in 5 cells** (N2 and N4 on both datasets, N8 on speech), ties in 8, and 3 are unresolved. It loses to B5b in 4 cells and never beats it.
- **Traffic goes both ways.** Against B6, CR-A sends 36% fewer bytes on WISDM N4 and 20 to 41% fewer on speech N2, N4 and N8, but 115% and 141% more on speech N1 and N3. CR-A has no price on bytes, so this partly reflects our adaptation.
- By single deadline with fallback, 5 of 48 cells are unresolved and the rest tie.

Limits: two datasets only (not UCI-HAR), five runs per cell, and at our request rate the risk estimate has few samples and is cautious.

## Adapted Chen policy (CHEN) and B6 on the same tiers (B6E)

**This is not the original Chen algorithm.** Kept: the state (outstanding requests, confidence, deadline), its cost of errors and late replies, and the decision table solved beforehand. Changed: the service rate stands for the shared link, confidence levels are drawn independently because our inputs are not video, and a local answer is always available. Both policies use local and edge only, with the same inputs, deadlines and fallback, and no future information.

Tuned on development data only: WISDM bins 5, window 100, n_max 10; speech bins 10, window 100, n_max 10. Window 100 is the highest value tried; the range was not extended.

- **With the fallback, CHEN and B6E tie in all 16 cells**, and the largest difference is 0.37 points (WISDM N4, in favour of B6E).
- **CHEN sends fewer bytes than B6E in all 16 cells:** 4 to 39% fewer on WISDM and 30 to 48% fewer on speech. On this comparison B6 has no accuracy advantage and costs more traffic.
- **Without the fallback, CHEN beats B6E in 4 cells** (N4 on both datasets, N2 and N8 on speech), ties in 11, and 1 is unresolved.
- Against the full B6, which may also use the cloud, CHEN with the fallback ties in 9 cells and 7 are unresolved, all 7 on WISDM. Without it, CHEN wins 8, ties 5, and 3 are unresolved.
- B6E against the full B6, with the fallback: 10 ties and 6 unresolved. The unresolved ones are all on WISDM.

## B6E tuned with the same budget as CHEN

Requested by the lead author after the result above was known: CHEN had 30 configurations per dataset, while B6E used the setting of the full B6. B6E was tuned on development data with the 30 configurations of B6 and the selection rule of CHEN. **WISDM: tau 1, cost 0.01. Speech: tau 10, cost 0.01** (untuned: tau 3, cost 0.005 on both). Both tau values are at an edge of the range (1 is the lowest tried, 10 the highest); it was not extended.

- **CHEN and the tuned B6E still tie in all 16 cells with the fallback.** The largest difference is 0.22 points.
- **The traffic advantage of CHEN shrinks, and on WISDM it nearly disappears.** Against the tuned B6E, bytes differ by -3% to +1% in 7 of the 8 WISDM cells and by -23% in N4. On speech CHEN still sends 15 to 37% fewer bytes in every cell.
- **Without the fallback,** CHEN wins 1 cell (speech N4), 13 are ties and 2 are unresolved. Against the untuned B6E it won 4.
- **Tuned against untuned B6E:** 16 ties with the fallback, with 5 to 21% fewer bytes. Without it, 3 wins (N4 on both datasets, N8 on speech) and 13 ties.
- **Tuned B6E against the full B6:** with the fallback 10 ties and 6 unresolved (all on WISDM), with 13 to 31% fewer bytes. Without it, 4 wins, 5 ties and 7 unresolved.
- **Tuned B6E against B5b** (added later the same day; it was logged in the plan but first left out here): with the fallback 10 ties, **1 loss (WISDM N7, 1.03 points)** and 5 unresolved, all on WISDM. Without it, 1 win (WISDM N3), 4 losses (WISDM N7; speech N2, N4 and N8, by up to 1.8 points), 6 ties and 5 unresolved. Bytes: 11 to 20% fewer in 7 WISDM cells and 11% more in N4; on speech between 6% fewer and 8% more, but 60 to 223% more in N2, N4 and N8.

So the unequal tuning explains most of the traffic gap on WISDM, but not the one on speech. It does not change the ties in accuracy.

*Same tiers for UGSI, speech:* UGSI and the tuned B6E both use the edge there. With the fallback they tie in all 8 cells, for the corrected and for the printed form. Without it, the corrected form has 7 ties and 1 unresolved (N8), and the printed form loses 4 (N2, N4, N6 and N8) and ties 4. For WISDM see the next section.

*Controls:* 16 CHEN runs were repeated among these runs. On-time accuracy differs by at most 0.20 points from the earlier runs, 0.00 on average (`controls.csv`).

## B6 limited to local and cloud (B6C), against UGSI on WISDM

Requested by the lead author: UGSI uses one remote tier, while B6 chooses between two, so their difference mixes the decision rule with the number of tiers. On WISDM, UGSI and UGSIP chose the cloud. B6C may use only the device and the cloud, and was tuned on development data with the 30 configurations of B6: **tau 1, cost 0.02.** tau 1 is at an edge of the range (lowest tried); it was not extended. It ran on N1 to N8 with seeds 1 to 5.

| WISDM, 8 cells, first minus second | With fallback | Without fallback |
|---|---|---|
| UGSI - B6C | 1 tie, 4 losses, 3 unresolved | 6 losses, 2 unresolved |
| UGSI - full B6 | 5 losses, 3 unresolved | 6 losses, 2 unresolved |
| UGSIP - B6C | 5 ties, 1 loss, 2 unresolved | 2 ties, 5 losses, 1 unresolved |
| UGSIP - full B6 | 3 ties, 2 losses, 3 unresolved | 2 ties, 4 losses, 2 unresolved |
| B6C - full B6 | 7 ties, 1 loss | 2 wins, 4 ties, 1 loss, 1 unresolved |
| B6C - B5b | 7 ties, 1 loss | 7 ties, 1 loss |

- **On the same tiers, the corrected UGSI still loses to B6C in N2, N4, N6 and N8** with the fallback, by 1.3 to 1.6 points. So the number of tiers does not explain these four losses.
- **In N3 the tiers do explain the loss.** UGSI is 2.5 points behind the full B6 there, but ties with B6C (+0.03). B6C itself loses 2.5 points to the full B6 in N3, because it cannot use the edge. For UGSIP it is the same: its N3 loss becomes a tie, and only its N4 loss stays (1.1 points).
- **UGSI sends 44 to 364% more bytes than B6C.** UGSIP sends between 5% fewer and 120% more.
- **B6C against the full B6:** 13 to 55% fewer bytes in every cell. Without the fallback it wins N2 and N4. Its setting also differs (tuned on its own), so this is not the effect of the tier alone.

Limits: the 30 configurations of UGSI also covered the choice of tier, 15 for each, while B6C and B6E had 30 for one tier. This slightly favours B6C and B6E. Five runs per cell.

*Controls:* 8 UGSI runs (seed 1) were repeated among these runs. On-time accuracy is within 0.07 points of the earlier runs in 7, and differs by 0.59 points in N4, where the share sent also differs by 11 points (`controls.csv`). A single UGSI run on N4 is therefore not very stable.

## Corrected UGSI (UGSI)

**Inspired by UGSI, not the original.** It uses calibrated predictive entropy, a minimum bandwidth, an online threshold and the same local fallback. As printed, Eq. 14 of the paper lowers the threshold after late replies, which sends more and contradicts the paper's text. This form follows the text; the printed form (UGSIP) is run separately.

Tuned on development data only: WISDM threshold 0.05, 0.25 Mbit/s, cloud; speech threshold 0.05, 1 Mbit/s, edge. The 0.25 Mbit/s limit is the lowest value tried.

- **With the fallback, UGSI loses to B6 in 5 cells** (WISDM N2, N3, N4, N6 and N8, by 1.3 to 2.5 points), ties in 8 (all on speech), and 3 are unresolved. It beats B6 in none.
- Against B5c with the fallback: 11 ties, 3 losses (WISDM N4, N6 and N8), 2 unresolved.
- Without the fallback, UGSI beats B5c in 7 cells and loses 4; against B6 it wins 2 and loses 6.
- On WISDM it sends 20 to 107% more bytes than B6, except in N4 (14% fewer). On speech it sends 5 to 84% fewer.

## UGSI with Eq. 14 as printed (UGSIP)

The same policy as UGSI, but the threshold update follows the printed equation literally: late replies lower the threshold, and nothing raises it again. Tuned on development data only: WISDM threshold 0.4, 0.25 Mbit/s, cloud; speech threshold 0.2, 0.25 Mbit/s, edge. 0.4 is the highest threshold tried and 0.25 Mbit/s the lowest limit.

- **With the fallback, UGSIP beats B6 in none of the 16 cells:** 9 ties, 2 losses (WISDM N3 and N4) and 5 unresolved. Against B5c: 9 ties, 1 loss (WISDM N4), 6 unresolved.
- **Without the fallback, UGSIP loses to B6 in 8 cells,** by up to 25 points (speech N8), and wins 1 (speech N5).
- **It sends more when the network is bad, as the printed sign implies.** On speech it sends about 10% of the requests on the good links of N1, N3 and N7, but 28 to 46% in N2, N4, N6 and N8.
- Against the corrected form, with the fallback: 1 win, 10 ties, 5 unresolved. Without it: 4 wins, 4 ties, 4 losses, 4 unresolved. Neither form is better throughout, and each was tuned on its own, so part of the difference comes from the chosen parameters.

## Wider tuning ranges on WISDM and speech

Some methods had a tuned value at the edge of the range that was tried. The ranges were widened on development data, and the best of old and new values wins.

| Method | Dataset | Added values | Chosen | Result |
|---|---|---|---|---|
| B5a | WISDM | window 0.25, 0.5 | window 1, safety 0.9 | old setting stays |
| B5a | speech | window 10, 20 | window 5, safety 1.25 | old setting stays |
| B5b | speech | capacity 0.0625, 0.125 | capacity 0.25, margin 0 | old setting stays |
| B5d | speech | rho 0.05, 0.1, 0.15 | rho 0.1, w_time 0.1, w_bytes 0 | new setting, tested again |

None of the widened parameters has its chosen value at an edge of the wider range, apart from margin 0 and w_bytes 0, which are natural lower limits. One value that was not widened is at an edge: w_time of B5d was only tried at 0 and 0.1, and 0.1 was chosen, as in the original tuning.

- **The new B5d ties with the old B5d in all 8 speech cells**, with and without the fallback. The largest difference is 0.19 points, and traffic changes by at most 1.7%.
- With the fallback, B6 and the new B5d tie in 7 cells and 1 is unresolved (N5). B6 sends 35 to 216% more bytes. Without the fallback, B6 loses 3 cells (N2, N4 and N8), ties in 4, and 1 is unresolved.
- So the narrow ranges did not hold these methods back in a way that changes a conclusion.

## Wider tuning ranges on UCI-HAR

| Method | Added values | Chosen | Result |
|---|---|---|---|
| B5b | capacity 0.25, margin 0.3 and 0.5 | capacity 0.25, margin 0.5 | new setting, tested again |
| B5d | w_bytes 0.3, 0.5 | rho 1, w_time 0.1, w_bytes 0.2 | old setting stays |
| B6 | tau 0.25, 0.5; cost 0.0025 | tau 1, cost 0 | old setting stays |

**Both new B5b values are at an edge again** (lowest capacity, highest margin). The range was not extended a second time. B5a was not widened on UCI-HAR because it never sends there.

- The new B5b sends under 0.1% of the requests, so it is close to the device-only policy B1. It uses 88% fewer bytes than the old B5b.
- With the fallback, new against old B5b: 2 ties and 1 unresolved (N8, +0.33 points for the new one).
- B6 and the new B5b tie in all 3 cells, with and without the fallback (0.05 points or less, in favour of the new B5b). With the old B5b, 2 cells were ties and N8 was unresolved.
- B6 sends about twice the bytes of the new B5b here, where it used to send about a quarter of the old one's.

These 15 runs had no fresh B6 beside them. The new B5b is compared with the original runs of B6 and B5b, so drift between days was not measured on UCI-HAR.

## Interruption

The machine was off from about 15:20 to 15:38 Saudi time on December 27, during tuning. The run in progress was repeated. No run failed.
