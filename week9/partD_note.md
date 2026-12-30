# Task D · The classifier, twice

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · Written by `partD_logistic.py` · The hand step is in [partD_byhand.md](partD_byhand.md)

Fitted on the published 1,680 training rows (10.0% diagnosed). X is 1,680 × 9, rank 9, cond(X) = 1.9e+03.

## D1 · A solver that must not converge

| Steps | Newton (β₀, β₁) | Loss | Boundary | Descent, η = 1 (β₀, β₁) | Loss | Boundary |
|---|---|---|---|---|---|---|
| 10 | (−46.68, +18.67) | 4.4e-05 | 2.500000 | (−1.24, +0.69) | 4.5e-01 | 1.788 |
| 40 | (−118.29, +47.32) | 2.7e-11 | 2.500000 | (−3.48, +1.53) | 2.5e-01 | 2.270 |
| 100 | (−125.50, +50.20) | 6.3e-12 | 2.500000 | (−5.72, +2.40) | 1.5e-01 | 2.387 |
| 1,000 | (−138.06, +55.22) | 5.1e-13 | 2.500000 | (−14.32, +5.80) | 2.7e-02 | 2.468 |

- **Why there is no answer.** A line at 2.5 hours separates the four students perfectly, so doubling both weights always lowers the loss a little more. The loss heads for 0 and never gets there, so no
  finite weights are "the maximum-likelihood ones". What a solver prints is just where it was told to stop.
- **Why I'd report −β₀/β₁.** It is the study time at which the prediction flips, and it settles at 2.5 while the weights keep growing. Newton has it from the first step, because the data are symmetric about 2.5.
  Descent creeps up to it.

(The brief's log-loss of 2.86 × 10⁻¹¹ is the loss *going into* step 40, with p clipped at 10⁻¹². After step 40 the exact loss is 2.66e-11. My W is floored at 10⁻¹⁰, which is what gives its (−118.29, +47.32).)

## D2 · Gradient descent

Raw columns, 30,000 steps:

| η | Verdict | Log-loss, exact | Log-loss, p clipped at 10⁻¹² | max\|β − Newton\| |
|---|---|---|---|---|
| 1e-01 | stalled | 190.129861 | 2.763102 | 30.66 |
| 1e-04 | stalled | 0.322316 | 0.322316 | 10.84 |
| 1e-06 | stalled | 0.331583 | 0.331583 | 10.86 |

**The 2.763 at η = 0.1 is not really a log-loss.** The weights are so large that the model gives every patient a probability of about 0, the 168 diagnosed ones included. The true loss at the last step is **190**,
and over the last thousand steps it swings between 8 and 238, so even that number is only where it happened to stop.
2.763 is 10% × ln(10¹²): the share diagnosed times the largest penalty the clipping allows. Either way it is far worse than the 0.693 for guessing 0.5.

Standardised with η = 0.5, it converges in **1,046** steps to a log-loss of **0.28036271**, and the back-transformed coefficients are within **4.1e-08** of Newton's.

**The brief says 1,055 steps, and I don't get that from the training rows.** I get exactly 1,055, and its 4.0 × 10⁻⁸, when I standardise with the mean and sd of **all 2,400** rows, test rows included. The brief forbids that in
its second rule. Here it changes only the number of steps, not the answer, because the back-transform undoes any scaling. I report 1,046.

## D3 · Newton against descent

Newton reaches the same loss on the **raw** columns in **8** steps. (The brief counts 9. By step 8 nothing moves by more than 10⁻¹³, so a ninth would only confirm it.)

**Why it doesn't care about units.** The gradient says which way is downhill, and its size depends on the units. (X′WX)⁻¹ measures how curved the loss is in each direction, in the same units, and dividing by it cancels them: a
flat direction gets a long step and a steep one a short step. Measure glucose in mmol/L and Newton takes the same path to the same predictions. One fixed learning rate gives every direction the same treatment, so it has to be
small enough for the steepest, and then crawls along the flattest.

**What it costs.** Each step builds and solves a p × p system, about n·p² + p³ operations against n·p for descent. With 9 columns that is nothing. With 100,000 columns, or data too large to hold in memory, I'd choose gradient
descent. Newton can also overshoot when the fitted probabilities get close to 0 or 1, as D1 shows.

## D4 · Reading the coefficients

Every line compares patients who are alike on all the other columns. The full table is in [partD_coefficients.csv](partD_coefficients.csv).

| Column | β | Odds ratio | 95% range | In plain English |
|---|---|---|---|---|
| `age_years` | +0.036499 | **1.03717** | 1.02 to 1.05 | One year older goes with odds 1.037 times as high; ten years, 1.44 times. |
| `bmi` | +0.069677 | **1.07216** | 1.04 to 1.11 | One more BMI point goes with odds 1.072 times as high. |
| `glucose_mgdl` | +0.031866 | **1.03238** | 1.02 to 1.04 | One more mg/dL goes with odds 1.032 times as high; ten more, 1.38 times. |
| `sbp_mmhg` | +0.014166 | **1.01427** | 1.00 to 1.03 | One more mmHg goes with odds 1.014 times as high; ten more, 1.15 times. |
| `family_history` | +0.769996 | **2.15976** | 1.51 to 3.09 | A diagnosed close relative goes with odds 2.16 times as high. |
| `smoker` | +0.451873 | **1.57125** | 1.04 to 2.37 | Smokers have odds 1.57 times those of otherwise similar non-smokers. |
| `activity_hrs_week` | −0.173354 | **0.84084** | 0.75 to 0.94 | One more active hour a week goes with odds 0.84 times as high, so lower. |
| `sex=M` | +0.238005 | **1.26872** | 0.90 to 1.78 | Men have odds 1.27 times those of otherwise similar women, but the range includes 1. |

The range is ±1.96 standard errors, the usual large-sample approximation. These are associations, not effects.

**An odds ratio is not a change in probability.** For family history, 2.16:

| Probability without it | Odds | × 2.16 | Probability with it | Probability multiplied by |
|---|---|---|---|---|
| 0.05 | 0.0526 | 0.1137 | **0.102** | 2.04 |
| 0.40 | 0.6667 | 1.4398 | **0.590** | 1.48 |

The same ratio adds 5 points to one patient and 19 to the other. "116% more likely" is wrong for both.

## D5 · The oracle

`LogisticRegression(C=1e12, …)` in scikit-learn 1.9.1 differs from my Newton by at most **2.6e-06** (the brief quotes 8.2 × 10⁻⁶). It is used for nothing else here.

**Why C must be so large.** scikit-learn adds a penalty that pulls coefficients towards zero, and C is one over its strength. At the default C = 1 it answers a different question. On this matrix family history becomes
+0.694 instead of +0.770, and the intercept −5.36 instead of −10.86. C = 10¹² makes the penalty too small to matter.
