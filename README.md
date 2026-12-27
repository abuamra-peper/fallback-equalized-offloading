# When Is Offloading Worthwhile? A Fallback-Equalized Evaluation of Deadline-Aware Edge–Cloud Inference for IoT

Code, configurations, models, logs and analysis for the manuscript of this title by Ali Mohamed Abuamra, Omar M. AbuAmra and Mahmoud Abuamra. The manuscript has not been peer reviewed.

Repository: https://github.com/abuamra-peper/fallback-equalized-offloading

**The network is emulated and the device speed is assigned. Results in `10_Statistical_Analysis/simulated_map/` are simulated.** Nothing here was measured on a deployed IoT system.

## Where to start

| Goal | Go to |
|---|---|
| Run the code or repeat the analysis | `07_Source_Code/README.md` |
| See what was reproduced and what was not | `15_Reproducibility_README.md` |
| Check the hypotheses, thresholds and later changes | `04_Research_Protocol.md` (Section 14: dated change log), `frozen_protocol/` |
| See how each baseline differs from its source | `06_Algorithm_Design.md` |
| Read the results | `10_Statistical_Analysis/README.md` |

Other folders: `08_Experiment_Configurations` (run lists), `09_Raw_Experimental_Results` (logs of the 955 emulated runs), `10_Tuning` (540 tuning runs), `11_Figures`, `emulator_validation`, `models`, `reproducibility_audit`.

Some documents mention files that are not included, such as the project charter, literature notes, the dataset pilot and `models/training_parts/`.

## Data

The datasets are not included. `05_Dataset_Manifest.md` gives the sources and checksums, and the scripts prepare them.

## Licence

MIT, see `LICENSE`, with these limits:

- **The licence does not cover the datasets.** Their own terms apply. WISDM and Speech Commands v2 are published under CC BY 4.0.
- **The UCI-HAR models in `models/ucihar/` are for research use only,** see `models/NOTICE.md`.

## AI assistance

Claude, an AI system by Anthropic, was used to write the code, run the experiments and analysis, and draft these documents, under the direction of the authors.
