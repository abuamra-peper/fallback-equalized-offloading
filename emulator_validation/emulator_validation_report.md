# Emulator validation report

**December 22, 2026.** Protocol v0.5, Section 7 (not frozen). Plan: `00_validation_plan.md`. No dataset, model or policy was used and no confirmatory run was made.

## Verdict

**Accepted under the corrected loss rule.** On December 22, 2026 at 20:01 Saudi time, the lead author chose to correct the rule and judge the existing measurements by it: exact binomial test at 5%, Holm-corrected across all lossy cells. All 18 lossy cells pass. The choice was made after the results were known; the correction itself was in the plan before measuring. The original outcome is kept below.

| Limit (protocol Section 7) | Result | Met? |
|---|---|---|
| Median added delay within 2 ms | Worst cell 0.07 ms | Yes, 36 of 36 |
| P99 within 5 ms | Worst cell 0.32 ms, worst single run 0.62 ms | Yes, 36 of 36 |
| Throughput within 5% | Worst run 2.2% after allowing for the configured loss; below 0.01% without loss | Yes, 36 of 36 |
| No loss when none is set | 0 of 324,000 probes lost | Yes, 18 of 18 |
| 5% loss inside its 95% interval | 17 of 18 cells | **No, as the rule is written** |
| Highest planned load | Median within 0.02 ms, P99 within 0.56 ms of the queue model; 20.0 Mbit/s | Yes, 3 of 3 runs |

**The emulator is accurate, but the loss rule as written is not met.** One cell (100 ms, 20 Mbit/s, downward) lost 5.46% of 18,000 probes; its interval is 5.13 to 5.80%.

The plan recorded this weakness before any measurement: with 18 separate 95% intervals, a perfect emulator misses at least one with probability 60%. The evidence points to chance:

- With Holm correction across the 18 cells, set out in the plan beforehand, no cell fails (smallest p = 0.0056, limit 0.0028).
- All 324,000 lossy probes together lost 5.05%, interval 4.97 to 5.12%.
- The random generator alone gave 5.003% over 100 million draws (added after the result was seen).

Section 7 says no confirmatory run starts if acceptance fails, so the rule had to be decided before the freeze. Wording proposed and accepted: "loss consistent with the configured value in an exact binomial test at 5%, Holm-corrected across all lossy cells". No seed was changed and no cell was repeated.

## Two readings of the limits that affect the result

1. **Throughput under loss.** Loss is applied after the link, so 5% loss alone removes 5% of received throughput. Lossy cells are compared with rate x 0.95. Without this allowance, 29 of 54 lossy runs fall outside 5% (worst -6.8%). This was fixed after the smoke test and before the acceptance runs. The protocol should say it.
2. **Added delay** is measured one-way delay minus configured delay minus serialisation time, with no baseline subtracted.

## Points to settle in Section 8 of the protocol

These are not emulator errors. The protocol does not define them, and some change results a lot. The values used here are assumptions.

| Item | Assumed here | What was seen |
|---|---|---|
| **Queue size** | 256,000 bytes per direction | Decides delay when a link is overloaded. Under N2 with a saturated link, median one-way delay was about 1.0 s and P99 4.1 s, because this queue takes 4.1 s to empty at 0.5 Mbit/s. |
| **N3 jitter** | Normal, standard deviation 20 ms, drawn per packet, order kept | Keeping order changes the condition: with probes every 5 ms the wide-area link averaged 116 ms instead of 100, with a standard deviation of 13 ms instead of 20. Either allow reordering or use jitter that changes slowly. The slow version was then tested, see below. |
| **N4 bursts** | 16 Mbit/s for 0.2 s, silent for 0.3 s, on average | Offered load was 76% and 87% in the two directions. The full queue dropped part of it, so 61% and 68% was carried. "80%" should be defined as offered load. |
| **N5 loss bursts** | 3 packets on average | Realised 5.0% loss, mean burst 2.9 packets. |
| **N6 outages** | Up 13 s, down 2 s on average; packets in an outage are lost | Every packet sent in an outage was lost and none outside. |
| **N2 states** | Both directions change together | All 11 measured segments were within 0.4% of the set rate. |

**N3 with slow jitter (protocol v0.8, added later on December 22).** The wide-area delay is redrawn every 200 ms from a normal distribution (mean 100, standard deviation 20 ms), with packet order kept and each direction independent. Three 40 s runs, both directions, 48,000 probes:

