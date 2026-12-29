> **Redacted copy for publication.** This is the working copy of the protocol with the full, dated change log (Section 14). The text as frozen, redacted in the same way, is `frozen_protocol/04_Research_Protocol_v1.0_redacted.md`.
>
> **What was changed:** personal names were replaced by roles (the lead author, co-author A, co-author B), and the note on where the approval was given was removed. Approval dates and times, who decided what by role, and all scientific content are unchanged. This notice was added.
>
> **The SHA-256 of this copy therefore differs from that of the frozen original,** which is `0826f607d3ad1fd84b1aee13ec01fb90d7a0852e1c32b2fdd5e20c2afb4a1685`. The authors keep the original. The protocol was not registered publicly, so readers cannot verify its date independently.

# 04 Research Protocol

**Version:** 1.0, December 22, 2026. **Status: FROZEN.** Approved by the lead author on December 22, 2026 at 20:13 Saudi time. Any later change must be logged in Section 14.

**Reviewers:** the lead author (questions, thresholds, approval), co-author A (datasets, algorithm fairness), co-author B (network conditions, workloads, deadlines).
**Basis:** the project charter and `phase1_literature/03_Novelty_Assessment.md`. The lead author chose the evaluation-led framing on December 22, 2026.

Values marked **[P]** are choices made for this study, not published standards. They were fixed by the lead author's approval.

## 1. Purpose and claims

The study asks **when offloading inference is worthwhile and when it is unnecessary**, once every method has the same local fallback, and whether adaptive placement then earns its complexity. A tie or a loss for adaptive placement is a valid result and will be reported.

The lead author chose this framing on December 22, 2026, after the pilot gate was missed (Section 2). It keeps the evaluation-led contribution and adds one axis: how much accuracy the cloud can add.

- **Lead (C2, tested by H3):** comparison with an equal local fallback for every method, reported with and without it.
- **Second (C3, partly distinct):** a map of conditions where offloading and adaptive placement help, tie or lose, by cloud accuracy gain, bandwidth, delay, loss, load and deadline.
- **Supporting (C1, not novel):** the decision rule in Section 6, described as an implementation of known ideas.

**What counts as a finding.** With a fallback, if late replies are independent of the input, the gain from always sending is simply the accuracy gap times the share of replies on time. That is arithmetic, not a result. Every static policy's OTA is therefore shown next to this prediction, computed from each tier's test accuracy gap and its measured on-time share. The findings are the departures from it, the effect of congestion that a policy causes itself, the value of choosing which inputs to send, bytes saved at equal accuracy, and verdicts that change with the fallback.

## 2. Pilot result and what it changed

The pilot (`pilot_accuracy_gap/`) compared tiers on people not used for training. Test people were not touched. Gaps are cloud minus local in macro-F1 points, with 95% intervals that resample people.

| Dataset | Local | Edge | Cloud | Cloud minus local | At least 2 points? |
|---|---|---|---|---|---|
| UCI-HAR (21 people) | 94.5 | 93.6 | 93.5 | -1.0 [-1.9, -0.2] | No |
| PAMAP2 (6 people) | 69.3 | 65.3 | 69.6 | +0.2 [-1.7, 2.7] | No |
| WISDM watch (36 people), stronger local model | 71.0 | 73.2 | 73.9 | +3.0 [1.3, 4.5] | **Yes** |
| WISDM watch, our own local model | 70.2 | 73.2 | 73.9 | +3.7 [2.5, 5.1] | Not used for the gate |
| Speech Commands (256 speakers), stronger local model | 94.3 | 95.8 | 96.2 | +1.9 [1.3, 2.7] | **No, just under** |
| Speech Commands, our own local model | 93.8 | 95.8 | 96.2 | +2.4 [1.7, 3.1] | Not used for the gate |

Seeds and epochs: WISDM one seed, 50 epochs; Speech Commands one seed, 30 epochs; UCI-HAR and PAMAP2 25 epochs, two seeds for local and cloud and one for edge.

**Result. The gate is not met.** It needs two datasets and only WISDM passes. At 15 epochs Speech Commands showed +2.5 against the stronger local model. Under a rule written beforehand, longer training replaced that result and the gap fell to +1.9. It is a real gap, but below the threshold, and the threshold is not changed after the fact. WISDM had the same check: its gap moved from +4.5 to +3.7. Against a stronger local model, a widened version of the published MicroHAR, it is +3.0 and still passes, although the interval now reaches below 2.

**Response, chosen by the lead author on December 22, 2026.** Following the charter's fallback, the paper is framed as a study of when offloading is worthwhile and when it is unnecessary. The three datasets are three levels of what the cloud can add: nothing (UCI-HAR), a little (Speech Commands) and more (WISDM). The size of the gap becomes one axis of the operating-region map. The experiments stay the same.

**What it changed**

1. Speech Commands was added after UCI-HAR and PAMAP2 showed no gap.
2. UCI-HAR stays as the case where offloading cannot help. The local model is already as good, so a sound policy should stay local.
3. Offloading only the least confident inputs keeps most of the gain: 20% of Speech Commands clips give 96.4% accuracy against 96.5% for sending all (with our local model), and 50% of WISDM windows match or slightly beat sending all (74.0% against 73.2%, with the stronger local model). The main benefit to test is therefore fewer bytes at equal accuracy (Section 3).

## 3. Research questions and hypotheses

On-time accuracy (OTA) is the share of all requests answered correctly by their deadline. "Points" are percentage points of OTA.

| RQ | Hypothesis | Rejected if |
|---|---|---|
| RQ1. When does adaptive placement beat static placement? | **H1. Capacity-limited conditions** (N2, N4, N8). With equal fallback, B6 beats each of B1, B2 and B3 by at least 1 point, because always sending overloads the link. | Against any of the three, the estimate is under 1 point or the interval includes 0. Judged per dataset and condition. |
| | **H2. Conditions with spare capacity** (N1, N3, N5). B6 is not worse than any of B1, B2 and B3 by more than 1 point, while sending at least 30% fewer bytes than whichever of B2 and B3 has the higher OTA. | Any lower bound is below -1 point, or the lower bound of the byte saving is under 30%. |
| RQ1, method | **H3.** Giving static baselines the same fallback changes the verdict (win, tie, loss) in at least one quarter of dataset-condition-deadline cells. | It changes fewer. |
| RQ2. Fewer late results without losing accuracy? | **H4.** B6 is not worse than local-only (B1) by more than 1 point in any condition. | The lower bound is below -1 in any condition. |
| | **H5.** Among requests sent out, B6 has a lower late-reply share than cloud-only (B3) under N2 to N6 and N8. | The interval includes 0 or favours B3. |
| RQ3. Effect of bandwidth change, congestion and outages? | **H6.** B6 and the strongest literature baseline (B5b) differ in OTA under N2, N4 and N6. Two-sided test. | The interval includes 0. The sign shows which is better. |
| RQ4. Trade-offs among accuracy, tail latency, bytes and overhead? | **H7.** The 99th percentile of B6 decision time is below 1 ms. | It is 1 ms or more. |

For H1 and H2, outages (N6) and bursty requests (N7) are exploratory, because it is not clear in advance which group they belong to.

**Why H1 and H2 are split.** With a fallback, sending everything costs bytes but almost no accuracy: a late reply simply returns the local answer. A check on pilot answers with assumed lateness put adaptive placement only 0.0 to 0.1 points above the best static policy on Speech Commands and 0.4 to 1.1 on WISDM when lateness does not depend on load. The benefit should therefore appear as fewer bytes, or as accuracy only where always sending causes the congestion itself. A single claim that adaptive placement is more accurate everywhere would very likely fail.

