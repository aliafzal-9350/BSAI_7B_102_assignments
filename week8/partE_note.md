# Task E · Reduce, select, and an honest number

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · Written by `partE_reduce.py`

All scores are 5-fold stratified cross-validation (seed 0), with every learned step inside the pipeline unless the row
says "leaked". The baseline is always saying "negative", which is right 74.1% of the time.

## E1 · The column that must not be there

| Inputs | Accuracy | AUC |
|---|---|---|
| always say “negative” | 0.7410 | 0.5000 |
| `meds_dispensed` alone | 0.9686 | 0.9689 |
| 24 lab columns | 0.8706 | 0.9260 |
| 24 lab columns + `meds_dispensed` | 0.9753 | 0.9938 |

`meds_dispensed` is one 0/1 column, and it beats the whole lab panel. That is a warning sign, not a success. The pharmacy hands
out medication **after** the clinician has decided, so the column records the decision. A model that uses it reports that
the pharmacy and the clinician agreed, which the Ministry already knew. The model is supposed to flag someone when their blood
results arrive, and at that moment this column is empty for everyone. It is the most dangerous column in the file because it
looks like the best one: nothing would seem wrong until the model met a real new patient. I removed it. The honest figure is
**0.871** accuracy against a baseline of 0.741.

## E2 · Choosing columns, or mixing them

**Two filters that mislead.**

- `VarianceThreshold(0.01)` drops **0** columns from standardised data, because every variance is 1. On raw data it
  drops only `consent_flag` (variance 0.000666). It would also drop any useful column written in small
  units, so it measures units and not usefulness. I used `constant_columns()` instead, which has no units.
- `SelectKBest` over all 31 columns keeps **both** `glucose_mgdl` and `glucose_mmol`. It scores each column alone, so it can't
  see that they are the same test. The correlation filter at 0.95 does catch them.

| Model | Accuracy | AUC |
|---|---|---|
| All 24 columns | 0.8706 | 0.9260 |
| **SelectKBest, 10 real columns** | 0.8709 | 0.9264 |
| LDA, 1 component | 0.8703 | 0.9242 |
| PCA, k = 2 | 0.8363 | 0.8855 |
| PCA, k = 4 (the elbow) | 0.8539 | 0.9053 |
| PCA, k = 6 | 0.8613 | 0.9178 |
| PCA, k = 10 | 0.8657 | 0.9183 |
| PCA, k = 19 (the 95% rule) | 0.8686 | 0.9226 |
| PCA, k = 24 | 0.8708 | 0.9260 |

Accuracy moves by about ±0.003 from fold to fold, so differences in the third or fourth decimal mean nothing.

**My recommendation: choose columns. Use the ten that `SelectKBest` keeps:** BMI, Systolic pressure, Diastolic pressure, Glucose, HbA1c, HDL cholesterol, Triglycerides, ALT, CRP, Age.

- Ten real columns score the same as all 24 (0.871 against 0.871), and the Ministry can stop paying for
  the other tests *for this purpose*. PCA saves no tests: every component needs all 24 measured first.
- The 95% rule is a poor buy. Nineteen components score 0.869 and no one can name them.
- The elbow is a better buy than the rule: four numbers reach 0.854, 98% of the full accuracy.
  I would use those four to *describe* patients, not to screen them.
- LDA matches the full model with **one** number (0.870). It was told the diagnosis and looked for the direction that
  separates it. PCA looks for spread, and never sees the diagnosis.

**When mixing would win.** Here the signal sits in a few columns that a doctor can read. Extraction would win if it were spread
thinly over many noisy, overlapping columns (spectra, images, sensor traces), if there were more columns than patients, or if
nobody needed to know what each input means.

I drew no t-SNE. Nothing here needed one, and its gaps and cluster sizes can't be read as evidence.

## E3 · The memo's 66%

`questionnaire_arm` was set by a random number generator, so nothing should predict it. On the 200 pilot patients, chance is
0.5250.

| Setup | Honest | Leaked | Gap |
|---|---|---|---|
| Pilot, 31 columns → 496 products, best 10 | **0.5275** (sd 0.0372) | 0.6610 (sd 0.0195) | **+0.1335** |
| Pilot, no products, best 8 | 0.4845 | 0.5580 | +0.0735 |
| All 9,000 patients, same setup as row 1 | 0.4953 | 0.5238 | +0.0284 |

The memo's 66% is the leaked number. The honest one is 0.5275: a coin toss. **There is no evidence that the
two questionnaires were given out unevenly.**

1. **Where the 13 points came from.** `SelectKBest` saw all 200 labels and kept the ten products that happened to line up with
   them best. In 200 patients pure noise lines up a little (mean |r| 0.05), and the best ten of 496 line up more (mean
   |r| 0.18). They were picked *because* they fit those rows, including every row later used as a test, so testing on
   those rows had to beat chance.
2. **Why the gap shrinks with more data.** Chance alignment fades as the sample grows: the ten winners average |r|
   0.03 at 9,000 patients. The gap falls to 21% of its size at 200. The uncomfortable part is that the leak is
   largest when the sample is smallest, which is exactly when I would most want to believe a good number.
3. **What would catch it in the code.** Look for any `.fit()` or `.fit_transform()` that touches the full table before the split,
   above all one that is also given `y`. The habit that makes the mistake impossible is to put every learned step in one
   `Pipeline` and give `cross_val_score` the untouched data.

## My own Tasks B–D, under the same test

Every fill, scale and PCA in Tasks A–D was fitted on all 9,000 patients. If the Ministry asked me to predict `diagnosis` tomorrow:

- **These would move inside the pipeline, because they learn something from the rows:** the median fill, the HbA1c regression
  (its slope, intercept and scatter), the means and sds used to standardise, the PCA axes, the choice of k = 4, and the choice of
  ten columns above. The ten were listed using all rows; the 0.8709 beside them was not, because each fold chose its own ten.
- **These can stay where they are, because they are fixed rules that learn nothing:** removing duplicates, repairing spellings and
  dates, turning codes into blanks, and the range limits for BMI and blood pressure. They would treat one new patient exactly as they
  treated the file. Leaving out derived columns and `meds_dispensed` came from the dictionary, not from a score.
- **These were only descriptive, and claim nothing about new patients:** the statistics table, the blanks analysis, the four figures,
  and the PCA scree and names.

The size of the risk differs too. Filling and scaling on all rows first gives 0.8707 against 0.8706 inside the
pipeline, which is nothing, because neither step looks at the diagnosis. The selector does, and it cost 13 points. I would still put
all of them inside: it takes one line and there is then nothing to argue about.