| | Mean (ms) | Standard deviation (ms) |
|---|---|---|
| Measured, all runs | 100.4 | 19.3 |
| Range across the six run-directions | 98.4 to 102.8 | 18.4 to 20.8 |
| Expected over many 120 s runs (calculated) | 100.9 | 19.6 |

No packet was lost or reordered. Against the exact delays drawn, the median error was at most 0.08 ms and P99 at most 0.38 ms. Keeping order adds about 1 ms to the mean, because packets wait when the delay drops. This version delivers N3 as specified. `code/conditions.py` now uses it for N3; the per-packet version is kept as `N3p`, and the N3 entry in `results/conditions.jsonl` is that older version.

**Random conditions differ a lot between 120 s runs.** From 1,000 generated schedules, the share of time in outage (N6) runs from 5% to 23% (5th to 95th percentile), and the share of time at 0.5 Mbit/s (N2) from 16% to 51%. Comparisons between policies are safe because they share a seed. Absolute values from five runs will be uncertain.

**The 100 ms deadline is tight for the cloud, even on the stable network (N1).** Measured with TCP on open connections, without any model time:

| Payload | Edge, median | Cloud, median | Cloud, first transfer on a connection |
|---|---|---|---|
| WISDM window, 4,800 bytes | 12 ms | 53 ms | 52 ms |
| Speech clip, 32,000 bytes | 24 ms | 74 ms | 121 ms |

With the proposed 40 ms device time first, a speech clip sent to the cloud takes at least 114 ms and always misses 100 ms. A WISDM window takes 93 ms, leaving 7 ms for the cloud model. Policies that skip the local wait (B2, B3) are not affected in the same way. This is arithmetic from the measured medians, not a policy run. Protocol v0.8 raises the WISDM device time to 50 ms, which makes that path 103 ms, so it misses 100 ms too. New connections cost extra, so the protocol should state that connections stay open.

## Test setup

- One virtual machine with 4 cores (Intel Xeon 2.30 GHz). Emulator alone on core 1 with real-time priority, as in Section 7. `tc netem` is not available in this kernel.
- `code/netemu.c` replaces the feasibility probe, which had no bandwidth limit, queue or cloud path. Real packets pass between three network namespaces; rate, queue, delay, loss, background traffic and outages are emulated on both links.
- Grid: 18 settings x 2 directions x 3 runs, 6,000 probes per direction and run. Both links were used, each with its own setting.
- Highest load: 125 speech clips per second (33 Mbit/s offered to a 20 Mbit/s link) for 30 s, three runs, with the other cores fully busy. Delivered counts matched the queue model within 5 packets of about 50,000; which individual packets were dropped differed for about 1%.
- TCP reached 97 to 99% of its theoretical ceiling. iperf3 showed slightly more than the link rate in some short runs, so goodput was timed again at the receiver.

## Emulator self-checks for the experiments

Each run writes a statistics file with the lateness of outgoing packets, failed writes, queue drops and kernel drops. Across all 42 runs in the main chain and TCP check, the 99th percentile of lateness was at most 0.13 ms and the worst packet 3.9 ms late, with no failed writes. The kernel-drop counter was added after the main runs and was checked only in one 10 s run at the highest load, where it was zero.

## Limits of this validation

- It shows that the emulator does what it is told, not that the conditions resemble a real network.
- The queue model used for the load test was written by the same author as the emulator, though in another language and with a different method.
- Validation holds for this machine type. If the experiments run on another machine, repeat the grid (about 12 minutes).

## Full grid

