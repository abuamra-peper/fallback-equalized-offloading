# Simulated map: label counts

Each row counts 486 simulated cells (162 network points x 3 deadlines). Labels follow the 1-point rule of protocol Section 4 (ten runs per cell). Exploratory.

| Dataset | Local model | Device time (ms) | Comparison | win | tie | loss | unresolved | Range (points) |
|---|---|---|---|---|---|---|---|---|
| wisdm | small model, own device time | 14 | Better of B2, B3 minus B1 | 334 | 149 | 0 | 3 | +0.0 to +9.2 |
| wisdm | small model, own device time | 14 | B6 minus B1 | 460 | 19 | 0 | 7 | +0.0 to +9.6 |
| wisdm | small model, own device time | 14 | B6 minus best of B1, B2, B3 | 137 | 46 | 0 | 303 | -0.6 to +9.0 |
| wisdm | small model, own device time | 14 | B6 minus better of B2, B3 | 137 | 46 | 0 | 303 | -0.6 to +9.0 |
| wisdm | small model, own device time | 14 | B5b minus best of B1, B2, B3 | 132 | 55 | 0 | 299 | -1.5 to +8.8 |
| wisdm | small model, own device time | 14 | B6 minus B5b | 19 | 318 | 21 | 128 | -4.5 to +2.8 |
| wisdm | small model, own device time | 14 | B6 minus B5b, no fallback for either | 5 | 226 | 125 | 130 | -13.5 to +2.3 |
| wisdm | small model, main device time | 50 | Better of B2, B3 minus B1 | 334 | 149 | 0 | 3 | +0.0 to +9.2 |
| wisdm | small model, main device time | 50 | B6 minus B1 | 454 | 24 | 0 | 8 | +0.0 to +9.6 |
| wisdm | small model, main device time | 50 | B6 minus best of B1, B2, B3 | 130 | 60 | 0 | 296 | -1.1 to +9.0 |
| wisdm | small model, main device time | 50 | B6 minus better of B2, B3 | 130 | 60 | 0 | 296 | -1.1 to +9.0 |
| wisdm | small model, main device time | 50 | B5b minus best of B1, B2, B3 | 122 | 54 | 10 | 300 | -3.1 to +8.8 |
| wisdm | small model, main device time | 50 | B6 minus B5b | 43 | 330 | 21 | 92 | -4.6 to +3.6 |
| wisdm | small model, main device time | 50 | B6 minus B5b, no fallback for either | 15 | 237 | 109 | 125 | -13.9 to +3.0 |
| wisdm | main model | 50 | Better of B2, B3 minus B1 | 298 | 152 | 0 | 36 | -0.0 to +6.2 |
| wisdm | main model | 50 | B6 minus B1 | 459 | 21 | 0 | 6 | +0.0 to +6.7 |
| wisdm | main model | 50 | B6 minus best of B1, B2, B3 | 137 | 26 | 0 | 323 | -0.5 to +6.7 |
| wisdm | main model | 50 | B6 minus better of B2, B3 | 137 | 26 | 0 | 323 | -0.5 to +6.7 |
| wisdm | main model | 50 | B5b minus best of B1, B2, B3 | 120 | 40 | 0 | 326 | -1.2 to +6.6 |
| wisdm | main model | 50 | B6 minus B5b | 22 | 373 | 4 | 87 | -1.3 to +2.0 |
| wisdm | main model | 50 | B6 minus B5b, no fallback for either | 15 | 273 | 90 | 108 | -8.8 to +2.8 |
| wisdm | large model, own device time | 235 | Better of B2, B3 minus B1 | 231 | 159 | 0 | 96 | +0.0 to +79.9 |
| wisdm | large model, own device time | 235 | B6 minus B1 | 156 | 324 | 0 | 6 | +0.0 to +2.0 |
| wisdm | large model, own device time | 235 | B6 minus best of B1, B2, B3 | 50 | 215 | 159 | 62 | -79.9 to +1.9 |
| wisdm | large model, own device time | 235 | B6 minus better of B2, B3 | 50 | 215 | 159 | 62 | -79.9 to +1.9 |
| wisdm | large model, own device time | 235 | B5b minus best of B1, B2, B3 | 44 | 213 | 159 | 70 | -79.9 to +2.1 |
| wisdm | large model, own device time | 235 | B6 minus B5b | 0 | 486 | 0 | 0 | -0.4 to +0.4 |
| wisdm | large model, own device time | 235 | B6 minus B5b, no fallback for either | 46 | 383 | 4 | 53 | -1.3 to +2.8 |
| wisdm | large model, main device time | 50 | Better of B2, B3 minus B1 | 143 | 208 | 0 | 135 | +0.0 to +2.0 |
| wisdm | large model, main device time | 50 | B6 minus B1 | 261 | 181 | 0 | 44 | +0.0 to +2.0 |
| wisdm | large model, main device time | 50 | B6 minus best of B1, B2, B3 | 69 | 325 | 20 | 72 | -1.4 to +2.0 |
| wisdm | large model, main device time | 50 | B6 minus better of B2, B3 | 69 | 325 | 20 | 72 | -1.4 to +2.0 |
| wisdm | large model, main device time | 50 | B5b minus best of B1, B2, B3 | 56 | 317 | 20 | 93 | -1.4 to +2.1 |
| wisdm | large model, main device time | 50 | B6 minus B5b | 0 | 451 | 0 | 35 | -0.6 to +0.9 |
| wisdm | large model, main device time | 50 | B6 minus B5b, no fallback for either | 29 | 268 | 45 | 144 | -5.1 to +3.8 |
| speech | small model, own device time | 15 | Better of B2, B3 minus B1 | 157 | 327 | 0 | 2 | +0.0 to +7.3 |
| speech | small model, own device time | 15 | B6 minus B1 | 277 | 202 | 0 | 7 | -0.0 to +7.2 |
| speech | small model, own device time | 15 | B6 minus best of B1, B2, B3 | 151 | 313 | 0 | 22 | -0.9 to +6.9 |
| speech | small model, own device time | 15 | B6 minus better of B2, B3 | 151 | 313 | 0 | 22 | -0.9 to +6.9 |
| speech | small model, own device time | 15 | B5b minus best of B1, B2, B3 | 172 | 231 | 44 | 39 | -3.0 to +4.8 |
| speech | small model, own device time | 15 | B6 minus B5b | 122 | 277 | 22 | 65 | -2.3 to +3.6 |
| speech | small model, own device time | 15 | B6 minus B5b, no fallback for either | 28 | 111 | 267 | 80 | -18.4 to +3.3 |
| speech | small model, main device time | 40 | Better of B2, B3 minus B1 | 157 | 327 | 0 | 2 | +0.0 to +7.3 |
| speech | small model, main device time | 40 | B6 minus B1 | 276 | 199 | 0 | 11 | +0.0 to +7.2 |
| speech | small model, main device time | 40 | B6 minus best of B1, B2, B3 | 149 | 306 | 0 | 31 | -0.8 to +6.9 |
| speech | small model, main device time | 40 | B6 minus better of B2, B3 | 149 | 306 | 0 | 31 | -0.8 to +6.9 |
| speech | small model, main device time | 40 | B5b minus best of B1, B2, B3 | 161 | 229 | 47 | 49 | -3.2 to +4.8 |
| speech | small model, main device time | 40 | B6 minus B5b | 128 | 280 | 14 | 64 | -1.9 to +3.7 |
| speech | small model, main device time | 40 | B6 minus B5b, no fallback for either | 32 | 105 | 269 | 80 | -17.4 to +3.3 |
| speech | main model | 40 | Better of B2, B3 minus B1 | 136 | 337 | 0 | 13 | +0.0 to +2.3 |
| speech | main model | 40 | B6 minus B1 | 274 | 196 | 0 | 16 | +0.0 to +2.3 |
| speech | main model | 40 | B6 minus best of B1, B2, B3 | 122 | 329 | 0 | 35 | -0.2 to +2.3 |
| speech | main model | 40 | B6 minus better of B2, B3 | 122 | 329 | 0 | 35 | -0.2 to +2.3 |
| speech | main model | 40 | B5b minus best of B1, B2, B3 | 95 | 336 | 0 | 55 | -0.6 to +2.2 |
| speech | main model | 40 | B6 minus B5b | 0 | 455 | 0 | 31 | -0.5 to +0.9 |
| speech | main model | 40 | B6 minus B5b, no fallback for either | 0 | 161 | 264 | 61 | -11.2 to +0.9 |
| speech | large model, own device time | 275 | Better of B2, B3 minus B1 | 108 | 378 | 0 | 0 | +0.0 to +96.2 |
| speech | large model, own device time | 275 | B6 minus B1 | 0 | 485 | 0 | 1 | -0.0 to +0.6 |
| speech | large model, own device time | 275 | B6 minus best of B1, B2, B3 | 0 | 378 | 108 | 0 | -96.2 to +0.6 |
| speech | large model, own device time | 275 | B6 minus better of B2, B3 | 0 | 378 | 108 | 0 | -96.2 to +0.6 |
| speech | large model, own device time | 275 | B5b minus best of B1, B2, B3 | 0 | 378 | 108 | 0 | -96.2 to +0.5 |
| speech | large model, own device time | 275 | B6 minus B5b | 0 | 486 | 0 | 0 | -0.2 to +0.3 |
| speech | large model, own device time | 275 | B6 minus B5b, no fallback for either | 0 | 433 | 37 | 16 | -4.4 to +0.3 |
| speech | large model, main device time | 40 | Better of B2, B3 minus B1 | 0 | 486 | 0 | 0 | +0.0 to +0.5 |
| speech | large model, main device time | 40 | B6 minus B1 | 0 | 483 | 0 | 3 | -0.1 to +0.6 |
| speech | large model, main device time | 40 | B6 minus best of B1, B2, B3 | 0 | 486 | 0 | 0 | -0.2 to +0.6 |
| speech | large model, main device time | 40 | B6 minus better of B2, B3 | 0 | 486 | 0 | 0 | -0.2 to +0.6 |
| speech | large model, main device time | 40 | B5b minus best of B1, B2, B3 | 0 | 486 | 0 | 0 | -0.2 to +0.6 |
| speech | large model, main device time | 40 | B6 minus B5b | 0 | 486 | 0 | 0 | -0.2 to +0.3 |
| speech | large model, main device time | 40 | B6 minus B5b, no fallback for either | 14 | 299 | 136 | 37 | -5.1 to +1.3 |

