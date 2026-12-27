### H1. B6 minus static, points of on-time accuracy (needs at least +1 against all three)

| Dataset | Condition | Estimate [95% interval] | p | Holm p | Verdict |
|---|---|---|---|---|---|
| wisdm | N2 | B1: +4.38 [2.98, 5.83]; B2: +1.88 [0.82, 3.04]; B3: +1.32 [0.51, 2.21] | 0.002 | 0.026 | **supported** |
| wisdm | N4 | B1: +2.36 [1.43, 3.38]; B2: +0.58 [-0.40, 1.88]; B3: +0.28 [-0.37, 1.16] | 0.474 | 1.000 | not supported |
| wisdm | N8 | B1: +4.85 [3.27, 6.27]; B2: +4.73 [3.39, 6.02]; B3: +4.56 [3.08, 5.94] | <0.001 | 0.006 | **supported** |
| speech | N2 | B1: +0.80 [0.37, 1.26]; B2: +0.35 [-0.03, 0.75]; B3: +0.43 [0.11, 0.77] | 0.068 | 0.544 | not supported |
| speech | N4 | B1: +0.65 [0.37, 0.94]; B2: +0.63 [0.35, 0.91]; B3: +0.66 [0.38, 0.95] | <0.001 | 0.006 | not supported |
| speech | N8 | B1: +0.53 [0.29, 0.77]; B2: +0.53 [0.29, 0.77]; B3: +0.53 [0.29, 0.77] | <0.001 | 0.006 | not supported |

### H2. B6 minus static (each lower bound above -1) and bytes saved (lower bound at least 30%)

| Dataset | Condition | Estimate [95% interval] | p | Holm p | Verdict |
|---|---|---|---|---|---|
| wisdm | N1 | B1: +5.21 [3.30, 7.02]; B2: +1.72 [0.27, 3.48]; B3: +0.39 [-0.54, 1.64]; bytes saved vs B3: +54.91 [52.51, 57.52] | 0.004 | 0.048 | **supported** |
| wisdm | N3 | B1: +4.69 [2.97, 6.31]; B2: +1.15 [-0.09, 2.93]; B3: +1.60 [0.42, 2.96]; bytes saved vs B2: +58.08 [55.57, 60.20] | <0.001 | 0.008 | **supported** |
| wisdm | N5 | B1: +5.00 [3.41, 6.59]; B2: +1.44 [-0.10, 3.42]; B3: +0.36 [-0.81, 1.96]; bytes saved vs B3: +55.76 [53.74, 58.08] | 0.024 | 0.238 | not supported |
| speech | N1 | B1: +2.30 [1.71, 2.93]; B2: +0.62 [0.12, 1.09]; B3: +0.06 [-0.02, 0.14]; bytes saved vs B3: +73.53 [72.57, 74.43] | <0.001 | 0.006 | **supported** |
| speech | N3 | B1: +1.78 [1.22, 2.37]; B2: +0.03 [-0.20, 0.27]; B3: +0.77 [0.30, 1.24]; bytes saved vs B2: +75.41 [73.99, 77.27] | <0.001 | 0.006 | **supported** |
| speech | N5 | B1: +2.05 [1.45, 2.72]; B2: +0.17 [-0.33, 0.72]; B3: +0.03 [-0.26, 0.33]; bytes saved vs B3: +75.35 [74.55, 76.07] | <0.001 | 0.006 | **supported** |

### H4. B6 minus local-only (lower bound above -1 in all conditions)

| Dataset | Condition | Estimate [95% interval] | p | Holm p | Verdict |
|---|---|---|---|---|---|
| wisdm | all | N1: +5.21 [3.30, 7.02]; N2: +4.38 [2.98, 5.83]; N3: +4.69 [2.97, 6.31]; N4: +2.36 [1.43, 3.38]; N5: +5.00 [3.41, 6.59]; N6: +4.32 [2.60, 5.92]; N7: +5.15 [3.25, 7.02]; N8: +4.85 [3.27, 6.27] | <0.001 | 0.006 | **supported** |
| speech | all | N1: +2.30 [1.71, 2.93]; N2: +0.80 [0.37, 1.26]; N3: +1.78 [1.22, 2.37]; N4: +0.65 [0.37, 0.94]; N5: +2.05 [1.45, 2.72]; N6: +1.98 [1.46, 2.54]; N7: +2.29 [1.66, 2.94]; N8: +0.53 [0.29, 0.77] | <0.001 | 0.006 | **supported** |

### H5. Late-reply share of B3 minus that of B6, points

| Dataset | Condition | Estimate [95% interval] | p | Holm p | Verdict |
|---|---|---|---|---|---|
| wisdm | N2 | B3 minus B6: +29.16 [27.22, 31.18] | <0.001 | 0.006 | **supported** |
| wisdm | N3 | B3 minus B6: +32.26 [29.83, 34.59] | <0.001 | 0.006 | **supported** |
| wisdm | N4 | B3 minus B6: +15.42 [12.39, 18.83] | <0.001 | 0.006 | **supported** |
| wisdm | N5 | B3 minus B6: -1.27 [-3.01, 0.53] | 1.000 | 1.000 | not supported |
| wisdm | N6 | B3 minus B6: +11.36 [6.40, 19.38] | <0.001 | 0.006 | **supported** |
| wisdm | N8 | B3 minus B6: +82.17 [74.19, 90.03] | <0.001 | 0.006 | **supported** |
| speech | N2 | B3 minus B6: +47.72 [44.81, 50.65] | <0.001 | 0.006 | **supported** |
| speech | N3 | B3 minus B6: +53.12 [51.44, 54.72] | <0.001 | 0.006 | **supported** |
| speech | N4 | B3 minus B6: +51.66 [48.46, 54.87] | <0.001 | 0.006 | **supported** |
| speech | N5 | B3 minus B6: +5.30 [3.08, 7.52] | <0.001 | 0.006 | **supported** |
| speech | N6 | B3 minus B6: +12.63 [6.88, 20.76] | <0.001 | 0.006 | **supported** |
| speech | N8 | B3 minus B6: +41.43 [37.44, 45.64] | <0.001 | 0.006 | **supported** |

### H6. B6 minus B5b, points, two-sided

| Dataset | Condition | Estimate [95% interval] | p | Holm p | Verdict |
|---|---|---|---|---|---|
| wisdm | N2 | B6 minus B5b: +0.04 [-0.33, 0.37] (tie by the 1-point rule) | 0.797 | 1.000 | not supported |
| wisdm | N4 | B6 minus B5b: +0.51 [0.08, 0.97] (tie by the 1-point rule) | 0.024 | 0.238 | not supported |
| wisdm | N6 | B6 minus B5b: +0.04 [-0.43, 0.44] (tie by the 1-point rule) | 0.816 | 1.000 | not supported |
| speech | N2 | B6 minus B5b: +0.03 [-0.23, 0.31] (tie by the 1-point rule) | 0.864 | 1.000 | not supported |
| speech | N4 | B6 minus B5b: +0.21 [-0.08, 0.49] (tie by the 1-point rule) | 0.148 | 1.000 | not supported |
| speech | N6 | B6 minus B5b: +0.03 [-0.15, 0.22] (tie by the 1-point rule) | 0.730 | 1.000 | not supported |