| Delay (ms) | Rate (Mbit/s) | Loss set | Direction | Median error (ms) | P99 error (ms) | Worst throughput error | Observed loss | 95% interval | Loss inside |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 1 | 0% | down | 0.056 | 0.184 | -0.00% | 0.00% | - | yes |
| 0 | 1 | 0% | up | 0.068 | 0.196 | -0.00% | 0.00% | - | yes |
| 0 | 1 | 5% | down | 0.052 | 0.173 | +0.94% | 5.02% | 4.71 to 5.35% | yes |
| 0 | 1 | 5% | up | 0.067 | 0.199 | +0.58% | 4.84% | 4.54 to 5.17% | yes |
| 0 | 4 | 0% | down | 0.058 | 0.182 | -0.00% | 0.00% | - | yes |
| 0 | 4 | 0% | up | 0.053 | 0.188 | -0.00% | 0.00% | - | yes |
| 0 | 4 | 5% | down | 0.065 | 0.197 | -0.54% | 5.30% | 4.98 to 5.64% | yes |
| 0 | 4 | 5% | up | 0.055 | 0.172 | +1.19% | 5.07% | 4.76 to 5.40% | yes |
| 0 | 20 | 0% | down | 0.054 | 0.144 | +0.00% | 0.00% | - | yes |
| 0 | 20 | 0% | up | 0.066 | 0.166 | +0.01% | 0.00% | - | yes |
| 0 | 20 | 5% | down | 0.056 | 0.195 | -0.27% | 4.94% | 4.63 to 5.27% | yes |
| 0 | 20 | 5% | up | 0.051 | 0.165 | -0.37% | 4.83% | 4.52 to 5.16% | yes |
| 20 | 1 | 0% | down | 0.057 | 0.311 | -0.00% | 0.00% | - | yes |
| 20 | 1 | 0% | up | 0.060 | 0.298 | -0.00% | 0.00% | - | yes |
| 20 | 1 | 5% | down | 0.066 | 0.265 | -1.77% | 4.88% | 4.57 to 5.21% | yes |
| 20 | 1 | 5% | up | 0.063 | 0.287 | -0.86% | 5.02% | 4.70 to 5.35% | yes |
| 20 | 4 | 0% | down | 0.065 | 0.286 | -0.00% | 0.00% | - | yes |
| 20 | 4 | 0% | up | 0.056 | 0.295 | -0.00% | 0.00% | - | yes |
| 20 | 4 | 5% | down | 0.060 | 0.260 | +0.56% | 5.21% | 4.89 to 5.54% | yes |
| 20 | 4 | 5% | up | 0.051 | 0.264 | -1.85% | 5.30% | 4.98 to 5.64% | yes |
| 20 | 20 | 0% | down | 0.059 | 0.272 | -0.00% | 0.00% | - | yes |
| 20 | 20 | 0% | up | 0.057 | 0.283 | -0.00% | 0.00% | - | yes |
| 20 | 20 | 5% | down | 0.055 | 0.271 | +0.20% | 5.14% | 4.83 to 5.48% | yes |
| 20 | 20 | 5% | up | 0.055 | 0.323 | -0.17% | 4.92% | 4.61 to 5.25% | yes |
| 100 | 1 | 0% | down | 0.057 | 0.226 | -0.00% | 0.00% | - | yes |
| 100 | 1 | 0% | up | 0.060 | 0.207 | -0.00% | 0.00% | - | yes |
| 100 | 1 | 5% | down | 0.056 | 0.272 | -0.87% | 5.01% | 4.70 to 5.34% | yes |
| 100 | 1 | 5% | up | 0.067 | 0.243 | +2.20% | 5.03% | 4.72 to 5.36% | yes |
| 100 | 4 | 0% | down | 0.054 | 0.172 | -0.00% | 0.00% | - | yes |
| 100 | 4 | 0% | up | 0.062 | 0.172 | -0.00% | 0.00% | - | yes |
| 100 | 4 | 5% | down | 0.052 | 0.184 | -0.82% | 4.77% | 4.46 to 5.09% | yes |
| 100 | 4 | 5% | up | 0.063 | 0.201 | +1.02% | 5.02% | 4.71 to 5.35% | yes |
| 100 | 20 | 0% | down | 0.056 | 0.211 | -0.00% | 0.00% | - | yes |
| 100 | 20 | 0% | up | 0.060 | 0.230 | -0.00% | 0.00% | - | yes |
| 100 | 20 | 5% | down | 0.058 | 0.176 | -0.56% | 5.46% | 5.13 to 5.80% | **no** |
| 100 | 20 | 5% | up | 0.057 | 0.186 | +0.17% | 5.10% | 4.78 to 5.43% | yes |


## Reproduce

    apt-get install iproute2 iperf3; pip install numpy scipy
    gcc -O2 -o netemu code/netemu.c -lm && gcc -O2 -o probe code/probe.c -lm
    mkdir -p results/raw
    for s in 1 2 3; do python3 code/acceptance.py $s; done && python3 code/analyse.py
    python3 code/load_test.py; python3 code/conditions_test.py; python3 code/tcp_transfer.py; python3 code/tcp_goodput.py; python3 code/n3_slow_jitter.py

Needs root. Use an empty `results/` folder, because the scripts append. Raw logs are in `results/raw.tar.gz`.