## Main local model: B6 minus the best of B1, B2 and B3, points

Load 25 requests/s. W win, T tie, L loss, ? unresolved.

**wisdm, loss 0%**

| Delay (ms) / deadline (ms) | 0.5 Mbit/s | 1 Mbit/s | 2 Mbit/s | 4 Mbit/s | 8 Mbit/s | 20 Mbit/s |
|---|---|---|---|---|---|---|
| 20 / 150 | +0.6 ? | +3.7 W | +0.2 ? | +0.3 ? | +0.3 ? | +0.3 ? |
| 20 / 250 | +2.5 W | +4.9 W | +0.4 ? | +0.4 ? | +0.4 ? | +0.4 ? |
| 20 / 1000 | +5.1 W | +4.2 W | +0.4 ? | +0.4 ? | +0.4 ? | +0.4 ? |
| 50 / 150 | +1.0 ? | +3.9 W | +0.6 ? | -0.5 ? | -0.5 ? | -0.5 ? |
| 50 / 250 | +2.1 W | +4.3 W | +0.5 ? | +0.4 ? | +0.4 ? | +0.4 ? |
| 50 / 1000 | +5.1 W | +4.2 W | +0.4 ? | +0.4 ? | +0.4 ? | +0.4 ? |
| 100 / 150 | +1.0 ? | +4.0 W | +0.9 ? | +0.9 ? | +0.9 ? | +0.9 ? |
| 100 / 250 | +2.6 W | +4.2 W | +0.8 ? | -0.3 ? | -0.3 ? | -0.3 ? |
| 100 / 1000 | +5.1 W | +4.4 W | +0.4 ? | +0.4 ? | +0.4 ? | +0.4 ? |

