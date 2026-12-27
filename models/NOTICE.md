# Notice for the model files

**UCI-HAR models (`models/ucihar/`): research use only.** They were trained on the UCI-HAR dataset, whose own README prohibits commercial use. The MIT licence of this repository does not apply to them. Cite D. Anguita et al., "A Public Domain Dataset for Human Activity Recognition Using Smartphones," ESANN 2013.

The files `models/ucihar/seed*/oof.npz` are left out because they contain the activity labels and person numbers of that dataset. To rebuild them, download the dataset and follow `07_Source_Code/training/README.md`. The finished calibration files are in `10_Tuning/calibration/`, so the test runs and the analysis do not need them.

The WISDM and Speech Commands models were trained on processed copies of datasets published under CC BY 4.0. Sources: `05_Dataset_Manifest.md`.
