# Emulator validation plan

Written December 22, 2026, before any acceptance measurement. Limits come from Section 7 of protocol v0.5 (not frozen) and are not changed here. This is a test of the instrument. No dataset, model or policy is used, and no confirmatory run is made.

## What is tested

A new emulator (`code/netemu.c`) replaces the Python feasibility probe, which had delay and independent loss only: no bandwidth limit, queue, edge/cloud topology, or time-varying link.

## Definitions the protocol leaves open

| Term | Definition used |
|---|---|
| Added delay | Measured one-way delay minus configured propagation delay minus serialisation time (IP packet bits / configured rate). No baseline is subtracted. Limits apply to the absolute value of the median and to the 99th percentile of the absolute error. |
| Measured one-way delay | Kernel receive timestamp minus sender timestamp taken just before the send call. Same clock. |
| Throughput | IP bytes received per second when 1.5 times the configured rate is offered over UDP. TCP goodput is reported but not judged. |
| Loss | Lost probes / sent probes at a load far below the rate, so the queue never drops. |
| Highest planned load | 125 speech clips per second of 32,000 bytes (N7 burst: 5 x 25 per second), all sent over the 20 Mbit/s access link, with the other three cores busy. This offers about 33 Mbit/s, so the queue overflows on purpose. |

## A. Acceptance grid

Delay 0, 20, 100 ms x rate 1, 4, 20 Mbit/s x loss 0, 5% = 18 settings, each measured in both directions = 36 cells. Three runs per setting with seeds 1, 2, 3; 6,000 evenly spaced 200-byte probes per direction and run. The verdict uses the three runs pooled (18,000 probes); each run is also reported.

- Delay: median error within 2 ms, P99 within 5 ms.
- Throughput: within 5%.
- Loss, 5% cells: 5% configured rate inside the exact 95% binomial interval of the observed loss. Loss, 0% cells: exactly zero lost.

**Known problem with the loss rule.** With 18 lossy cells, a perfect emulator fails at least one 95% interval with probability 1 - 0.95^18 = 60%. Both results will therefore be given: the rule exactly as written, and exact binomial tests with Holm correction at 5% across the 18 cells. If they disagree, that is reported as a decision for the protocol, not settled here. Seeds are not changed to obtain a pass.

## B. Highest planned load

Three runs of 60 s. Every packet is compared with an independent Python model of a finite first-in-first-out queue fed with the real send times. Same delay limits, applied to measured minus model delay. Throughput within 5% of 20 Mbit/s. Drop counts are compared with the model.

## C. Planned conditions N1 to N8 (descriptive)

Edge and cloud paths, 120 s each. No pass or fail, because the conditions are still under review. Reported: realised delay, loss, bandwidth share, background load and outage share.

## D. Emulator self-checks

Lateness of every packet leaving the emulator, and counts of any dropped work, are logged in every run, as Section 11 of the protocol needs.

Failed or repeated runs are kept and listed.

## Addendum, December 22, 2026: after a smoke test, before the acceptance runs

The smoke test (seed 99, 600 probes per cell, `results/smoke_seed99.jsonl`) checked that the tools work. It is not used for the verdict. Its results had been seen when these changes were made:

1. **Throughput with loss.** Loss removes packets after the link has sent them, so 5% loss lowers received throughput by 5% on its own. In lossy cells throughput is compared with rate x (1 - configured loss). The uncorrected figure is also reported.
2. **Shorter runs, same probe count.** Probes are 100 bytes at 600 per second (still 6,000 per direction and run). Saturation lasts 5 s. TCP goodput is measured with seed 1 only.
3. **Two settings at once.** The access link and the wide-area link each carry a different setting in the same run. The links are independent, and sharing the emulator's core makes the test stricter. Both links are therefore tested.
4. **Part B:** three runs of 30 s. The path is device to cloud, crossing both links.
5. **Part C:** 20 to 90 s per condition, long enough for the random states in N2, N4 and N6. N7 changes the workload, not the network, and is covered by Part B. Details the protocol does not define are listed as assumptions in the report. TCP transfer time for both payloads is added under N1.
