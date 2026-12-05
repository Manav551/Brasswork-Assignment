# Brasswork Makerspace — Drafting Evaluation Report

- **Generated at (UTC):** `2026-12-05T12:25:59.340309+00:00`
- **Evaluation Mode:** `offline`
- **Model:** `(none - deterministic offline fallback)`
- **Samples Evaluated:** `30`
- **Consistency Runs:** `3`

## 1. Tag Performance

- **Exact Tag-Set Match:** 28/30 (93.3%)
- **Micro Precision:** 0.955
- **Micro Recall:** 1.000
- **Micro F1 Score:** 0.977

### Per-Tag Breakdown

| Tag | Support | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `woodworking` | 5 | 5 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| `electronics` | 6 | 6 | 1 | 0 | 0.857 | 1.000 | 0.923 |
| `3d_printing` | 6 | 6 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| `laser_cutting` | 0 | 0 | 0 | 0 | 0.000 | 0.000 | 0.000 |
| `textiles` | 5 | 5 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| `metalwork` | 6 | 6 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| `software` | 5 | 5 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| `repair` | 9 | 9 | 1 | 0 | 0.900 | 1.000 | 0.947 |

## 2. Needs-Review Flag Performance

- **Accuracy:** 100.0%
- **Precision:** 1.000
- **Recall:** 1.000
- **F1 Score:** 1.000

### Confusion Matrix

| | Predicted: Review (`true`) | Predicted: Standard (`false`) |
| --- | ---: | ---: |
| **Expected: Review (`true`)** | 4 (TP) | 0 (FN) |
| **Expected: Standard (`false`)** | 0 (FP) | 26 (TN) |

## 3. Consistency & Latency

- **Cross-Run Tag-Set Agreement (3 runs):** 100.0%
- **Cross-Run Needs-Review Agreement (3 runs):** 100.0%
- **Average Draft Latency:** 0.414 ms
- **Min / Max Draft Latency:** 0.076 ms / 1.387 ms

## 4. Error Analysis

### Tag Mismatches (2)

- **S06**: expected `['software']`, predicted `['electronics', 'software']` (missing=[], extra=['electronics']) — exp: `I write Python scripts at work.` | idea: `A sensor dashboard for my building's water tank.`
- **S12**: expected `['electronics', 'metalwork']`, predicted `['electronics', 'metalwork', 'repair']` (missing=[], extra=['repair']) — exp: `I repair old radios as a hobby. I worked in a fabrication shop years ago.` | idea: `A weather station with a few sensors.`

### Needs-Review Mismatches (0)

No needs-review mismatches on the labelled sample.