**Prediction for the no-gain dataset (descriptive).** On UCI-HAR, B6 should send fewer than 10% of requests **[P]** and stay within 1 point of local-only, while B2 and B3 should gain nothing for the bytes they send. If B6 sends more, its gain estimate is wrong, and that is reported.

**Can H1 be resolved?** OTA depends on the accuracy gap, which on WISDM is 2.5 points (3.3 with the best selective sending), not on the 3.0-point macro-F1 gap. Resampling 15 people from the pilot, the comparison with local-only passes in about 85% of draws when 60% or more of replies are on time, and 77% when 40% are. This is before Holm correction, treats lateness as independent of the input, and covers only one of H1's three comparisons, so H1 as a whole is less likely to pass. A failed H1 may mean too little precision, not absence of an effect, and will be reported with its interval.

**How H3 is counted.** A cell is one main dataset, one condition and one deadline, so there are 48. In each, B6 with its fallback is compared with the better of B2 and B3, first without and then with the fallback for that static policy, and labelled win, tie, loss or unresolved by the rule in Section 4. A cell counts if the label differs. Moves into or out of "unresolved" are counted separately and do not count towards the quarter.

H3 needs care. A fallback can only raise a static baseline's OTA, so the direction is fixed by construction. The hypothesis is therefore about whether the size is enough to change conclusions.

## 4. Outcomes and thresholds

| Type | Measure |
|---|---|
| **Primary** | On-time accuracy with equal fallback |
| Secondary | On-time accuracy without fallback; accuracy and macro-F1 of delivered answers; deadline miss ratio; late-reply share; P50, P95 and P99 end-to-end latency; P50, P95 and P99 uncapped remote latency; bytes per request (co-primary for H2); throughput; decision time; CPU and memory use |

With a fallback, miss ratio and P99 are capped by design. They are never presented alone as evidence for a method, and uncapped remote latency is always shown beside them.

| Threshold | Value | Reason |
|---|---|---|
| Smallest meaningful OTA difference | 1 point **[P]** | The whole cloud-minus-local gap is only about 2 to 3 points, so a 2-point threshold would rule out almost any win. From pilot answers with the current local models, 15 WISDM test people give interval half-widths of about 0.5 to 1.0 points against the best static policy and 1.0 to 2.2 against local-only. |
| Smallest meaningful byte saving | 30% **[P]** | Judgment |
| Allowed accuracy loss against local-only | 1 point **[P]** | Same scale |
| Win / tie / loss | Win: estimate at least +1 and 95% interval above 0. Loss: the mirror image. Tie: 90% interval inside -1 to +1. Otherwise **unresolved**. | Unresolved cells are shown as such, never as ties. |

Bytes are measured volume. No monetary cost is reported.

## 5. Datasets and models

Details, licences, splits and checks are in `05_Dataset_Manifest.md`.

| Role | Dataset | Reason |
|---|---|---|
| Main | WISDM 2019, watch | Largest gap, 18 classes, 51 people |
| Main | Speech Commands v2 | Small gap (gate not passed), 2,618 speakers, and a payload about 7 times larger, so bandwidth matters |
| Boundary case | UCI-HAR | No gap, so offloading should not help |
| Not used | PAMAP2 | No clear gap and too few people; its pilot result is still reported |

- Splits are by person. Test subjects are used only in the final runs.
- Models: local (at most 10,000 parameters), edge (about 80,000), cloud (about 700,000). All are trained on development subjects with one shared recipe and fixed epochs (WISDM 50, Speech Commands 30, UCI-HAR 25), then exported to ONNX Runtime.
- **Gap varied inside each dataset.** Three datasets also differ in sensor, classes and payload, so they cannot isolate the effect of the accuracy gap. Each main dataset therefore gets three local model sizes with the same data and payload: small, main and larger. On WISDM these are MicroHAR (2,594 parameters, gap +6.7 points), widened MicroHAR (7,042, +3.0) and the edge-size model (77,554, +0.7). On Speech Commands they are our small model (3,803), our main model (9,867) and the edge-size model (87,363). Only the main size is emulated. The other two enter the simulated map, with their own device times.
- Five training seeds. Run *k* uses the models from seed *k*, so model variation is part of the interval.
- Calibration (temperature scaling) and gain curves are fitted on out-of-fold development predictions.

## 6. Policies

Each request is first answered by the local model. A policy then decides whether to send the input to the edge or cloud.

| ID | Policy | Uses |
|---|---|---|
| B1 | Local only | nothing |
| B2 | Edge only | nothing |
| B3 | Cloud only | nothing |
| B4 | Confidence threshold, hierarchical inference [alatat2023] | confidence |
| B5a | Deadline and bandwidth, no confidence, in the style of [nigade2024] | network, deadline |
| **B5b** | Calibrated confidence, bandwidth and deadline, in the style of [tan2022]. Strong literature baseline. | confidence, network, deadline |
| B5c | Entropy with bandwidth and round-trip time, in the style of [asghari2026] | confidence, network |
| B5d | Risk, forecast finish and bytes, adapted from [wolk2026] | confidence, network, deadline |
| B6 | Rule below | confidence, latency distribution, deadline, bytes |
| Oracle | Knows each tier's answer and arrival time. Computed afterwards from separate probe runs as an approximate upper bound. | everything |

**B6.** With calibrated local confidence *c*, choose the tier *j* that maximises

    P(T_j <= D - t_elapsed | recent observations) * gain_j(c) - lambda * bytes_j

and keep the local answer if no tier has a positive value. If the reply is late or lost, the local answer is delivered at the deadline.

**Rules for fairness**

1. Every policy has the same models, inputs, serialisation, transport, timeouts and network estimator inputs.
2. Every policy has the same fallback. Results without fallback come from the same logs, by counting a late or lost reply as a miss. This is exact because the fallback does not change what is sent.
3. Every tunable policy gets 30 configurations **[P]** on development subjects, with separate network seeds. The best mean OTA wins. Test data never tunes anything.
4. Adapted baselines are labelled "adapted", with every change listed. B5c is built from the abstract of [asghari2026] only. It is called "inspired by", never a reproduction, and no claim is made about that paper's own performance.
5. B2 and B3 skip waiting for the local answer before sending, so they are not slowed by a step they do not need.

## 7. Testbed

One machine with 4 CPU cores. **All results are emulated and must be labelled so.** Model execution, packets, queues and decisions are real; the network and the device speed are not.

- **Topology:** device, access link, edge, wide-area link, cloud. Cloud traffic crosses both links.
- **Network:** a userspace packet emulator between network namespaces (`emulator_validation/code/netemu.c`), because `tc netem` is unavailable here. It passes real packets and emulates rate, queue, delay, loss, background traffic and outages on both links.
- **Transport:** TCP on connections that stay open during a run and are opened during warm-up **[P]**.
- **Cores:** load generator and policy, emulator, edge server, cloud server, one core each. Edge and cloud cores are the same speed, so the cloud tier represents a larger model farther away, not faster hardware.
- **Device time:** the local model runs for real, but its completion time is set by a device profile of 40 ms **[P]**, with 20 and 130 ms as sensitivity values. Basis: Burzer et al., "MicroHAR", arXiv 2612.11125, measured full int8 deployments on an nRF5340 (Cortex-M33, 128 MHz). Its two smallest neural models take 42.3 and 131 ms per UCI-HAR window, and 7.0 and 23.5 ms on a smaller WISDM input (Table 13). For operation counts like ours, its running example gives 16.3 ms for 0.207M and 33.0 ms for 0.196M (Table 2, estimated by its cost model). Scaling these to our 0.21M to 0.29M-operation models gives about 17 to 49 ms. Our own models have not been timed on a microcontroller.
- **Local model for WISDM:** the widened MicroHAR (0.63M operations), because it is the strongest one under 10,000 parameters. At the paper's rate for MicroHAR it would need about 50 ms, so WISDM uses 50 ms instead of 40 **[P]**.
- **Which local model for speech:** the stronger one (BC-ResNet-1, 2.4M operations) would need roughly 190 to 400 ms by the same scaling, so it would miss the 150 ms deadline and probably the 250 ms one. Proposed: use our 0.28M-operation model in the main runs and the stronger one, with its own device time, as a sensitivity check **[P]**.

