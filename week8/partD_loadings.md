# Task D · What the components are

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · Figures: [scree](partD_scree.png), [scores](partD_scores.png)

Written by `partD_pca.py`, so every number here comes from the run.

## D2 · The memo's "95% is a single factor"

I can reproduce it. On the 31 panel columns, centred but **not** scaled, PC1 holds **99.997%** of the
variance and one component passes 95%. That component is `income_household_pkr`, loading 1.000.

Income has a standard deviation of 716,722 rupees. Creatinine has one of
0.22 mg/dL. PCA looks for variance, and variance has units, so it found the column with the
biggest numbers. Written in millions of rupees, the same incomes would almost vanish. **The 95% is a fact about how the
spreadsheet is written. It says nothing about patients.**

Standardise the same 31 columns and PC1 falls to **17.15%**, and it takes 23 components to reach 95%. Its two
largest loadings are then `glucose_mgdl` and `glucose_mmol`, 0.381 each: one blood test voting twice
because it's in the file twice. That is why D3 drops the derived columns first.

## D3 · How many components

**I kept k = 4, by the elbow rule.** The first four explain 17.9%, 14.0%, 12.2% and 8.6%; the
fifth drops to 4.9% and the rest tail off slowly.

The other rule, 95% of the variance, gives **k = 19**. That discards five columns out of 24 and leaves nineteen axes, most
of which nobody could name. I prefer four because each can be explained to a doctor. The price is stated: four components
keep 53% of the variance, so 47% is gone. Task E measures what a model loses by it.

## The loadings

| | Variance | Five largest loadings | My name for it |
|---|---|---|---|
| **PC1** | 17.9% | Glucose +0.41, BMI +0.38, Triglycerides +0.36, HDL cholesterol −0.35, HbA1c +0.35 | **Sugar and weight, HDL opposite** |
| **PC2** | 14.0% | Vitamin D +0.43, Haemoglobin +0.43, Platelets +0.42, Ferritin +0.42, Albumin +0.37 | **Blood and nutrition stores** |
| **PC3** | 12.2% | Creatinine +0.47, AST +0.46, ALT +0.38, Potassium +0.27, White cells +0.27 | **Liver and kidney markers** |
| **PC4** | 8.6% | Diastolic pressure +0.59, Systolic pressure +0.56, Pulse +0.40, Age +0.24, Triglycerides −0.15 | **Blood pressure and pulse** |

- **PC1 is a contrast.** Sugar, weight and triglycerides go up while HDL, the "good" cholesterol, goes down. HDL's −0.35 is
  one of the biggest loadings on the axis. A high PC1 score means high sugar *and* low HDL.
- **PC3 is mixed.** Creatinine is a kidney marker and AST and ALT are liver enzymes, so the name says both.
- PCA was never told which tests belong together. These four groups match the four blocks in
  [partC_3.png](partC_3.png), which used the correlations directly.
- The sign of a component is arbitrary. I flipped each so that its largest loading is positive.

<details><summary>All 24 loadings (0.25 or more in bold)</summary>

| Column | PC1 | PC2 | PC3 | PC4 |
|---|---|---|---|---|
| BMI | **+0.38** | +0.00 | −0.14 | −0.14 |
| Systolic pressure | +0.20 | −0.00 | −0.15 | **+0.56** |
| Diastolic pressure | +0.17 | −0.00 | −0.13 | **+0.59** |
| Pulse | +0.05 | +0.01 | −0.06 | **+0.40** |
| Glucose | **+0.41** | +0.00 | −0.16 | −0.12 |
| HbA1c | **+0.35** | −0.00 | −0.15 | −0.13 |
| Total cholesterol | +0.20 | −0.00 | +0.05 | −0.04 |
| HDL cholesterol | **−0.35** | −0.01 | +0.13 | +0.14 |
| Triglycerides | **+0.36** | +0.01 | −0.13 | −0.15 |
| Creatinine | +0.13 | −0.02 | **+0.47** | +0.06 |
| Haemoglobin | +0.00 | **+0.43** | +0.03 | −0.00 |
| White cells | +0.07 | **+0.29** | **+0.27** | +0.06 |
| Platelets | +0.00 | **+0.42** | +0.01 | −0.00 |
| ALT | **+0.25** | −0.02 | **+0.38** | +0.01 |
| AST | +0.13 | −0.02 | **+0.46** | +0.07 |
| TSH | +0.01 | +0.22 | −0.01 | −0.00 |
| CRP | **+0.28** | −0.01 | +0.12 | −0.08 |
| Vitamin D | +0.00 | **+0.43** | +0.02 | +0.00 |
| Ferritin | +0.00 | **+0.42** | +0.02 | +0.02 |
| Albumin | −0.05 | **+0.37** | −0.21 | −0.04 |
| Sodium | +0.06 | −0.01 | +0.23 | +0.05 |
| Potassium | +0.07 | −0.01 | **+0.27** | +0.05 |
| Activity score | +0.02 | −0.00 | +0.00 | +0.00 |
| Age | +0.07 | −0.01 | −0.06 | +0.24 |

</details>

## Does the fill change the answer?

| Rows and fill | PC1 | Elbow k | 95% k | PC1's top three |
|---|---|---|---|---|
| this note: median fill, 9,000 rows | 17.9% | 4 | 19 | Glucose +0.41, BMI +0.38, Triglycerides +0.36 |
| HbA1c by regression on glucose, 9,000 rows | 18.8% | 1 | 19 | Glucose +0.41, HbA1c +0.40, BMI +0.38 |
| complete rows only, 5,665 | 18.5% | 4 | 19 | Glucose +0.41, HbA1c +0.39, BMI +0.39 |

Task B chose a regression fill for HbA1c. This note uses the median so that it can be checked against the brief's reference
run. The names and the 95% rule survive the switch. **The elbow rule doesn't.** It picks the sharpest bend in the scree, and
with the median the bend after PC4 is clearly sharper than the one after PC1, 3.07 points against 2.20. With the
regression fill they tie at 3.08, and the rule happens to hand the tie to PC1.

So k = 4 is my judgement as well as the rule's. One component would throw away three that have a clear meaning, and in both
runs everything after PC4 is flat. Anyone quoting this k should say which fill it came from.
