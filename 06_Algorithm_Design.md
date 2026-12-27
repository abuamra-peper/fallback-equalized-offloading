# 06 Algorithm Design

**Version 1.0, December 22, 2026.** Implements protocol v1.0 (frozen), Sections 6 to 9. Reviewer: Co-author A (code and fairness of the comparison). Code: `07_Source_Code/`. Constants: `08_Experiment_Configurations/base.json`.

The decision rule is **not claimed as new**. It combines known ideas (confidence, deadline feasibility, byte cost; see `03_Novelty_Assessment.md`). The contribution under test is the comparison with an equal fallback.

## 1. Problem

A request *i* arrives at time *a_i* with input *x_i* and deadline *D_i* of 150, 250 or 1,000 ms. Tier 0 is the device, 1 the edge, 2 the cloud. The device answers after a fixed time *d* (WISDM 50 ms, others 40 ms). A policy picks *j_i* in {0, 1, 2}.

- *T_ij* is the remote time from sending to reply; infinite if no reply comes.
- *t_i* is the time already used when the decision is made (*d* plus queueing and decision time; without *d* for B2, B3 and B5a).
- The request is **on time** at tier *j* > 0 if *t_i + T_ij <= D_i*.

The delivered answer is the remote one if it is on time, otherwise the local one, at the deadline. The primary outcome is on-time accuracy (OTA):

    OTA = (1/n) * sum_i [ on_i * correct(i, j_i) + (1 - on_i) * correct(i, 0) ]

Without fallback, a sent request that is not on time counts as wrong. Both come from the same log.

Relative to staying local, sending request *i* to tier *j* changes expected OTA by

    P(T_ij <= D_i - t_i) * E[ correct(i, j) - correct(i, 0) | on time ]

B6 maximises an estimate of this product minus a price per byte. It assumes that being on time is independent of correctness given confidence *c*. This holds by design here, because payload size does not depend on the input.

## 2. What every policy shares

| Part | Definition | File |
|---|---|---|
| Local model, inputs, transport, connections, timeout, local fallback | identical for all | `device.py`, `metrics.py` |
| Round-trip estimate *rtt_j* | Latest heartbeat (every 0.5 s per tier), or the age of the oldest unanswered one if larger | `estimator.py` |
| Remainder *r* | *T - rtt at sending*: transmission, queueing, TCP recovery, server queue and service. One value per reply. | `estimator.py` |
| Requests still waiting | Count as lower bounds on *r*, so an outage is noticed before replies return | `estimator.py` |
| No recent observation | Nominal value: payload at 20 Mbit/s plus 2 ms service | `estimator.py` |
| Calibration | One temperature, tier accuracies and gain curves, from out-of-fold development predictions | `calibrate.py` |

Payload size is constant within a dataset, so the mean of *r* is the harmonic-mean bandwidth estimate of the literature in units of time. The baselines and B6 therefore use the same numbers and differ only in the rule.

## 3. B6

**Confidence.** *c = max softmax(z_0 / T)*, with *T* fitted by negative log-likelihood.

**Gain.** *gain_j(c)* is the average of *correct(j) - correct(0)* over development inputs of similar confidence: a Gaussian kernel over confidence ranks with standard deviation 0.05, stored on a grid of 201 points and interpolated. It can be negative.

**Probability of being on time.** With recent values *r_k* of age *u_k*, weights *w_k = exp(-u_k / tau)* and budget *b = D - t*:

    limit = b - rtt_j
    P_j = ( [r_0 <= limit] + sum_k w_k [r_k <= limit] ) / ( 1 + sum_k w_k + number of waiting requests already past the limit )

The nominal *r_0* counts as one observation. When nothing has been sent for a while, *P_j* drifts back to this value and the policy tries again.

**Rule.**

```
function B6(z, b, now):                      # z: local logits, b: remaining budget
    c <- max softmax(z / T)
    best <- 0; choice <- LOCAL
    for j in {EDGE, CLOUD}:
        g <- gain_j(c)
        if g - lambda*bytes <= best: continue          # cannot win even with P = 1
        v <- P_j(b, now) * g - lambda*bytes
        if v > best: best <- v; choice <- j
    return choice                                       # LOCAL if no tier has a positive value

for each request with arrival a and deadline D:
    z <- local model(x)                                 # ready at a + d
    j <- B6(z, D - (now - a), now)
    if j != LOCAL: send x to tier j
    deliver remote answer if it arrives by a + D, else argmax z
```

**No feasible tier.** All *P_j* are near 0, every value is at most *-lambda \* bytes*, and the local answer is kept. If the network fails after sending, the local answer is delivered at the deadline.

**Cost.** Let *K* be the number of classes, *m* the observations kept per tier (at most 512) and *w* the requests waiting. Confidence is O(K), the gain lookup O(1), and *P_j* O(m + w), so a decision is O(K + J(m + w)) with *J* = 2 tiers. Memory is O(J(m + w) + 201 J). The shortcut skips *P_j* for most confident inputs.

**Tuned parameters.** *tau* in {1, 3, 10} s and *lambda x bytes* in ten steps from 0 to 0.15.

**Ablations.** Mean of *r* instead of its distribution; raw instead of calibrated confidence as input to the same gain curve; lambda = 0; edge only; P = 1.