**wisdm, loss 2%**

| Delay (ms) / deadline (ms) | 0.5 Mbit/s | 1 Mbit/s | 2 Mbit/s | 4 Mbit/s | 8 Mbit/s | 20 Mbit/s |
|---|---|---|---|---|---|---|
| 20 / 150 | +0.4 T | +3.5 W | +0.6 ? | -0.0 T | +0.1 ? | -0.1 T |
| 20 / 250 | +2.2 W | +4.4 W | +0.2 ? | +0.3 ? | +0.4 ? | +0.2 ? |
| 20 / 1000 | +5.0 W | +5.1 W | +0.4 ? | +0.4 ? | +0.4 ? | +0.4 ? |
| 50 / 150 | +0.9 ? | +3.7 W | +0.7 ? | +0.0 ? | +0.0 ? | -0.0 ? |
| 50 / 250 | +2.1 W | +4.0 W | +0.6 ? | +0.5 ? | +0.5 ? | +0.2 ? |
| 50 / 1000 | +5.1 W | +4.8 W | +0.3 ? | +0.4 ? | +0.4 ? | +0.4 ? |
| 100 / 150 | +1.0 ? | +3.6 W | +0.7 ? | +0.5 ? | +0.5 ? | +0.7 ? |
| 100 / 250 | +2.3 W | +4.2 W | +0.9 ? | +0.1 ? | +0.2 ? | +0.4 ? |
| 100 / 1000 | +4.9 W | +4.8 W | +0.3 ? | +0.3 ? | +0.3 ? | +0.3 ? |