**Emulator acceptance (measured December 22, `emulator_validation/`).** Limits: median added delay within 2 ms, P99 within 5 ms, throughput within 5%, and loss consistent with the configured value in an exact binomial test at 5%, Holm-corrected across all lossy cells. In cells with loss, throughput is compared with rate x (1 - configured loss), because loss is applied after the link. If acceptance fails, no confirmatory run starts.

- Delay, throughput and highest-load limits are met in every cell (worst P99 error 0.32 ms).
- Loss passes in all 18 lossy cells (smallest p = 0.0056, limit 0.0028). **The emulator is accepted.**
- **The loss rule was changed after the result was seen.** The original rule, loss inside a separate 95% interval in every cell, was missed in 1 of 18 cells. A perfect emulator would miss at least one with probability 60%, and the validation plan had set out both this problem and the Holm correction before measuring. The lead author chose the corrected rule on December 22, 2026 at 20:01 Saudi time. That approval covers this rule only.

## 8. Conditions, workload and deadlines

Base values: access link 20 Mbit/s and 5 ms one way; wide-area link 100 Mbit/s and 20 ms one way; no loss. All values are **[P]**.

| ID | Condition | Change from base |
|---|---|---|
| N1 | Stable | none |
| N2 | Variable bandwidth | Access link moves among 0.5, 2 and 20 Mbit/s, mean stay 5 s |
| N3 | Added delay | Wide-area link 100 ms one way, with 20 ms jitter |
| N4 | Congestion | Access link 8 Mbit/s with bursty background traffic averaging 80% of capacity |
| N5 | Packet loss | Bursty loss averaging 5% on the access link |
| N6 | Intermittent | Access link down for 2 s on average, every 15 s on average |
| N7 | Bursty requests | Same mean load, with bursts at 5 times the mean rate |
| N8 | Slow link | Access link 1 Mbit/s |

**Details the conditions need** (assumptions used in the emulator check, all **[P]**):

| Item | Value | Why it matters |
|---|---|---|
| Queue | 256,000 bytes per direction | Sets delay under overload: up to 4.1 s at 0.5 Mbit/s |
| N2 | Both directions change together | |
| N3 jitter | Normal, standard deviation 20 ms, redrawn every 200 ms, drawn independently for each direction, packet order kept | Redrawing for every packet while keeping order raised the average delay from 100 to 116 ms. The 200 ms version was measured at a mean of 100.4 ms and a standard deviation of 19.3 ms, with no loss or reordering (`emulator_validation/`). |
| N4 | Background sends 16 Mbit/s for 0.2 s, then nothing for 0.3 s, on average; 80% is offered load | Part of it is dropped when the queue is full |
| N5 | Loss bursts of 3 packets on average | |
| N6 | Up 13 s and down 2 s on average; packets sent in an outage are lost | |

Random conditions vary a lot between 120 s runs: time in outage ranges from about 5% to 23%. Policies share the same schedule, so comparisons are fair, but absolute values from five runs are uncertain.

- **Workload:** many devices send independently, at 25 requests per second in total, Poisson except in N7. Arrivals do not wait for earlier replies, and latency counts from the intended send time, so queueing is not hidden.
- **Deadlines:** 150, 250 and 1,000 ms after the window is complete. Each request draws one at random with equal probability, so a run covers a mixed workload.
- **Why 150 ms and not 100.** On N1 the median transfer to the cloud and back is 53 ms for WISDM and 74 ms for speech, before any model time. After 50 or 40 ms of device time, the cloud could never meet 100 ms for a policy that waits for the local answer. At 150 ms about 47 ms remain for WISDM and 36 ms for speech.

Raw transmission time shows why payload matters, excluding protocol overhead:

| Payload | 0.5 Mbit/s | 1 Mbit/s | 8 Mbit/s | 20 Mbit/s |
|---|---|---|---|---|
| WISDM window, 4,800 bytes | 77 ms | 38 ms | 4.8 ms | 1.9 ms |
| Speech clip, 32,000 bytes (16-bit audio) | 512 ms | 256 ms | 32 ms | 12.8 ms |

At 25 requests per second, sending every speech clip needs 6.4 Mbit/s. That overloads N8, exceeds the slower states of N2, and exceeds what is left in N4. This is intended, since it is where placement should matter.

## 9. Runs

| Block | Cells | Time at 130 s per run |
|---|---|---|
| Confirmatory: 2 main datasets x 8 conditions x 8 networked policies x 5 runs | 640 runs | 23.1 h |
| No-gain dataset (UCI-HAR): N1, N3, N8 x 8 policies x 5 runs | 120 runs | 4.3 h |
| Ablation: 2 datasets x N2, N6 x 5 variants x 5 runs | 100 runs | 3.6 h |
| **Total** | **860 runs** | **31.1 h** |

- Each run has 10 s of warm-up, discarded, then 120 s measured: about 3,000 requests, or 15,000 per cell and 5,000 per cell and deadline. That leaves about 50 requests beyond P99 per deadline.
- Sensitivity to device time (20 and 130 ms) and to the stronger speech model uses the simulator, not extra emulated runs, and is subject to the simulator check below.
- B1 sends nothing, so it is computed from the logged local answers.
- Policies in one run share the same requests, arrival times, deadlines and network seed. Policy order is random within each block.
- The total fits December 26 to midday December 27 only with almost no failures. If December 24 timing shows otherwise, cut sensitivity points, then exploratory conditions (N6 and N7 are exploratory for H1 and H2, but N6 is needed for H5 and H6, so N7 goes first), then the ablation block. Never cut baselines, repetitions or the UCI-HAR block, which is the only level where the cloud adds nothing.
- UCI-HAR runs under one capacity-limited condition, N8, because always sending its 4,608-byte windows needs about 0.92 Mbit/s of a 1 Mbit/s link before protocol overhead. N8 replaces the N5 cell of earlier drafts, so the run time is unchanged. Packet loss on UCI-HAR is therefore not tested.

**Ablations of B6:** mean instead of latency distribution; uncalibrated confidence; no byte penalty; two tiers instead of three; no deadline term.

**Operating-region map.** A full grid over bandwidth, delay, loss, load and deadline is too large to emulate. A trace-driven simulator will fill it, using the measured service times and the real model outputs. It must first reproduce the emulated OTA differences between B6 and the baselines within 1 point in at least 90% of confirmatory cells **[P]**. If it does not, the map shows emulated cells only. Simulated cells are always marked as simulated.

## 10. Analysis

- **Intervals:** paired bootstrap with 10,000 resamples, resampling people and runs together, because windows from one person are not independent.
- **Confirmatory tests:** H1, H2, H4, H5 and H6 on the two main datasets, pooled over the three deadlines, with Holm correction across the family at 5%. H1 needs all three comparisons to pass and H2 needs both parts, so neither needs further correction inside a cell. H3 and H7 are descriptive criteria without a significance test.
- **Exploratory:** each deadline separately, the boundary dataset, ablations, sensitivity and the map. Reported with intervals and without claims of significance.
- **Edge and cloud reported separately.** In the pilot the edge model alone gave 2.3 of the 3.0 points on WISDM and 1.5 of the 1.9 on Speech Commands. Each table therefore shows gain, on-time share and bytes for each tier, and the two-tier ablation tests whether the cloud adds anything beyond the edge.
- **Effect sizes:** difference in points for OTA, ratio for latency quantiles and bytes.
- **Tail latency:** P99 with a run-level bootstrap interval. P99.9 is not reported.
- **Failure cases:** conditions where B6 loses, requests where offloading replaced a right answer with a wrong one, and behaviour just after the network changes.

