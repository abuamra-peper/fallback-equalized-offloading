# 05 Dataset Manifest

**Version:** 1.0, December 22, 2026. **Status:** dataset roles and the subject 1649 exclusion agreed by co-author A, as reported by the lead author on December 22, 2026. The rest approved by the lead author with the protocol on December 22, 2026.

All counts below were computed from the downloaded files, not copied from the literature. Audit outputs and scripts are in `pilot_accuracy_gap/`.

## 1. Proposed datasets

| Role | Dataset | Reason |
|---|---|---|
| Main | WISDM 2019, watch | Largest gap, 18 classes, 51 people |
| Main | Speech Commands v2 | Small gap (+1.9 points, pilot gate not passed), 2,618 speakers, and a payload about 7 times larger, so bandwidth matters |
| Boundary case | UCI-HAR | No gap, so offloading should not help |
| Not used | PAMAP2 | No clear gap and too few people; its pilot result is still reported |

**Sensor datasets from UCI**

| | UCI-HAR | WISDM 2019 | PAMAP2 |
|---|---|---|---|
| Official source | [UCI 240](https://archive.ics.uci.edu/dataset/240/human+activity+recognition+using+smartphones) | [UCI 507](https://archive.ics.uci.edu/dataset/507/wisdm+smartphone+and+smartwatch+activity+and+biometrics+dataset) | [UCI 231](https://archive.ics.uci.edu/dataset/231/pamap2+physical+activity+monitoring) |
| DOI | 10.24432/C54S4K | 10.24432/C5HK59 | 10.24432/C5NW2H |
| Creators (UCI record) | J. Reyes-Ortiz, D. Anguita, A. Ghio, L. Oneto, X. Parra | G. Weiss | A. Reiss |
| Sensor used | Waist phone, accelerometer and gyroscope | Watch, accelerometer and gyroscope | Wrist IMU, accelerometer (16 g) and gyroscope |
| Classes | 6 | 18 | 12 (protocol activities) |
| Subjects | 30 | 51 | 9, of which 8 are usable |
| Window | 2.56 s, 50% overlap (as distributed) | 10 s, no overlap | 5 s, no overlap |
| Input shape | 128 x 9 | 200 x 6 | 100 x 6 |
| Payload, float32 | 4,608 bytes | 4,800 bytes | 2,400 bytes |
| Windows after cleaning | 10,299 | 15,386 | 3,819 |

Only the watch is used in WISDM, because the phone and watch are separate devices and would need clock alignment.

**Audio dataset**

| | Speech Commands v2 |
|---|---|
| Source | Google Cloud Storage bucket `download.tensorflow.org`, file `data/speech_commands_v0.02.tar.gz` (last modified April 11, 2018) |
| Sensor | Microphone, 16 kHz, 16-bit, clips of up to 1 s |
| Classes | 35 words |
| Speakers | 2,618 (2,112 train, 256 validation, 250 test) |
| Clips | 105,829 (84,843 train, 9,981 validation, 11,005 test) |
| Model input | 98 frames x 40 log-mel bands, computed from the audio |
| Payload | 32,000 bytes as raw audio; 3,920 bytes if the log-mel input is sent as 8-bit values |

## 2. Downloads

Direct download worked for all four datasets on December 22, 2026. No upload or network change is needed.

| File | Bytes | SHA-256 |
|---|---|---|
| UCI-HAR zip | 61,005,872 | `c00b803081a5c797cd5e4b83700a9810b38d53d9d84e01917e090e1fdbc81031` |
| WISDM zip | 310,292,805 | `6e0147f181d8f5275918db65eeb9dc842a0185d37cb6b2f30cbf74ee6e205469` |
| PAMAP2 zip | 688,226,940 | `76b3580bd5a804121f507717cb498c66a312ef5c774f4a78ac470e6558add352` |
| Speech Commands tar.gz | 2,428,923,189 | `af14739ee7dc311471de98f5f9d2c9191b18aedfe957f4a6ff791c709868ff58` |

## 3. Licensing

All three UCI pages state **CC BY 4.0**, and the Speech Commands archive contains the CC BY 4.0 licence. Two of the UCI archives carry their own wording:

- **UCI-HAR:** the README inside the archive says "Any commercial use is prohibited" and requires citing the ESANN 2013 paper. This conflicts with the CC BY 4.0 label. The proposed handling is to follow the stricter text: research use only, cite the paper, and do not redistribute the data.
- **PAMAP2:** the readme says the data is free for academic research and asks for two citations (ISWC 2012, ABRA 2012).

The repository will hold download and preparation scripts with checksums, not the data.

**Human subjects.** This project collects no new data. The PAMAP2 readme states that subjects agreed to scientific use. No consent or ethics statement was found in the UCI-HAR or WISDM files that were searched, so the original papers must be checked before the manuscript's ethics sentence is written.

## 4. Splits

Splits are by person. Test subjects have not been used for training, tuning or the pilot.

| | Development subjects | Test subjects | Development windows | Test windows |
|---|---|---|---|---|
| UCI-HAR | 21 (official train) | 9: 2, 4, 9, 10, 12, 13, 18, 20, 24 (official test) | 7,352 | 2,947 |
| WISDM | 36 | 15: 1601, 1602, 1609, 1618, 1620, 1621, 1623, 1632, 1636, 1637, 1642, 1643, 1646, 1649, 1650 | 10,915 | 4,471 |
| PAMAP2 | 102, 103, 105, 106, 107, 108 | 101, 104 | 2,871 | 948 |

WISDM and PAMAP2 test subjects were drawn once with NumPy `default_rng(20261222)`. Two PAMAP2 test subjects are too few for a strong claim.

Speech Commands uses the official lists. No speaker appears in more than one of train, validation and test. Test clips were counted but never decoded.

## 5. Problems found and how they are handled

| Finding | Handling |
|---|---|
| **WISDM subject 1649 (test):** the same raw watch readings appear under both "kicking" and "catch", in both sensors, so at least one label is wrong. | Both recordings are dropped for this subject (34 windows). Decided before any test evaluation. |
| **WISDM subject 1629 (development):** 129,773 repeated rows, about half of each watch file | Exact duplicate rows removed |
| **WISDM sampling rate:** nominally 20 Hz, but some recordings were logged at about 50 or 100 Hz (79 subject-activity recordings affected) | Averaged, then resampled to 20 Hz, so that rate does not leak identity or class |
| **WISDM gaps and missing recordings:** after the 1649 exclusion no gap over 1 s remains (all 35 were in that subject); 11 subject-activity pairs are missing or too short | No window may span a gap; missing pairs stay missing |
| **UCI-HAR overlap:** consecutive windows share half their samples | Folds and splits are by subject, so overlapping windows never cross a split. Adjacent windows are not independent, so intervals resample subjects, not windows. |
| **UCI-HAR filtering:** the authors' noise filter and gravity separation cannot be redone from this archive | Accepted and stated as a limitation |
| **PAMAP2 subject 109:** only 12 windows, all rope jumping | Excluded |
| **PAMAP2 class gaps:** rope jumping is absent for four of the eight usable subjects | Reported; macro-F1 for that class is unstable |

| **Speech Commands short clips:** 9,513 training and validation clips are shorter than 1 s | Padded with zeros |
| **Speech Commands duplicates:** 1,269 groups of identical audio | None crosses train and validation, and none has conflicting labels. Kept, as in the official release. Test duplicates are to be checked when the test set is first opened. |

## 6. Leakage checks

| Check | Result |
|---|---|
| Person in both development and test | None, in all four |
| Identical windows, within or across subjects (UCI datasets) | None after cleaning |
| Repeated raw runs across WISDM watch files | Only subject 1649, handled above |
| Channel mean and scale | Fitted on training folds only |
| Epoch or model selection on validation folds | None; the epoch count is fixed |
| Subject identifiers or timestamps as model input | Not used |

## 7. Class balance

- **UCI-HAR:** 1,406 (walking downstairs) to 1,944 (laying) windows per class.
- **WISDM:** near balanced, about 816 to 868 windows per class.
- **PAMAP2:** 95 (rope jumping) to 474 (walking). Imbalanced, so macro-F1 is needed beside accuracy.

- **Speech Commands:** 1,256 to 3,250 training clips per word.

## 8. Review status

| Item | Status |
|---|---|
| Dataset roles in Section 1 | Agreed by co-author A, as reported by the lead author |
| Dropping two recordings of WISDM subject 1649 | Agreed by co-author A, as reported by the lead author |
| Stricter non-commercial wording for UCI-HAR | Approved by the lead author with the protocol |
| Test people listed in Section 4 | Approved by the lead author with the protocol |