**wisdm, loss 5%**

| Delay (ms) / deadline (ms) | 0.5 Mbit/s | 1 Mbit/s | 2 Mbit/s | 4 Mbit/s | 8 Mbit/s | 20 Mbit/s |
|---|---|---|---|---|---|---|
| 20 / 150 | +0.3 T | +2.8 W | +0.5 ? | -0.1 T | -0.2 ? | -0.4 ? |
| 20 / 250 | +2.3 W | +3.8 W | +0.1 ? | +0.3 ? | -0.1 T | -0.1 ? |
| 20 / 1000 | +5.0 W | +5.0 W | +0.3 ? | +0.4 ? | +0.4 ? | +0.4 ? |
| 50 / 150 | +0.6 T | +3.2 W | +0.3 ? | +0.2 ? | +0.4 ? | +0.4 ? |
| 50 / 250 | +1.6 W | +3.3 W | +1.1 ? | +0.8 ? | +1.0 ? | +0.5 ? |
| 50 / 1000 | +4.8 W | +4.7 W | +0.2 ? | +0.4 ? | +0.3 ? | +0.3 ? |
| 100 / 150 | +0.7 ? | +3.0 W | +0.2 ? | +0.3 ? | +0.5 ? | +0.5 ? |
| 100 / 250 | +2.1 W | +3.3 W | +0.5 ? | +0.7 ? | +0.6 ? | +0.7 ? |
| 100 / 1000 | +4.4 W | +4.7 W | +0.2 ? | +0.2 ? | +0.2 ? | +0.4 ? |

**speech, loss 0%**

| Delay (ms) / deadline (ms) | 0.5 Mbit/s | 1 Mbit/s | 2 Mbit/s | 4 Mbit/s | 8 Mbit/s | 20 Mbit/s |
|---|---|---|---|---|---|---|
| 20 / 150 | +0.0 T | +0.0 T | +0.0 T | +1.2 W | +0.6 ? | -0.0 T |
| 20 / 250 | +0.0 T | +0.0 T | +0.8 ? | +2.1 W | +0.5 T | +0.1 T |
| 20 / 1000 | +0.2 T | +1.2 W | +2.0 W | +2.1 W | +0.0 T | +0.0 T |
| 50 / 150 | +0.0 T | +0.0 T | +0.0 T | +1.2 W | +0.8 ? | +0.1 T |
| 50 / 250 | +0.0 T | +0.0 T | +0.8 ? | +1.9 W | +0.5 T | +0.0 T |
| 50 / 1000 | +0.3 T | +1.3 W | +2.0 W | +2.1 W | +0.1 T | +0.0 T |
| 100 / 150 | +0.0 T | +0.0 T | +0.0 T | +1.2 W | +0.8 ? | +0.1 T |
| 100 / 250 | +0.0 T | +0.0 T | +0.9 ? | +2.0 W | +0.3 T | +0.0 T |
| 100 / 1000 | +0.3 T | +1.1 W | +2.1 W | +2.1 W | +0.1 T | +0.0 T |