## 11. Exclusions, failures and stopping

- A run is repeated only if a process crashes, the generator falls behind by more than 5 ms at P99, or the emulator reports dropped work. The rule never looks at OTA. Every failed run is logged and kept.
- More than 10% failed runs in a cell pauses the experiment for diagnosis.
- There is no early stopping for good or bad results, and no runs are added after looking at outcomes.
- If B6 does not beat B5b, that is reported and the map becomes the main result.

## 12. Threats to validity

- One machine, emulated network and assigned device speed: no claim about field deployment or energy.
- Fifteen test people on WISDM: small differences may stay unresolved.
- Speech Commands was added after two datasets failed the pilot, partly because a gap was expected. It then fell just short of the threshold itself. The paper must say so and must report the datasets with no gap.
- Local models have few parameters by choice. Larger local models shrink the benefit, so results are tied to this limit.
- Speech Commands recordings are short clips of single words, not continuous audio.
- The closest IoT-J paper [asghari2026] is known only from its abstract. If the full text turns out to handle deadlines or equalise fallback, the contribution statement must be revised, even after the experiments.

## 13. Review status

| # | Item | Status |
|---|---|---|
| 1 | Final approval of the whole protocol, including the 1-point and 30% thresholds | Approved by the lead author, December 22 (20:13) |
| 2 | Dataset roles, and dropping two recordings of WISDM subject 1649 | Co-author A agreed, as reported by the lead author on December 22 (20:12) |
| 3 | The eight network conditions in Section 8, and 150 ms instead of 100 | Co-author B agreed, as reported by the lead author on December 22 (20:12) |
| 4 | Device times: 40 ms speech, 50 ms WISDM | Co-author A agreed, as reported by the lead author on December 22 (20:12) |
| 4b | Not asked separately, so covered by item 1: the choice of speech local model, the UCI-HAR licence wording (research use only) and the lists of test people | Approved by the lead author with item 1 |
| 5 | Response to the missed gate: done, chosen by the lead author on December 22 | Closed |
| 5b | Loss rule for the emulator: corrected, chosen by the lead author on December 22 (Section 7) | Closed |
| 5c | 10.1109/tcc.2026.3745559: only the abstract is available, so it is cited as related work and not used as a baseline. To be read in full before submission. | Closed for the freeze. Closed for submission: read in full on December 27, 2026 (Section 14) |
| 6 | [asghari2026]: The lead author decided on December 22 (20:12 Saudi time) to continue from the abstract, because the full text is not accessible. It must be read in full before submission. | Closed for the freeze. Closed for submission: read in full on December 27, 2026 (Section 14) |
| 7 | The map is simulated, with emulated anchor points | Approved by the lead author with item 1 |

## 14. Freeze record

**Framing chosen, not frozen.** On December 22, 2026 at 17:59 Saudi time, the lead author chose the "when offloading helps and when it does not" framing.

**Direction approved, not frozen.** On December 22, 2026 at 12:54 Saudi time, the lead author approved the proposed datasets and hypotheses. This covers the direction only. The final version still needs the lead author's approval of the whole document.

| Field | Value |
|---|---|
| Approved by | The lead author |
| Date and time | December 22, 2026, 20:13 Saudi time |
| Approved protocol | `frozen_protocol/04_Research_Protocol_v1.0_approved.md` |
| Its SHA-256 | `0826f607d3ad1fd84b1aee13ec01fb90d7a0852e1c32b2fdd5e20c2afb4a1685` |
| Approved dataset manifest | `frozen_protocol/05_Dataset_Manifest_v1.0_approved.md` |
| Its SHA-256 | `fd4d99b1c5e557ddc8f5b10a649160c2ee223460a76f415183f25112365b5a10` |

The approved copies are exactly the text the lead author approved. This working copy differs from it only in status wording and in this record.

### Change log after the freeze

