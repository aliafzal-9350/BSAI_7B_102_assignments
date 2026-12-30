# Week 8 · Explore it, clean it, reduce it: the screening drive

**Name:** Ali Afzal
**Roll No.:** SU92-BSAIM-F23-102
**Section:** BSAI · Section 7B
**Subject:** Data Visualization

My solution to the class task in [TASKS.md](TASKS.md). Three unchecked files from the Ministry of Health's screening
drive, and a memo with four claims. Each claim is correct arithmetic, and each is wrong.

← [Back to all weeks](../README.md)

## The memo's four claims

| The memo | What the data says | Where |
|---|---|---|
| Mean HbA1c is 6.65%, so the population is pre-diabetic | The test is blank more often when sugar is normal, so the measured patients are the sicker ones. Filled from glucose, the mean is **6.49%** | [B](partB_imputation.md) |
| Activity goes with *higher* cholesterol, r = +0.25 | Inside every kind of area it is about **−0.74**. City patients are both more active and higher in cholesterol | [C](partC_2.png) |
| 95% of the variation is a single factor | That factor is household income in rupees. Standardised, the first component holds **17%** | [D](partD_loadings.md) |
| Questionnaire version predicted with 66% accuracy | Columns were chosen before the split. Done honestly it is **52.75%**, and chance is 52.50% | [E](partE_note.md) |

## Run it, in this order

```bash
cd week8
pip install -r requirements.txt     # pandas, numpy, matplotlib, scikit-learn (versions inside)
python selfcheck.py                 # optional: toolkits and data load
python partA_process.py             # data/ -> audit -> clean/, partA_audit.txt, partA_decisions.md
python partB_stats.py               # clean/ -> partB_stats.csv, partB_imputation.md
python partC_figures.py             # clean/ -> partC_1.png .. partC_4.png
python partD_pca.py                 # clean/ -> partD_scree.png, partD_scores.png, partD_loadings.md
python partE_reduce.py              # clean/ -> partE_note.md               (about 30 s)
python partF_leak_curve.py          # clean/ -> partF_leak.csv, partF_leak.png   (about a minute)
```

Every path is relative to the script, so it runs from any checkout. `data/` holds the raw files exactly as the
course shipped them, and no script writes to it. `clean/` is written only by `partA_process.py`. All figures are
300 dpi with a source note, and every random step has a stated seed.

## What's here

| File | Task | What it is |
|---|---|---|
| [partA_process.py](partA_process.py) | A | One script: raw → printed [audit](partA_audit.txt) → one rule per defect → `clean/` |
| [partA_decisions.md](partA_decisions.md) | A | 25 decisions: what, how detected, rule, rows affected. Written by the script |
| [partB_stats.py](partB_stats.py) | B | [Statistics for 25 columns](partB_stats.csv), and [what each way of filling HbA1c costs](partB_imputation.md) |
| [partC_figures.py](partC_figures.py) | C | [Distribution](partC_1.png), [reversal](partC_2.png), [correlations](partC_3.png), [map](partC_4.png) |
| [partD_pca_byhand.md](partD_pca_byhand.md) | D1 | PCA on five patients, ten steps with the arithmetic |
| [partD_pca.py](partD_pca.py) | D | [Scree](partD_scree.png), [scores](partD_scores.png), and [what the components are](partD_loadings.md) |
| [partE_reduce.py](partE_reduce.py) | E | [The note](partE_note.md): the column from after the diagnosis, choosing against mixing, the 66% |
| [partF_leak_curve.py](partF_leak_curve.py) | F3 bonus | [The leak against sample size](partF_leak.png), and [what it means](partF_note.md) |
| [columns.py](columns.py) | all | Which column is measured, derived, noise, or recorded too late. Every script imports the same lists |

`vizlib.py`, `geolib.py`, `dashlib.py` and `edalib.py` are the course toolkits, unchanged.

## Every expected check, reproduced

`partA_process.py` asserts 51 published numbers and stops if one is off. Parts B to E assert theirs too. The main ones:

| Check | Expected | Mine |
|---|---|---|
| Patients; rows complete on every column | 9,000; 5,679 | ✓ |
| Patients with both columns; pooled r; weighted within-area r | 8,570; +0.2518; −0.7397 | ✓ |
| CRP flagged by the IQR fence / by 3 sd | 520 / 161 | ✓ |
| PCA by hand: eigenvalues | 1.9, 0.1 | ✓ |
| Unscaled PC1; components for 95% | 99.997%; 1 | ✓ |
| Standardised, 31 columns: PC1; k for 80 / 90 / 95% | 17.15%; 15 / 20 / 23 | ✓ |
| 24 columns: k for 80 / 90 / 95% | 12 / 17 / 19 | ✓ |
| Baseline / 24 columns / `meds_dispensed` alone | 0.7410 / 0.8707 / 0.9686 | ✓ (0.8706, see below) |
| Pilot, honest / leaked / gap | 0.5275 / 0.6610 / +0.1335 | ✓ |

## Judgement calls worth knowing

- **Seventeen negative concentrations.** Vitamin D or HDL can't be zero or below. The brief doesn't list them; I blanked
  them. That moves a few results by one in the last decimal, such as 0.8707 to 0.8706, and complete rows from 5,679 to 5,665.
- **Impossible blood pressures.** Where the lower reading is at or above the upper one I blanked both, because nothing says
  which of the two is wrong.
- **The elbow is not solid.** k = 4 holds with a median fill, but with my own HbA1c fill the rule ties between 1 and 4. The
  [note](partD_loadings.md) says so.
- **The map answers "where is the rate high", not "where are clinics short".** D24 has one clinic per 236,111 residents,
  against a median of 99,378, and its rate is ordinary. Whoever places the six clinics needs both.
- **Six patients have `consent_flag` = 0.** I kept them, as the published counts do, and flagged them. Whether their records may
  be used is the Ministry's decision.
