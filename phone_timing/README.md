# Local model timing on a phone (exploratory)

Plan: entry of December 27, 2026, 15:08 in Section 14 of `04_Research_Protocol.md`. One phone, browser runtime. Not a validation of the emulated results.

- `page/`: the page that runs on the phone (`index.html`, `bench.js`), its models, inputs and reference answers (`data.json`), and ONNX Runtime Web 1.29.0 (`ort.mjs`, `ort.wasm`, copied unchanged from the npm package `onnxruntime-web`).
- `make_page_data.py ../models ../07_Source_Code page/data.json` rebuilds `data.json`.
- To run it elsewhere, serve `page/` over HTTP and open it in the phone's browser. Outside claude.ai nothing is saved; the page offers a summary to copy.
- `results/`: `run.json` (device and checks) and `sessions.jsonl` (every single time) as saved by the page; `summary.json` from `analyse.py results/sessions.jsonl results/summary.json`.

## Result (December 27, 2026, 17:18 to 17:27 Saudi time)

**Phone:** Honor X5b, model GFY-LX2, Android 14, 4 GB. The page recorded the model code; the name and the chip (MediaTek Helio G36, eight Cortex-A53 cores) come from [chooseyourmobile.com](https://chooseyourmobile.com/honor-x5b-gfy-lx2) and [Notebookcheck](https://www.notebookcheck.net/Honor-X5b.987893.0.html), not from the maker.
**Runtime:** ONNX Runtime Web 1.29.0, WebAssembly, one thread, in Android WebView 159 inside the Claude app. The person was asked to use Chrome but the page was opened in the app. Battery, not charging, 39 to 38%.
**Usable:** all three planned sessions; the page was never hidden and nothing was dropped. All 128 answers checked on the phone gave the same class as native ONNX Runtime.

Milliseconds, raw input to class scores, median / P95 / maximum, pooled over the sessions. Paced: one request per second, 120 runs per model. Back to back: 1,200 runs per model.

| Model | Assumed in the paper | Paced (main result) | Back to back |
|---|---|---|---|
| wisdm/local | 50 | 5.9 / 6.41 / 11.9 | 2.9 / 3.7 / 5.8 |
| speech/local | 40 | 25.9 / 26.8 / 32.9 | 13.4 / 14.1 / 30.3 |
| ucihar/local | 40 | 3.3 / 3.8 / 4.1 | 1.8 / 2.4 / 15.5 |
| wisdm/local-small | 14 | not run | 2.0 / 2.5 / 4.8 |
| speech/local-small | 15 | not run | 13.0 / 13.6 / 135.9 |
| wisdm/local-large | 235 | not run | 7.5 / 8.6 / 10.7 |
| speech/local-large | 275 | not run | 17.0 / 18.3 / 73.5 |
| speech/local-BC | 190 to 400 | not run | 24.0 / 28.6 / 35.4 |

- Session medians of the paced runs: WISDM 6.0, 5.8, 5.9; speech 26.0, 25.8, 26.0; UCI-HAR 3.35, 3.15, 3.4.
- **Most of the speech time is not the network.** Log-mel extraction, written by us in JavaScript and not optimised, takes 23.1 ms of the 25.9 ms (paced medians); the network alone takes 2.8 ms. Native code would probably differ.
- Paced runs take about twice as long as back-to-back runs. Lower clock speed or colder caches between requests would explain this, but neither was measured.
- The browser clock has steps of 0.1 ms.

**What it supports:** on this low-cost phone the three main local models finish within the assumed device times and far within the shortest deadline (150 ms).
**What it does not support:** the assumed times stand for a microcontroller, which was not measured. One phone, one runtime, no energy, no network. It does not validate the emulated results. The simulator found no changed verdict at a device time of 20 ms, but shorter times were not tried.
