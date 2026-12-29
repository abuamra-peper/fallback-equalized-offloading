# Wi-Fi test on real hardware (exploratory)

Plan and limits: last entries of Section 14 in `04_Research_Protocol.md`. The phone is the device, a Windows computer is the edge.

- `run_test.bat`, `app/`: what runs on the computer (`server.py`) and on the phone (`web/`). `wifi_test.zip` is the same with Python for Windows, ready to run.
- `make_plan.py`: draws requests and block order, copies models, packs inputs. `app/web/plan.json` is the frozen plan.
- `build_windows_zip.sh`: how the ZIP was packed (Python 3.13.9 from NuGet, wheels from PyPI).
- `checks/compare_policy.py`: replays random event traces through B6 in Python and in JavaScript. 26,504 decisions, none differ.
- `analyse.py RESULTS PROJECT TEST_INPUTS OUT`: outcomes, and a check of every phone and computer answer against the same model run here.

Checked before use: complete short runs with a desktop browser as the phone, on Linux and with the Windows files under Wine, including a lost connection. Not checked before use: a real phone, a real Windows computer, its firewall.
The server answers private network addresses only, and only with the random key in the address. The inputs are CC BY 4.0; see `app/ATTRIBUTION.txt`.

**B6 setting.** This test uses tau 3, cost 0.005 (tuned with the cloud available). The experiments thread later tuned B6 for local and edge only: WISDM tau 1, cost 0.01; speech tau 10, cost 0.01. On development data the setting used here ranks seventh of 30, 0.23 points behind on WISDM and 0.10 on speech. State this with the result.

## Main result: the repeat with the fixed page (December 29, 2026, 02:51 to 03:34 Saudi time)

Same plan, requests, phone and computer as the first run below. It is the main result because of the error in the first run; this rule was logged before the repeat. The near position was asked for; the lead author repeated both, and both are used.
**Hardware:** phone Honor X5b, Android 14 (as reported by the lead author; Chrome 159). Computer: laptop, Intel Core i7-1165G7, 16 GB, Windows 10, Intel Wi-Fi 6 AX201, link speed 866.7 Mbit/s. Both on home Wi-Fi.
**Usable:** 16 blocks, 1,920 measured requests, no hidden page, no lost request, no lost connection. All phone and computer answers equal those of the same models run here.

240 requests per row. Accuracy is descriptive only.

| Position, data | Policy | Sent | Late / sent | Late / sent at 150 ms | Send to reply, median / P95 (ms) | Arrival to answer, median / P95 (ms) | On-time accuracy | Same without fallback | Local only | Application bytes per request |
|---|---|---|---|---|---|---|---|---|---|---|
| near, wisdm | B2 | 100.0% | 1/240 | 1/77 | 62 / 136 | 63 / 136 | 78.8 | 78.3 | 71.7 | 4,922 |
| near, wisdm | B6 | 40.0% | 1/96 | 1/35 | 54 / 145 | 15 / 137 | 80.0 | 79.6 | 71.7 | 2,001 |
| near, speech | B2 | 100.0% | 7/240 | 5/66 | 68 / 156 | 69 / 150 | 93.8 | 90.8 | 92.5 | 32,122 |
| near, speech | B6 | 27.9% | 3/67 | 3/18 | 77 / 159 | 27 / 150 | 94.6 | 93.3 | 92.5 | 9,235 |
| far, wisdm | B2 | 100.0% | 2/240 | 2/80 | 60 / 138 | 60 / 138 | 75.8 | 75.0 | 71.2 | 4,922 |
| far, wisdm | B6 | 39.2% | 2/94 | 1/29 | 61 / 140 | 15 / 137 | 78.3 | 77.9 | 71.2 | 1,963 |
| far, speech | B2 | 100.0% | 9/240 | 5/71 | 68 / 178 | 68 / 161 | 95.4 | 92.1 | 95.0 | 32,122 |
| far, speech | B6 | 21.7% | 3/52 | 3/13 | 68 / 156 | 26 / 136 | 95.4 | 94.6 | 95.0 | 7,200 |