**speech, loss 2%**

| Delay (ms) / deadline (ms) | 0.5 Mbit/s | 1 Mbit/s | 2 Mbit/s | 4 Mbit/s | 8 Mbit/s | 20 Mbit/s |
|---|---|---|---|---|---|---|
| 20 / 150 | +0.0 T | +0.0 T | +0.0 T | +1.0 W | +1.0 ? | +0.1 T |
| 20 / 250 | +0.0 T | +0.0 T | +0.6 T | +1.7 W | +0.6 ? | +0.1 T |
| 20 / 1000 | +0.2 T | +1.2 W | +2.1 W | +2.1 W | +0.0 T | +0.0 T |
| 50 / 150 | +0.0 T | +0.0 T | +0.0 T | +1.1 W | +0.8 ? | -0.0 T |
| 50 / 250 | +0.0 T | +0.0 T | +0.6 T | +1.8 W | +0.5 T | +0.0 T |
| 50 / 1000 | +0.2 T | +1.3 W | +2.0 W | +2.0 W | +0.0 T | -0.0 T |
| 100 / 150 | +0.0 T | +0.0 T | +0.0 T | +1.0 ? | +1.0 ? | +0.0 T |
| 100 / 250 | +0.0 T | +0.0 T | +0.6 T | +1.8 W | +0.5 T | -0.0 T |
| 100 / 1000 | +0.2 T | +1.1 W | +1.9 W | +1.9 W | +0.0 T | +0.0 T |

**speech, loss 5%**

| Delay (ms) / deadline (ms) | 0.5 Mbit/s | 1 Mbit/s | 2 Mbit/s | 4 Mbit/s | 8 Mbit/s | 20 Mbit/s |
|---|---|---|---|---|---|---|
| 20 / 150 | +0.0 T | +0.0 T | +0.0 T | +0.6 T | +1.1 W | -0.2 T |
| 20 / 250 | +0.0 T | +0.0 T | +0.4 T | +1.6 W | +0.8 ? | +0.2 T |
| 20 / 1000 | +0.2 T | +1.0 W | +1.9 W | +2.0 W | +0.1 T | +0.0 T |
| 50 / 150 | +0.0 T | +0.0 T | +0.0 T | +0.7 ? | +0.9 ? | -0.0 T |
| 50 / 250 | +0.0 T | +0.0 T | +0.5 T | +1.5 W | +0.4 T | -0.1 T |
| 50 / 1000 | +0.3 T | +0.8 ? | +1.9 W | +1.9 W | +0.1 T | -0.1 T |
| 100 / 150 | +0.0 T | +0.0 T | +0.0 T | +0.9 ? | +0.8 ? | -0.1 T |
| 100 / 250 | +0.0 T | +0.0 T | +0.5 T | +1.5 W | +0.7 ? | -0.1 T |
| 100 / 1000 | +0.2 T | +1.0 ? | +1.8 W | +1.8 W | +0.0 T | -0.1 T |

# Sensitivity to device time and to the stronger speech model (simulated)

All deadlines pooled, five runs per cell. Differences in points with their label.

