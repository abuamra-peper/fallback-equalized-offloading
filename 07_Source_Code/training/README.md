# Training the final models

Follows Section 5 of `frozen_protocol/04_Research_Protocol_v1.0_redacted.md`. Settings: `08_Experiment_Configurations/training/training_config.json`. All training runs on CPU, one thread per model.

1. Download the three archives in `05_Dataset_Manifest.md`, check their SHA-256 values, and unpack them. For the WISDM and Speech Commands development sets, leave out the files of test people (`testing_list.txt` for speech).
2. `prep_sensor.py ucihar RAW OUT`, `prep_sensor.py wisdm RAW OUT`, `prep_speech.py RAW OUT`. These read development people only. `prep_sensor.py --split test` is reserved for the final runs.
3. `run_all.sh CODE DATA PARTS BACKUP` trains everything. It can be stopped and started again.
4. `assemble.py PARTS DATA MODELS` exports to ONNX, checks each export against PyTorch, and writes `oof.npz` and `models.jsonl`.

## Files produced, in `models/`

| File | Content |
|---|---|
| `{wisdm,speech,ucihar}/seed{1..5}/{local,edge,cloud}.onnx` | Main models |
| `.../local-small.onnx`, `.../local-large.onnx` | Other local sizes for the simulated map (WISDM and speech). `local-large` is a copy of `edge`. |
| `speech/seed{k}/local-BC.onnx` | BC-ResNet-1, sensitivity check only |
| `.../oof.npz` | `y`, `s` (person), `idx`, and `logits_{tier}` with `-` written as `_`; every row was predicted by a model that did not train on that person |
| `models.jsonl` | Size, accuracy on held-out development people, ONNX check and SHA-256 per model |
| `training_parts/` | PyTorch weights, held-out logits and training log of every single training run |

Model input `x` is raw float32 `[batch, time, channels]`: WISDM 200 x 6, UCI-HAR 128 x 9, speech 98 x 40 log-mel from `prep_speech.feat`. Normalisation is inside the model. Output `logits` is before temperature scaling.

`idx` is the row in the development-only prepared file (sensor data) or in the sorted official validation list (speech).

## Record of the runs (December 22 and 23, 2026)

- 235 training runs, none failed. Four CPU cores, PyTorch 2.16.0.
- WISDM and UCI-HAR seed 1 gave exactly the same out-of-fold answers as the pilot (35 of 35 fold models), so the recipe was carried over unchanged. BC-ResNet-1 is not expected to match its pilot run exactly, because the pilot used three threads.
- The machine restarted once, at about 02:33 UTC on December 23, while the five BC-ResNet-1 runs were training. They resumed from checkpoints saved after each epoch, with optimiser, schedule and random state restored. The partly finished epochs were repeated.
- The five BC-ResNet-1 runs were started outside `run_all.sh` at the end, only so that all five could run at once. The training script and settings were the same.
- `summarise.py MODELS` writes `development_summary.json`.
- Every ONNX file was read back from `models/` and run at batch sizes 1 and 3, and its SHA-256 compared with `models.jsonl`.
- Files of test people were not unpacked, except that the checksums cover the whole archives.