## 4. Baselines and what was changed

All are "adapted". Each tunable one has 30 configurations (`policies.grid`).

| ID | Rule as implemented | Changes from the source | Tuned |
|---|---|---|---|
| B1 | Keep the local answer | none | - |
| B2, B3 | Send every input on arrival to edge or cloud | none | - |
| B4 | Send if raw max softmax < theta | One remote tier, picked in tuning | theta x 15, tier x 2 |
| B5a | Most accurate tier with safety x (rtt + transmission) + 2 x service <= budget, decided on arrival | Placement instead of model choice and batching; decision per request; no client-server matching. The factor 2 on service time is from the paper. | window x 3, safety x 10 |
| B5b | Among feasible tiers, send if *accuracy_j - c* > margin and *c* is among the lowest share of recent confidences that the link can carry | The paper solves a small dynamic program over frames waiting at one device. Requests here come from independent devices, so the same principle (lowest confidence first, up to link capacity) is applied online. Two tiers, no resolution choice, temperature instead of per-class Platt scaling. | capacity x 6, margin x 5 |
| B5c | Send if normalised entropy > theta + slope x (rtt + transmission) | **Inspired by** the abstract of [asghari2026] only | theta x 6, slope x 5 |
| B5d | Among actions with risk <= rho and 95th-percentile finish within budget, least risk + time + bytes + switching | Measured instead of known jitter; no permission or energy terms; local answer if nothing is eligible | rho x 3, time x 2, bytes x 5 |
| Oracle | Right if any tier whose answer would be on time is right | Remote times from a separate probe run with the same network seed and no policy load. Approximate. | - |

The sources were read through an automated page reader ([tan2022], [nigade2024], [wolk2026]); the rules above should be checked against the PDFs before the manuscript describes them.

## 5. Choices the protocol leaves open

Fixed before the pilot, except where noted. None was chosen by comparing policies.

| Item | Value | Why |
|---|---|---|
| Devices | 25, each with one open connection to edge and one to cloud; one shared estimator, as at a gateway | "Many devices" is not a number. Together they send 25 requests per second. |
| Warm-up | First 4 s on the base network: connections open and carry one payload each. The condition starts at 4 s and policy traffic with it. Seconds 4 to 10 are discarded too. | Connections must be open before the slow conditions start |
| Timeout | An input not yet started after 5 s is dropped, for every policy. After the measured window the run waits up to 5 s for replies. | Section 6 requires equal timeouts without giving a value |
| Dropping at the deadline instead | Tested on speech, N2 and N8, for B3 and B6: OTA changed by at most 0.1 points, so the 5 s rule stays | Keeps late replies visible |
| Heartbeats | 0.5 s per tier, for every policy, counted in bytes | Policies that send little would otherwise not see the network |
| N7 bursts | 125 requests per second for 1 s on average, 13.9 for 9 s on average | Keeps the mean at 25 |
| B5a and the local answer | B5a decides on arrival, without waiting for it | It does not use the local answer. Change to rule 5 approved by the lead author on December 22, before tuning. The system pilot in Section 6 ran the earlier version. |
| Edge-to-cloud bytes | Bytes are counted on the access link, both directions, including headers and retransmissions | Same definition for both tiers |

**A consequence of the tuning rule.** Every policy is tuned for OTA only. The byte price in B6 is therefore not chosen to save bytes, and H2 tests whatever saving results.

## 6. System pilot (December 22)

48 runs on development people, one at a time, no failed run. Weights were random for timing, and answers came from the pilot's out-of-fold predictions. Policy parameters were guesses, so **the pilot says nothing about which policy is better**. Logs: `system_pilot/`.

| Check | Result |
|---|---|
| Time per full run | 130.5 to 131 s normally; up to 135.6 s when B2 or B3 overloads the link (N2, N4, N6, N7, N8) |
| Generator delay, P99 | worst run 1.6 ms (limit 5 ms) |
| B6 decision time, P99 | worst run 0.30 ms (H7 limit 1 ms) |
| Emulator | no failed writes, no kernel drops; packet lateness P99 at most 0.37 ms |
| Server answers | 816 compared with running the same model directly: all equal |
| CPU of the device core | at most 5% |

**Forecast for the experiments**

| Block | Runs | Hours |
|---|---|---|
| Confirmatory | 640 | 23.4 |
| No-gain dataset | 120 | 4.4 |
| Ablation | 100 | 3.6 |
| Oracle probes (not in the protocol's table) | 95 | 3.5 |
| **Total** | **955** | **about 35** |

This fits December 26 and 27 (48 hours) with about 13 hours to spare, if the machine runs without interruption. Tuning is separate: 30 configurations x 6 policies x 3 datasets is 540 runs, or about 19.6 hours with one mixed run each. Running every configuration under all eight conditions would take over 120 hours.

**Development data are used twice.** The gain curves and the tuning use the same out-of-fold predictions. This can favour B6 slightly during tuning, but not on the test people, who are used for neither.

**Mixed run (tuning method in use, logged in protocol Section 14; chosen by the coordinator, not by the lead author).** One 120 s run passes through all eight conditions, 15 s each, in an order set by the seed. The best mean OTA over the eight parts wins. Its weakness is that queues can carry over between parts and slow changes (N2, N6) are sampled briefly. All policies face the same schedule.