| Dataset | Local model | Device time (ms) | Condition | B1 | B2 | B3 | B5b | B6 | B6 minus B1 | B6 minus best static | B6 minus B5b | Bytes of B6 / better of B2, B3 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| speech | local | 20 | N1 | 93.9 | 95.6 | 96.2 | 96.2 | 96.2 | +2.29 win | +0.04 tie | -0.01 tie | 0.26 |
| speech | local | 20 | N2 | 93.7 | 94.1 | 94.0 | 94.4 | 94.5 | +0.88 unresolved | +0.39 tie | +0.18 tie | 0.24 |
| speech | local | 20 | N3 | 94.0 | 95.8 | 95.0 | 95.9 | 95.8 | +1.76 win | +0.01 tie | -0.06 tie | 0.25 |
| speech | local | 20 | N4 | 94.1 | 94.2 | 94.1 | 94.6 | 94.7 | +0.61 tie | +0.59 tie | +0.14 tie | 0.25 |
| speech | local | 20 | N5 | 93.9 | 95.7 | 95.9 | 95.9 | 95.9 | +2.00 win | +0.02 tie | +0.07 tie | 0.25 |
| speech | local | 20 | N6 | 94.2 | 95.9 | 96.1 | 96.2 | 96.3 | +2.06 win | +0.17 tie | +0.05 tie | 0.23 |
| speech | local | 20 | N7 | 93.7 | 94.8 | 95.0 | 95.9 | 96.0 | +2.28 win | +0.93 unresolved | +0.10 tie | 0.23 |
| speech | local | 20 | N8 | 94.0 | 94.0 | 94.0 | 94.4 | 94.4 | +0.47 tie | +0.47 tie | +0.09 tie | 0.65 |
| speech | local | 40 | N1 | 93.9 | 95.6 | 96.2 | 96.1 | 96.2 | +2.25 win | +0.01 tie | +0.02 tie | 0.26 |
| speech | local | 40 | N2 | 93.7 | 94.1 | 94.0 | 94.4 | 94.5 | +0.88 unresolved | +0.39 tie | +0.14 tie | 0.23 |
| speech | local | 40 | N3 | 94.0 | 95.8 | 95.0 | 95.9 | 95.8 | +1.77 win | +0.02 tie | -0.05 tie | 0.25 |
| speech | local | 40 | N4 | 94.1 | 94.2 | 94.1 | 94.6 | 94.7 | +0.59 tie | +0.57 tie | +0.09 tie | 0.25 |
| speech | local | 40 | N5 | 93.9 | 95.7 | 95.9 | 95.6 | 95.9 | +1.98 win | -0.01 tie | +0.34 tie | 0.24 |
| speech | local | 40 | N6 | 94.2 | 95.9 | 96.1 | 96.1 | 96.2 | +1.97 win | +0.09 tie | +0.04 tie | 0.23 |
| speech | local | 40 | N7 | 93.7 | 94.8 | 95.0 | 95.8 | 95.9 | +2.24 win | +0.90 unresolved | +0.10 tie | 0.23 |
| speech | local | 40 | N8 | 94.0 | 94.0 | 94.0 | 94.4 | 94.4 | +0.46 tie | +0.46 tie | +0.03 tie | 0.65 |
| speech | local | 130 | N1 | 93.9 | 95.6 | 96.2 | 95.4 | 95.4 | +1.52 win | -0.73 unresolved | +0.02 tie | 0.18 |
| speech | local | 130 | N2 | 93.7 | 94.1 | 94.0 | 94.3 | 94.4 | +0.70 tie | +0.21 tie | +0.10 tie | 0.18 |
| speech | local | 130 | N3 | 94.0 | 95.8 | 95.0 | 95.3 | 95.2 | +1.19 win | -0.56 tie | -0.03 tie | 0.17 |
| speech | local | 130 | N4 | 94.1 | 94.2 | 94.1 | 94.5 | 94.6 | +0.46 tie | +0.44 tie | +0.09 tie | 0.20 |
| speech | local | 130 | N5 | 93.9 | 95.7 | 95.9 | 95.0 | 95.3 | +1.41 win | -0.57 tie | +0.33 tie | 0.19 |
| speech | local | 130 | N6 | 94.2 | 95.9 | 96.1 | 95.5 | 95.6 | +1.38 win | -0.51 tie | +0.06 tie | 0.16 |
| speech | local | 130 | N7 | 93.7 | 94.8 | 95.0 | 95.2 | 95.2 | +1.54 win | +0.19 tie | +0.05 tie | 0.15 |
| speech | local | 130 | N8 | 94.0 | 94.0 | 94.0 | 94.4 | 94.6 | +0.60 tie | +0.60 tie | +0.18 tie | 0.58 |
| speech | local-BC | 190 | N1 | 63.5 | 95.6 | 96.1 | 64.1 | 64.1 | +0.58 tie | -31.98 loss | +0.01 tie | 0.12 |
| speech | local-BC | 190 | N2 | 63.0 | 70.4 | 68.7 | 63.4 | 63.4 | +0.37 tie | -7.06 loss | +0.03 tie | 0.13 |
| speech | local-BC | 190 | N3 | 62.6 | 95.8 | 63.3 | 63.4 | 63.5 | +0.87 unresolved | -32.32 loss | +0.04 tie | 0.12 |
| speech | local-BC | 190 | N4 | 62.8 | 62.8 | 62.8 | 63.1 | 63.1 | +0.32 tie | +0.32 tie | +0.05 tie | 0.13 |
| speech | local-BC | 190 | N5 | 63.6 | 92.3 | 84.2 | 64.2 | 64.4 | +0.86 unresolved | -27.91 loss | +0.21 tie | 0.13 |
| speech | local-BC | 190 | N6 | 64.1 | 90.6 | 89.7 | 64.6 | 64.7 | +0.65 tie | -25.91 loss | +0.10 tie | 0.11 |
| speech | local-BC | 190 | N7 | 61.8 | 79.4 | 76.2 | 62.7 | 62.7 | +0.89 unresolved | -16.67 loss | +0.03 tie | 0.11 |
| speech | local-BC | 190 | N8 | 63.5 | 63.5 | 63.5 | 63.8 | 63.9 | +0.35 tie | +0.35 tie | +0.07 tie | 0.46 |
| speech | local-BC | 400 | N1 | 31.4 | 95.6 | 96.1 | 31.7 | 31.7 | +0.28 tie | -64.39 loss | +0.01 tie | 0.07 |
| speech | local-BC | 400 | N2 | 31.4 | 46.5 | 44.1 | 31.7 | 31.6 | +0.21 tie | -14.91 loss | -0.03 tie | 0.09 |
| speech | local-BC | 400 | N3 | 31.2 | 95.8 | 41.7 | 31.8 | 31.8 | +0.55 tie | -64.04 loss | -0.01 tie | 0.07 |
| speech | local-BC | 400 | N4 | 31.5 | 31.5 | 31.5 | 31.7 | 31.8 | +0.25 tie | +0.25 tie | +0.05 tie | 0.09 |
| speech | local-BC | 400 | N5 | 31.8 | 89.6 | 80.0 | 32.3 | 32.3 | +0.45 tie | -57.38 loss | -0.01 tie | 0.08 |
| speech | local-BC | 400 | N6 | 32.6 | 85.5 | 84.1 | 32.9 | 33.0 | +0.34 tie | -52.55 loss | +0.03 tie | 0.07 |
| speech | local-BC | 400 | N7 | 31.3 | 65.5 | 61.7 | 31.8 | 31.8 | +0.54 tie | -33.68 loss | +0.00 tie | 0.06 |
| speech | local-BC | 400 | N8 | 32.1 | 32.1 | 32.1 | 32.3 | 32.4 | +0.30 tie | +0.30 tie | +0.05 tie | 0.33 |
| wisdm | local | 20 | N1 | 75.1 | 78.6 | 79.9 | 80.4 | 80.3 | +5.21 win | +0.39 unresolved | -0.14 tie | 0.45 |
| wisdm | local | 20 | N2 | 74.8 | 77.3 | 77.7 | 79.2 | 79.2 | +4.45 win | +1.48 win | -0.05 tie | 0.37 |
| wisdm | local | 20 | N3 | 75.2 | 78.7 | 78.2 | 79.8 | 79.8 | +4.62 win | +1.08 unresolved | +0.01 tie | 0.43 |
| wisdm | local | 20 | N4 | 75.1 | 76.7 | 76.7 | 76.9 | 77.4 | +2.35 win | +0.75 unresolved | +0.53 tie | 0.37 |
| wisdm | local | 20 | N5 | 74.7 | 78.3 | 79.4 | 79.5 | 79.7 | +4.94 win | +0.26 unresolved | +0.16 tie | 0.45 |
| wisdm | local | 20 | N6 | 75.1 | 78.3 | 79.1 | 79.3 | 79.4 | +4.24 win | +0.27 unresolved | +0.07 tie | 0.40 |
| wisdm | local | 20 | N7 | 75.3 | 78.8 | 80.1 | 80.7 | 80.5 | +5.15 win | +0.43 unresolved | -0.19 tie | 0.46 |
| wisdm | local | 20 | N8 | 75.1 | 75.1 | 75.3 | 80.1 | 80.1 | +5.01 win | +4.74 win | -0.04 tie | 0.41 |
| wisdm | local | 50 | N1 | 75.1 | 78.6 | 79.9 | 80.4 | 80.3 | +5.21 win | +0.39 unresolved | -0.14 tie | 0.45 |
| wisdm | local | 50 | N2 | 74.8 | 77.3 | 77.7 | 79.1 | 79.1 | +4.38 win | +1.42 win | +0.07 tie | 0.37 |
| wisdm | local | 50 | N3 | 75.2 | 78.7 | 78.2 | 79.7 | 79.8 | +4.68 win | +1.14 unresolved | +0.18 tie | 0.42 |
| wisdm | local | 50 | N4 | 75.1 | 76.7 | 76.7 | 76.8 | 77.3 | +2.23 win | +0.63 unresolved | +0.55 tie | 0.34 |
| wisdm | local | 50 | N5 | 74.7 | 78.3 | 79.4 | 79.3 | 79.5 | +4.77 win | +0.09 unresolved | +0.19 tie | 0.44 |
| wisdm | local | 50 | N6 | 75.1 | 78.3 | 79.1 | 79.3 | 79.3 | +4.18 win | +0.21 unresolved | -0.03 tie | 0.39 |
| wisdm | local | 50 | N7 | 75.3 | 78.8 | 80.1 | 80.7 | 80.5 | +5.15 win | +0.43 unresolved | -0.19 tie | 0.46 |
| wisdm | local | 50 | N8 | 75.1 | 75.1 | 75.3 | 79.7 | 79.9 | +4.84 win | +4.57 win | +0.23 tie | 0.41 |
| wisdm | local | 130 | N1 | 75.1 | 78.6 | 79.9 | 80.0 | 79.9 | +4.86 win | +0.04 unresolved | -0.07 tie | 0.43 |
| wisdm | local | 130 | N2 | 74.8 | 77.3 | 77.7 | 77.9 | 78.2 | +3.40 win | +0.43 unresolved | +0.22 tie | 0.33 |
| wisdm | local | 130 | N3 | 75.2 | 78.7 | 78.2 | 79.9 | 79.9 | +4.71 win | +1.17 unresolved | -0.01 tie | 0.41 |
| wisdm | local | 130 | N4 | 75.1 | 76.7 | 76.7 | 76.7 | 77.1 | +1.99 win | +0.38 unresolved | +0.35 tie | 0.29 |
| wisdm | local | 130 | N5 | 74.7 | 78.3 | 79.4 | 78.4 | 79.1 | +4.39 win | -0.29 unresolved | +0.75 unresolved | 0.41 |
| wisdm | local | 130 | N6 | 75.1 | 78.3 | 79.1 | 78.9 | 79.2 | +4.04 win | +0.07 unresolved | +0.31 tie | 0.37 |
| wisdm | local | 130 | N7 | 75.3 | 78.8 | 80.1 | 80.3 | 80.2 | +4.81 win | +0.09 unresolved | -0.10 tie | 0.43 |
| wisdm | local | 130 | N8 | 75.1 | 75.1 | 75.3 | 78.5 | 78.2 | +3.17 win | +2.90 win | -0.27 tie | 0.34 |