- **Late replies:** B2 19 of 960 sent (2.0%), B6 9 of 309 (2.9%). At the 150 ms deadline: B2 13 of 294 (4.4%), B6 8 of 95 (8.4%). B6 has fewer late replies in total because it sends less, not because its replies are faster: it waits for the local answer first. These counts are small.
- **Bytes:** B6 sent 22 to 40% of the inputs and 59 to 78% fewer application bytes.
- **Fallback:** it recovers 0.4 to 3.3 points of on-time accuracy per row, the most for B2 on speech.
- Local answer on the phone, arrival to answer: medians 13 to 14 ms on WISDM and 26 to 27 ms on speech. Edge model: medians 0.9 to 2.7 ms. B6 decision: at most 2.1 ms. Heartbeat round trip: median 54 ms, P95 140 ms, maximum 3.3 s. The slowest reply took 3.1 s (B2, speech, far).
- The gap between model time and local answer fell from 23 and 7 ms (medians) to about 3 ms, so the fix worked. On speech the model itself took longer than in the first run (23 against 15 ms); the reason was not measured.

**Not supported:** differences in accuracy or lateness between policies as a general finding, a weak link (near and far hardly differ), other networks or phones, the emulated network, microcontroller times, energy, a cloud tier.
Files: `results/wifi_results_repeat.jsonl`, `results/summary_repeat.json`.

## Result of the first run (December 29, 2026, 01:58 to 02:34 Saudi time)

**Hardware:** phone Honor X5b, Android 14 (as reported by the lead author; Chrome 159 hides the model over HTTP). Computer: laptop with Intel Core i7-1165G7, 16 GB, Windows 10, Intel Wi-Fi 6 AX201 at 866.7 Mbit/s link speed. Both on home Wi-Fi.
**Usable:** both positions complete, 16 blocks, 1,920 measured requests, no hidden page, no lost request, no lost connection. All phone and computer answers equal those of the same models run here.

240 requests per row. Late = reply after the deadline; every late reply had the 150 ms deadline. Accuracy is descriptive only.

| Position, data | Policy | Sent | Late / sent | Late / sent at 150 ms | Send to reply, median / P95 (ms) | Arrival to answer, median / P95 (ms) | On-time accuracy | Same without fallback | Local only | Application bytes per request |
|---|---|---|---|---|---|---|---|---|---|---|
| near, WISDM | B2 | 100% | 2/240 | 2/77 | 70 / 135 | 71 / 135 | 78.3 | 77.9 | 71.7 | 4,922 |
| near, WISDM | B6 | 40.0% | 4/96 | 4/35 | 57 / 141 | 18 / 133 | 79.6 | 78.3 | 71.7 | 2,001 |
| near, speech | B2 | 100% | 3/240 | 3/66 | 69 / 156 | 69 / 154 | 93.3 | 92.5 | 92.5 | 32,122 |
| near, speech | B6 | 27.5% | 8/66 | 8/17 | 93 / 163 | 42 / 166 | 94.6 | 92.1 | 92.5 | 9,108 |
| far, WISDM | B2 | 100% | 0/240 | 0/80 | 58 / 133 | 58 / 134 | 75.8 | 75.8 | 71.2 | 4,922 |
| far, WISDM | B6 | 39.6% | 1/95 | 1/30 | 48 / 136 | 18 / 136 | 78.3 | 77.9 | 71.2 | 1,963 |
| far, speech | B2 | 100% | 6/240 | 6/71 | 82 / 162 | 82 / 158 | 95.4 | 92.9 | 95.0 | 32,122 |
| far, speech | B6 | 22.1% | 5/53 | 5/14 | 84 / 151 | 40 / 150 | 95.0 | 92.9 | 95.0 | 7,328 |

Heartbeat round trip, all blocks: median 50 ms, P95 135 ms, maximum 864 ms. Edge model: medians 0.9 to 2.8 ms. B6 decision: at most 0.9 ms.

**Error of ours, found in this analysis.** To run the local model, the page copied the whole input file of the session to the worker instead of one input. This delayed the local answer by a median of 23 ms on speech and 7 ms on WISDM. B2 sends before this step, so its reply times are not affected; B6 waits for the local answer, so its replies come later than they should. All timing and lateness figures of B6 above are therefore too high. If the whole gap between model time and local answer is removed and network times are kept, the late replies of B6 fall from 18 to 11 (estimate, not a measurement). The copy is fixed in `app/web/run.js`; the code of the first run is in `results/first_run_code/`.

**Reading.** B6 sent 22 to 40% of the inputs and 59 to 77% fewer application bytes. Among replies with the 150 ms deadline, B6 was late more often than B2, because it waits for the local answer first; part of this is our error. The two positions hardly differ, so the second does not represent a weak link.
**Not supported:** accuracy differences between policies, other networks or phones, the emulated network, microcontroller times, energy, a cloud tier.
Files: `results/wifi_results.jsonl` (raw), `results/summary.json`.