| Date | Change | Reason | Had confirmatory results been seen? |
|---|---|---|---|
| December 22, 2026, 20:40 Saudi time | **Clarification, not a change of design.** For Speech Commands, the final models are trained on the official train speakers (2,112), and calibration uses their predictions on the official validation speakers (256), who are never trained on. WISDM and UCI-HAR use five folds by person for calibration, then a final model trained on all development people. | Section 5 asks for "out-of-fold development predictions" without saying how for speech. This keeps the split used in the pilot and in the dataset manifest, and calibrates on the same model that is deployed. Five folds would multiply the longest training by about five. | No |
| December 22, 2026, 21:30 Saudi time | **Details filled in, not a change of design.** Values the protocol left open: 25 emulated devices with open connections; connections opened in the first 4 s of warm-up on the base network; an unsent input is dropped after 5 s; heartbeats every 0.5 s for all policies; N7 bursts of 1 s on average, every 10 s. Full list: `06_Algorithm_Design.md`, Section 5. | Sections 6 to 8 require these parts but give no value. They apply equally to every policy. | No |
| December 22, 2026, 21:30 Saudi time | **Extra runs.** The oracle needs 95 probe runs (about 3.5 h) that the table in Section 9 does not count. Total 955 runs, about 35 h. | Section 6 defines the oracle from separate probe runs, but Section 9 gives them no time. | No |
| December 22, 2026, 21:30 Saudi time | **Tuning method, a detail filled in and not a deviation.** Each of the 30 configurations per policy gets one 120 s mixed run on the emulator, passing through all eight conditions in an order set by the seed (network seed 101, not used elsewhere). The best mean OTA over the eight parts wins. **Limitation:** each condition gets only 15 s per run, so slow changes (N2, N6) are sampled briefly and queues can carry over between parts. | Section 6, rule 3 fixes the 30 configurations, development people, separate network seeds and best mean OTA, but not the conditions. Running all eight separately would take over 120 h; this takes about 20 h. Chosen by the project coordinator (Claude) on the implementation thread's recommendation, **not by the lead author**. It can be redone before the confirmatory runs. | No |
| December 22, 2026, 22:01 Saudi time | **Change to a comparison rule (Section 6, rule 5), approved by the lead author.** B5a, like B2 and B3, no longer waits for the local answer before deciding and sending. The local answer is still computed and remains its fallback. | B5a does not use the local answer, so waiting 40 or 50 ms put it at a disadvantage for no reason. The change can only help this baseline. Found during implementation, before any tuning. | No |
| December 23, 2026, 18:45 Saudi time | **Tuned parameters fixed.** `10_Tuning/tuned.json`, SHA-256 `ba4be22bd0341c7a2677a6ae7d7038dc8a430e7b8f8f7673d0695642e73ab09d`, from 540 mixed runs on development people. | Required by Section 6, rule 3, before the test runs. Report: `10_Tuning/00_tuning_report.md`. | No |
| December 23, 2026, 21:03 Saudi time | **Tuning grid kept as it is.** The best B5b values lie at the edge of the tried range on Speech Commands (capacity 0.25) and UCI-HAR (margin 0.2). The range is not extended, and the paper must report this as a limitation. | Co-author A agreed, as reported by the lead author on December 23, 2026 (20:44). | No |
| December 23, 2026, 21:03 Saudi time | **Gates G4 and G5 met; confirmatory runs start on December 23 instead of December 26.** G4: the emulator grid was repeated on the machine used for the runs and passes every limit (worst median error 0.11 ms, worst P99 0.38 ms, 18 of 18 lossy cells under the Holm rule), the full pipeline runs, and run time is known. G5: 28 automated tests pass, all policies ran in 540 tuning runs with identical requests, network and models, and the live-answer mode was rehearsed on development data. Hashes of code, run lists and parameters: `09_Raw_Experimental_Results/frozen_code_and_inputs.sha256`. | The lead author was told the runs would start at once if co-author A agreed. | No |
| December 24, 2026, 02:11 Saudi time | **Correction to the entry on the tuning grid: it named B5b only.** Chosen values at an edge of their range: B5a speech window 5 (highest); B5a ucihar safety 0.6 (lowest); B5a ucihar window 1 (lowest); B5a wisdm window 1 (lowest); B5b speech capacity 0.25 (lowest); B5b speech margin 0 (lowest); B5b ucihar margin 0.2 (highest); B5b wisdm margin 0 (lowest); B5c speech slope 0 (lowest); B5c ucihar slope 0 (lowest); B5d speech rho 0.2 (lowest); B5d speech w_bytes 0 (lowest); B5d ucihar rho 1 (highest); B5d ucihar w_bytes 0.2 (highest); B6 ucihar cost 0 (lowest); B6 ucihar tau 1 (lowest). All 30 B5a configurations tied on UCI-HAR, so that choice is arbitrary. Values of 0 are natural limits. No range is extended and the paper must report the full list. | Co-author A was first asked about B5b only. The lead author was then asked to tell co-author A about B5a, B5d and B6 as well, and answered on December 24, 2026 (01:41) with a short message read as "co-author A has not changed their mind". | Confirmatory runs were under way; no accuracy had been looked at. |
| December 25, 2026, 08:30 Saudi time | **All 955 runs finished; none failed and none was repeated.** Integrity was checked before any accuracy was computed: settings, requests and network schedules are identical across policies in all 95 cells, and all logged answers equal direct model runs. Emulator lateness exceeded 1 ms at P99 in 49 runs (worst 2.7 ms, against 0.38 ms in the acceptance test); this is within the 5 ms limit and is not a reason to repeat a run under Section 11, but the paper must state it. Report: `09_Raw_Experimental_Results/summaries/README.md`. | Record of completion. Descriptive means only; the tests in Section 10 have not been run. | Yes, from this point on. Any later change to the analysis must be logged as made after the results were seen. |
| December 25, 2026, 13:43 Saudi time | **Analysis details filled in; written before any test or interval was computed, but after the descriptive means were seen.** (1) Bootstrap: runs and people are drawn separately with replacement and crossed; every policy in a comparison uses the same draws. (2) Test family for Holm, 32 tests: H1 six cells (N2, N4, N8 x 2 datasets), H2 six cells (N1, N3, N5 x 2), H4 one test per dataset (it must hold in all eight conditions, so the largest p counts), H5 twelve cells, H6 six cells. (3) The p-value is twice the smaller bootstrap tail, so it agrees with the 95% interval; all bounds, including the non-inferiority bounds of H2 and H4, come from the 95% interval. H1 also needs an estimate of at least 1 point. (4) H2: the reference for bytes is whichever of B2 and B3 has the higher mean OTA in that cell. Bytes exist only per run, so their interval resamples runs. (5) H3: the better of B2 and B3 is chosen once per cell, by OTA with fallback; the count when it is chosen separately for each comparison is also shown. (6) Checks reported beside the results: H4 counted as 16 tests, and a t-interval over the five run differences, because five runs are few for a bootstrap. | Sections 3, 4 and 10 leave these open. | Yes, means only (`09_Raw_Experimental_Results/summaries/`) |
| December 25, 2026, 13:53 Saudi time | **Section 10 analysis done as logged above.** Verdicts: H1 in 2 of 6 cells, H2 in 5 of 6, H3 met (13 of 48), H4 on both datasets, H5 in 11 of 12, H6 in none, H7 met. Two program errors were corrected after a first run: the t-interval check against B1 and the arithmetic prediction for static policies. Neither affects any test. Repeating the random draws with two other seeds was added as a check. Report: `10_Statistical_Analysis/README.md`. The simulated map and the device-time sensitivity are not done. | Record of completion and of corrections. | Yes |
| December 25, 2026, 14:01 Saudi time | **Disclosure: the testbed's TCP used BBR version 1.** It is the default of this machine's kernel; we did not choose it and had not recorded it. Earlier files say only "TCP". Results under loss and congestion may differ with CUBIC. | Found while building the simulator. The paper must state it. | Yes |
| December 25, 2026, 14:01 Saudi time | **Simulator fixed before being compared with any confirmatory run.** Packet-level simulation in virtual time: same link rules as the emulator, TCP with BBR, and the testbed's own policy, estimator, workload and outcome code; server times drawn from the tuning runs. It was developed on development runs only (47 pilot and 540 tuning runs; largest OTA error on the tuning runs 0.46 points). SHA-256 of `netsim.c`, `simulate.py` and `run_sched.py` joined starts with 4f39dc6487d8507e. **Check (Section 9):** a cell is one main dataset, one condition and one of the eight comparisons of B6 with B1 to B5d, so 128 cells; the mean difference over the same five seeds must be within 1 point of the emulated one in at least 90%. Because most differences are small, the share that would pass with a constant difference of zero is shown beside it, together with errors in lateness, bytes and accuracy without fallback. The simulator is not changed after this comparison. | Section 9 asks for this check but gives few details. | Yes, but not used to build it |
| December 25, 2026, 14:01 Saudi time | **Map and sensitivity runs defined before being run; all are simulated and exploratory.** Map: access link 0.5, 1, 2, 4, 8, 20 Mbit/s; wide-area delay 20, 50, 100 ms one way; bursty loss 0, 2, 5%; load 12.5, 25, 50 requests/s; the three deadlines; both main datasets; three local model sizes; policies B1 to B6; ten network seeds (301 to 310), model seeds 1 to 5 twice. All values except the two extra loads and the extra local models lie inside the range used by N1 to N8. Labels follow Section 4. Device times of the other local sizes follow the operation counts at the main model's rate: WISDM small 14 ms, large 235 ms; speech small 15 ms, large 275 ms. A second version keeps the main device time, to isolate the accuracy gap. Device-time sensitivity: 20 and 130 ms under N1 to N8. Stronger speech model (BC-ResNet-1): 190 and 400 ms, the ends of the range in Section 7. Tuned parameters stay as fixed for the main local model; calibration is refitted from each model's out-of-fold development predictions. | Sections 5, 7 and 9 name these runs without all values. | Yes |
| December 25, 2026, 14:58 Saudi time | **Simulator check passed (128 of 128 cells within 1 point); map and sensitivity runs done as planned above.** The simulator was not changed after the check. Differences without fallback agree less well (113 of 128). Main addition to the conclusions: B6 needs a device that answers well before the deadline. Report: `10_Statistical_Analysis/simulated_map/README.md`. | Record of completion. | Yes |
| December 25, 2026, 14:59 Saudi time | **Reply times of the simulator compared with the emulator, after the map runs.** Close on a stable link, but medians are wrong by 12 to 74% under congestion (N2, N4, N8). The simulator was not changed, and no latency result is taken from it. | Found while writing unit tests; unplanned, descriptive. | Yes |
| December 25, 2026, 16:14 Saudi time | **Fixes to scripts and instructions after the reproducibility audit.** Frozen files unchanged. `finalize_runs.py` drops the faulty field `ota_arithmetic` and takes the model folder as an argument; `simulator/answers.py` reads the tuning logs from their delivered place; `check_environment.py` refuses to start runs if TCP is not BBR; run instructions completed. | Summaries, oracle and simulator tables rebuilt with the fixed scripts are identical to the delivered ones. | Yes |
| December 27, 2026, 14:28 Saudi time | **Closest papers read in full; no change of design.** [asghari2026], [chen2026tcc] (10.1109/tcc.2026.3745559) and [chen2026slotrace] were read in full on December 27 from copies supplied by the lead author. The condition about [asghari2026] in the limitations was met: that paper handles deadlines, but no equal fallback was found in it. The contribution statement in the manuscript was therefore revised, and B5c is described there as not testing that method. The plan of [chen2026tcc] was not tested and is named as a limitation. Open items 5c and 6 in Section 13 are closed. No experiment, threshold, hypothesis or analysis changed. | Section 13 required reading these papers before submission. | Yes |
| December 27, 2026, 14:57 Saudi time | **EXPLORATORY addition, logged before any run of it: a policy adapted from ConfRoute [chen2026slotrace], called CR-A.** *Literal version:* ConfRoute minimises energy under a limit on late replies. Here the local answer is always computed, is never late and has no queue, so all terms of its rule are smallest for local and it equals B1 apart from its 0.5% exploration (5% in warm-up). It is not run. *Adapted version:* conformal risk (Eq. 5, 6), violation queues (Eq. 7), the drift-plus-penalty rule (Eq. 8), exploration and the paper's fixed values are kept. **Changed: the penalty is expected error, not energy;** classes are the three deadlines; predictions come from our shared estimator; the queue term uses remote waiting time; it decides after the local answer. It uses the gain curves of B6. It must not be presented as a reproduction of ConfRoute. *Tuning:* 30 configurations, V in .03, .1, .3, 1, 3, 10 and epsilon in .01, .05, .1, .2, .5, one 120 s mixed development run each, network seed 101, same selection rule as Section 6. *Test:* WISDM and Speech Commands, N1 to N8, seeds 1 to 5, same requests, networks, models and fallback as before, 80 runs, with 80 fresh B6 runs in the same random order, because the machine has restarted since the confirmatory runs. UCI-HAR is left out for time. *Analysis:* on-time accuracy difference with intervals and the 1-point labels of Section 4, bytes and late share; no p values and no change to H1 to H7. The main comparison is with the fresh B6. Comparisons with B1, B2, B3 and B5b use the confirmatory runs and are flagged if fresh and old B6 differ by more than 0.5 points in any cell. Whatever the outcome, it is reported. SHA-256 of `confroute.py` starts with ea23d677adcee57b. | Requested by the lead author on December 27, 2026, after the results were known. | Yes |
| December 27, 2026, 15:04 Saudi time | **EXPLORATORY check of the statistics, logged before it was run.** Three questions: does any verdict change if the better of B2 and B3 is chosen again inside each bootstrap resample (the frozen analysis chooses it once per cell); how do verdicts depend on the correction for multiple comparisons; and is the tie rule a valid equivalence test, with and without a correction. Code and output: `reproducibility_audit/statistics_check/`. The frozen analysis, its verdicts and its files stay as they are. | Requested by the lead author on December 27, 2026, after the results were known. | Yes |
| December 27, 2026, 15:08 Saudi time | **EXPLORATORY addition, logged before any phone measurement: running time of our local models on one Samsung Galaxy phone.** *Question:* how does a real device compare with the assumed device times (50 ms WISDM, 40 ms speech and UCI-HAR; 14 to 400 ms for the other local sizes)? *Method:* the ONNX files of seed 1 run in the phone's browser with ONNX Runtime Web 1.29.0 (WebAssembly, SIMD, one thread). **This is not the native runtime of the testbed.** Inputs are synthetic, because the operations do not depend on the input; answers are first compared with native ONNX Runtime. Time runs from raw input to class scores and includes log-mel extraction for speech. *Plan:* three sessions of 4 x 100 back-to-back runs per model in random order, then 40 runs per main model at one request per second, as each device sends in the experiments. The paced times are the main result, because the processor slows down between requests. Phone, Android version, browser and battery state are recorded. *Analysis:* median, P95 and maximum per model, per session and pooled; no test. A session during which the page was hidden is kept, flagged, left out of the summary and repeated; nothing else is dropped. *Limits:* one phone, which is far more capable than the microcontroller assumed in the paper, so this validates neither the assumed device times nor the emulated results, and no experiment is changed or repeated because of it. The result is reported whatever it is. Code: `phone_timing/`; SHA-256 of `bench.js` and `data.json` joined starts with c61565e4e8bc9c0f. | Requested by the lead author on December 27, 2026, after the results were known. | Yes |
| December 27, 2026, 15:09 Saudi time | **FOLLOW-UP EXPERIMENTS, exploratory, logged before any run of them.** They are not part of the protocol frozen before the results, and no confirmatory result, hypothesis or original baseline changes. The CR-A entry of 14:57 belongs to them too. All: same fallback, requests, networks, models and deadlines; decisions use only past and present information. Tuned policies get 30 configurations with one 120 s development run each (seed 101). Tests on WISDM and Speech Commands, N1 to N8, five seeds; intervals and 1-point labels of Section 4, no p values. **(1) Chen-MDP adapted (CHEN)** from [chen2026tcc]: state is unfinished requests, confidence level and deadline; probabilities of its Eq. 12 to 15; solved before the runs from development data. Changes: 25 devices as one stream with a nominal gap of 40 ms, service rate stands for the shared link, confidence levels drawn independently because our inputs are not video, edge only because the paper has one server. Compared with **B6 limited to local and edge (B6E)**, same tiers, parameters of B6 not tuned again. **(2) UGSI-inspired** from [asghari2026], beside the original B5c, which stays: calibrated entropy, minimum bandwidth, online threshold. As printed, Eq. 14 lowers the threshold after late replies, which sends more, while the text says the opposite. Both are run and tuned separately: **UGSI** follows the text (threshold moves towards its base plus the dual variable), **UGSIP** is Eq. 14 as printed. No split model; one remote tier, tuned. **(3) Wider tuning ranges** for policies whose chosen value lay at an edge that is not a natural limit: B5a (WISDM, speech), B5b and B5d (speech); UCI-HAR: B5b, B5d, B6. B5a on UCI-HAR is left out because it never sends there. B6 is not at an edge on WISDM or speech. The best of old and new configurations wins by the same rule; if the old one wins, nothing is run again. These policies then had more than 30 configurations, which favours them. A new edge value is reported, not extended again. **Order:** CR-A; CHEN, UGSI, B6E; wider ranges; UGSIP; UCI-HAR. **If time is short, UCI-HAR is dropped first, then UGSIP,** and this is reported. Code hashes: `extra_policies.py` 507f7e48d315261a, `chen_tables.json` 13abeb8a41dd8e5f. | Requested by the lead author on December 27, 2026, after the results were known. | Yes |
| December 27, 2026, 15:10 Saudi time | **Follow-up Experiments, one range changed before any run of UGSI or UGSIP.** Minimum bandwidth is tried at 0.25, 1 and 5 Mbit/s instead of 1, 3 and 10. In a simulator check on development data the lowest value equalled the 1 Mbit/s link of N8, so the policy could almost never send there. The paper itself uses 10 Mbit/s with links of 5 to 50 Mbit/s. `extra_policies.py` now starts with 2835ed0a9961e224. | Avoids an unfair limit on this policy. | Yes |
| December 27, 2026, 15:13 Saudi time | **Result of the statistics check, and a deviation found.** No confirmatory verdict changes and the H3 count stays 13, also when the better static policy is chosen again in each resample. *Deviation:* the bootstrap drew people from numbered slots (1,651 for the 15 WISDM people, 25 for the 9 UCI-HAR people), so the number of people per resample varied. Drawing the real people moves interval limits by at most 0.17 points and changes no confirmatory verdict or H3 label. The frozen results are kept. *Caveat for the paper:* the labels behind H3 are not corrected for multiple comparisons; with a Holm correction over the 48 cells, 7 of the 13 ties remain. Details: `reproducibility_audit/statistics_check/README.md`. | Result of the check logged at 15:04. | Yes |
| December 27, 2026, 15:14 Saudi time | **Coding error in the bootstrap, found by the audit.** Resamples on WISDM and UCI-HAR drew person numbers (1,651 and 25 slots) instead of the 15 and 9 real people. No confirmatory verdict or H3 label changes, and limits move by at most 0.17 points. The frozen analysis stays as it is. The Follow-up Experiments draw the real people, for old and new runs alike; their analysis script `follow_analysis.py` was written before any of their test runs. | `reproducibility_audit/statistics_check/README.md`; known issue in `07_Source_Code/README.md`. | Yes |
| December 27, 2026, 16:56 Saudi time | **Phone timing: the phone is an Honor with Android 14, not a Samsung Galaxy.** Logged before any phone measurement; no run had been saved. The page, models, plan, analysis and limits of the earlier entry stay the same. The exact model is recorded with the result. | The lead author reported that this is the phone available. | Yes |
| December 27, 2026, 17:31 Saudi time | **Follow-up Experiments, CR-A tuned:** WISDM V 10, epsilon 0.2; speech V 3, epsilon 0.2. **V = 10 is the highest value tried.** The range is not extended, as logged. 60 development runs, none failed. The machine was off from about 15:20 to 15:38 while the session was idle; the run in progress was repeated. | Required before the test runs. | Yes |
| December 27, 2026, 17:55 Saudi time | **Phone timing done as planned.** Honor X5b (GFY-LX2), Android 14; three of three sessions usable. Paced medians: WISDM 5.9 ms, speech 25.9 ms (23.1 of it log-mel extraction in our JavaScript), UCI-HAR 3.3 ms, against assumed 50, 40 and 40 ms. **Difference from the instructions, not the plan:** the page ran in the WebView of the Claude app instead of Chrome. No experiment, setting or verdict changed. Report: `phone_timing/README.md`. | Record of completion. | Yes |
| December 27, 2026, 23:18 Saudi time | **Follow-up Experiments, CR-A done.** 160 test runs, all valid. Against fresh B6 with the local fallback: 16 of 16 cells tie. Without it: 5 wins for CR-A, 8 ties, 3 unresolved. Fresh and old B6 differ by at most 0.23 points. Exploratory; no confirmatory result changes. Report: `10_Statistical_Analysis/follow_up_experiments/README.md`. | Record of completion. | Yes |
| December 28, 2026, 03:41 Saudi time | **Follow-up Experiments, adapted Chen and UGSI tuned.** Development data only, 120 runs, none failed. CHEN: WISDM bins 5, window 100, n_max 10; speech bins 10, window 100, n_max 10. UGSI (corrected form): WISDM tau0 0.05, minimum bandwidth 0.25 Mbit/s, cloud tier; speech tau0 0.05, 1 Mbit/s, edge tier. **At a range edge:** Chen's window 100 on both datasets (highest tried) and UGSI's 0.25 Mbit/s on WISDM (lowest tried); Chen's bins had only the two values 5 and 10. Ranges are not extended, as logged. | Required before the test runs of this batch. | Yes |
| December 28, 2026, 12:34 Saudi time | **Follow-up Experiments, adapted Chen, B6 on the same tiers, and corrected UGSI done.** 244 test runs, all valid. With the local fallback: CHEN and B6E tie in 16 of 16 cells, and CHEN sends 4 to 48% fewer bytes. UGSI against B6: 0 wins, 8 ties, 5 losses, 3 unresolved. Exploratory; no confirmatory result changes. Report: `10_Statistical_Analysis/follow_up_experiments/README.md`. | Record of completion. | Yes |
| December 28, 2026, 13:59 Saudi time | **Follow-up Experiments, wider tuning on WISDM and speech.** 36 development runs, none failed. The best of old and new values wins. The old choice stays for B5a on WISDM (window 1, safety 0.9), B5a on speech (5, 1.25) and B5b on speech (capacity 0.25, margin 0), so they are not tested again. Only B5d on speech changes: rho 0.1 instead of 0.2, w_time 0.1, w_bytes 0. rho 0.1 is inside the new range (0.05 to 0.15 were added); w_bytes 0 is a natural lower limit. | Required before the test runs of this batch. | Yes |
| December 28, 2026, 15:28 Saudi time | **Follow-up Experiments, wider tuning on WISDM and speech done.** 44 test runs, all valid. The new B5d setting on speech ties with the old one in 8 of 8 cells, with and without the fallback. Exploratory; no confirmatory result changes. Report: `10_Statistical_Analysis/follow_up_experiments/README.md`. | Record of completion. | Yes |
| December 28, 2026, 15:49 Saudi time | **Addition to the 13:59 entry on wider tuning.** w_time of B5d on speech was only tried at 0 and 0.1, in the original tuning and here, so its chosen value 0.1 is the highest tried. It was not widened. | Completeness of the edge report. | Yes |
| December 28, 2026, 17:40 Saudi time | **Follow-up Experiments, UGSI with Eq. 14 as printed (UGSIP) tuned.** 60 development runs, none failed. WISDM tau0 0.4, minimum bandwidth 0.25 Mbit/s, cloud tier; speech tau0 0.2, 0.25 Mbit/s, edge tier. **At a range edge:** tau0 0.4 on WISDM (highest tried) and 0.25 Mbit/s on both datasets (lowest tried). Ranges are not extended, as logged. | Required before the test runs of this batch. | Yes |
| December 28, 2026, 20:45 Saudi time | **Follow-up Experiments, UGSI with Eq. 14 as printed done.** 84 test runs, all valid. Against B6 with the fallback: 0 wins, 9 ties, 2 losses, 5 unresolved. Exploratory; no confirmatory result changes. Report: `10_Statistical_Analysis/follow_up_experiments/README.md`. | Record of completion. | Yes |
| December 28, 2026, 21:15 Saudi time | **Follow-up Experiments, wider tuning on UCI-HAR.** 14 development runs, none failed. B5d (rho 1, w_time 0.1, w_bytes 0.2) and B6 (tau 1, cost 0) keep their old settings, so they are not tested again. B5b changes: capacity 0.25 and margin 0.5 instead of 0.5 and 0.2. **Both new values are at an edge of the wider range** (lowest capacity, highest margin); the range is not extended again, as logged. The new B5b gets 15 test runs (N1, N3, N8). This batch has no fresh B6 beside it, so the new B5b is compared with the original B6 runs. | Required before these results are seen. | Yes |
| December 28, 2026, 21:48 Saudi time | **Follow-up Experiments complete.** UCI-HAR: 15 test runs of the new B5b, all valid; it ties with B6 in 3 of 3 cells and hardly ever sends. In total 837 runs (290 for tuning, 547 for testing), all valid. No batch was dropped. *Change to the analysis script after these runs:* `follow_analysis.py` now also compares the original B6 with the new B5b, because this batch has no fresh B6. No other comparison changed. No confirmatory result changes. | Record of completion. | Yes |
| December 28, 2026, 23:42 Saudi time | **Follow-up Experiments, batch e: B6E tuned with the budget of CHEN. EXPLORATORY, added after the result of the untuned B6E was known** (16 ties with CHEN, which sends fewer bytes). *Why:* CHEN had 30 configurations per dataset, while B6E used the setting of the full B6. *Tuning:* the 30 configurations of B6 (tau 1, 3, 10; cost 0, 0.0025, 0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.1, 0.15), local and edge only, WISDM and speech, development data, one 120 s run each, seed 101, the selection rule of CHEN (best mean on-time accuracy, exact ties to fewer requests sent). The range is not extended if a value lies at an edge. *Test:* only where the setting changes: N1 to N8, seeds 1 to 5, same requests, networks, models and fallback, plus one CHEN control run per cell (seed 1), shuffled together. *Comparisons:* CHEN against tuned B6E, tuned against untuned B6E, tuned B6E against full B6 and B5b, with and without the fallback. The result is reported whichever way it goes, and the untuned results stay as they are. | Requested by the lead author: equal tuning budget for the comparison in Section VI-G. | Yes |
| December 29, 2026, 00:04 Saudi time | **EXPLORATORY addition, logged before any measurement: a small test on real hardware (phone, home Wi-Fi, computer).** Not part of the frozen protocol. *Setup:* the lead author's phone is the device and the lead author's Windows computer the edge; there is no cloud. The phone runs the local model in its browser (ONNX Runtime Web, one thread, in a worker); the computer runs the edge model in native ONNX Runtime, one thread. Model seed 1, WISDM and Speech Commands. *Policies:* B2 (send on arrival) and B6 limited to local and edge, with its frozen parameters, calibration and estimator constants; B1 is computed from the logged local answers. *Requests:* one per second at fixed times, as from one sensor; deadlines 150, 250 and 1,000 ms drawn at random; B2 and B6 get the same requests. Blocks of 6 discarded and 120 measured requests; two sessions of four blocks per position, in an order drawn beforehand; near the router, then, if the lead author has time, far from it. *Inputs:* random items of the test people, no item in two sessions. Development people cannot be used, because the models have seen them. *Outcomes:* as in `metrics.py`: on-time accuracy with fallback and, from the same log, without it; late and lost replies; reply, round-trip, local, decision and server times. Bytes are application bytes including WebSocket headers and heartbeats, **not** bytes on the link as in the testbed. *Analysis:* descriptive, per position, dataset and policy; no test and no claim of a difference in accuracy, because 240 requests per cell cannot resolve a few points. *Rules:* the first completed run of each position counts; a block during which the page was hidden is kept, flagged, left out and repeated at the end; nothing else is dropped. *Differences from the testbed:* one device with its own estimator at 1 request per second instead of 25 sharing one; WebSocket instead of plain TCP; a browser cannot drop a request still waiting in the send buffer; the operating systems' TCP. *Limits:* one phone, one computer, one home network, no cloud, no energy. It cannot validate the emulated network or the assumed microcontroller times. Reported whichever way it goes if complete by the end of December 30; otherwise left out, and that is recorded. Code: `wifi_test/`; SHA-256 of `plan.json`, `run.js`, `policy.js`, `worker.js`, `server.py` and `analyse.py` joined starts with e23934f62dfed8de. | Chosen by the lead author on December 28, 2026, after the results were known. | Yes |
| December 29, 2026, 00:14 Saudi time | **Follow-up Experiments, batch f: UGSI against B6 on the same tiers. EXPLORATORY, added after the earlier UGSI results were known.** *Why:* UGSI and UGSIP use one remote tier and the full B6 can choose between two, so the earlier comparison mixes the decision rule with the number of options. Both chose the edge on speech and the cloud on WISDM. *Speech:* UGSI and UGSIP against B6E, untuned and tuned (batch e). *WISDM:* against B6C, a new policy that is B6 limited to local and cloud. *Tuning of B6C:* the 30 configurations of B6, development data, one 120 s run each, seed 101, the rule of batch e; the range is not extended. *Test:* N1 to N8, seeds 1 to 5, whatever setting is chosen, plus one UGSI control run per cell (seed 1). *Comparisons:* UGSI and UGSIP against tuned B6C, and tuned B6C against full B6 and B5b, with and without the fallback. *Remaining difference:* the 30 configurations of UGSI also covered the choice of tier (15 per tier), while B6C gets 30 for one tier. The result is reported whichever way it goes. Policy code: `policies.py` in a separate build folder, so that batch e, which is running, is not touched. The existing results stay. | Requested by the lead author: compare UGSI and B6 with the same options. | Yes |
| December 29, 2026, 00:15 Saudi time | **Wi-Fi test, clarified before any result was received.** Main outcomes are latency and deadline misses. Accuracy is reported without any claim, because the sample is small and these test people were already used in the confirmatory runs, so it is not fresh evidence. B6 runs with the parameters tuned with the cloud available (tau 3, cost 0.005 on both datasets), restricted to local and edge. A separate tuning of B6 without the cloud is under way; whatever it selects, this test keeps the setting above. | Advice of the experiments thread. | Yes |
| December 29, 2026, 01:59 Saudi time | **Follow-up Experiments, B6E tuned (batch e).** 60 development runs, none failed. WISDM: tau 1, cost 0.01; speech: tau 10, cost 0.01 (untuned: tau 3, cost 0.005 on both). **At a range edge:** tau 1 on WISDM (lowest tried) and tau 10 on speech (highest tried); not extended, as logged. On development data the untuned setting ranks seventh of 30 on both datasets, 0.23 points (WISDM) and 0.10 points (speech) behind. Both settings change, so there are 96 test runs, already started. | Required before the test results of this batch are seen. | Yes |
| December 29, 2026, 02:40 Saudi time | **Wi-Fi test: first run complete, and an error of ours found in it.** Both positions usable, 1,920 requests, none lost. The page copied a whole input file to the worker for each local inference, which delayed the local answer (median 23 ms speech, 7 ms WISDM) and so every reply of B6; B2's replies are not affected. The first run is kept and reported with this error. The copy is fixed. **If the lead author repeats the test with the fixed page, the repeat uses the same plan, requests and analysis; both runs are reported, and the repeat is the main one because of the error, whatever it shows.** Report: `wifi_test/README.md`. | Found when model time and local answer time were compared. | Yes |
| December 29, 2026, 05:24 Saudi time | **Follow-up Experiments, batch e done (tuned B6E).** 96 test runs, all valid; 16 CHEN controls within 0.20 points of the earlier runs. CHEN against tuned B6E with the fallback: 16 of 16 ties. CHEN's bytes: -3% to +1% in 7 WISDM cells, -23% in WISDM N4, 15 to 37% fewer on speech. Exploratory; no confirmatory result changes. Report: `10_Statistical_Analysis/follow_up_experiments/README.md`. | Record of completion. | Yes |
| December 29, 2026, 06:29 Saudi time | **Follow-up Experiments, B6C tuned (batch f).** WISDM, 30 development runs, none failed: tau 1, cost 0.02. **tau 1 is at a range edge** (lowest tried); not extended, as logged. The setting of the full B6 (tau 3, cost 0.005) ranks 15th of 30 on development data, 0.33 points behind. 48 test runs follow. | Required before the test results of this batch are seen. | Yes |
| December 29, 2026, 08:14 Saudi time | **Follow-up Experiments, batch f done (tuned B6C).** 48 test runs, all valid; 8 UGSI controls, 7 within 0.07 points of the earlier runs and one (N4) 0.59 points away. WISDM with the fallback: UGSI against B6C 1 tie, 4 losses, 3 unresolved; UGSIP against B6C 5 ties, 1 loss, 2 unresolved; B6C against the full B6 7 ties and 1 loss (N3). Exploratory; no confirmatory result changes. Report: `10_Statistical_Analysis/follow_up_experiments/README.md`. | Record of completion. | Yes |
| December 29, 2026, 08:22 Saudi time | **Correction to the report of batch e.** The logged comparison of tuned B6E against B5b was computed but left out of the report. Now added: with the fallback 10 ties, 1 loss (WISDM N7, 1.03 points), 5 unresolved. No number changes. | Found by the reproducibility check. | Yes |
| December 29, 2026, 10:43 Saudi time | **Wi-Fi test repeated with the fixed page; this is the main result.** Both positions complete, 1,920 requests, none lost. Late replies: B2 19 of 960 sent, B6 9 of 309; at 150 ms, 13 of 294 and 8 of 95. B6 used 59 to 78% fewer application bytes. The first run stays reported beside it. No verdict of the study changes. Report: `wifi_test/README.md`. | Record of completion. | Yes |
