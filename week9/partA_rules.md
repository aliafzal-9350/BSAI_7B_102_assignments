# Task A · What may enter X

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · Written by `partA_design.py`, numbers in [partA_audit.txt](partA_audit.txt)

## The three matrices

| | Shape | Rank | cond(X) | cond(X′X) | Safe to invert? |
|---|---|---|---|---|---|
| 1 · measured columns, one region dropped | 1400 × 13 | 13 | 2.518e+06 | 6.34e+12 | Yes, but X′X costs 13 of 16 digits |
| 2 · all four regions | 1400 × 14 | **13** | 2.28e+21 | beyond float64 | **No** |
| 3 · the cost components | 1400 × 4 | 4 | 7.68e+04 | 5.91e+09 | Yes, and it is still not a model |

## The dummy trap

The dependent set, read from the SVD:

    intercept − region=East − region=North − region=South − region=West = 0

Every patient lives in exactly one region, so the four columns add up to the column of ones.

**What does `inv(X′X)` do here?** It returns a matrix. No error, no warning. Its largest entry is 8.8e+12, and multiplied by
X′X it should give the identity but misses by up to 1,310,720. Nothing stopped me because `inv()` only raises when a pivot is *exactly*
zero. Rounding leaves something tiny there instead, and dividing by something tiny gives something huge.

**Why Week 8's `twin_columns()` misses it.** It compares two columns at a time. The four region columns correlate at only
−0.38 to −0.28 with one another. The dependency needs all four and the intercept together, and only the SVD looks at
them all at once.

**The fix I use everywhere:** drop one region. East becomes the baseline, and each region coefficient then reads "compared with East".

## The rule

1. **No part of the target.** If a column is a piece of what I'm predicting, it stays out, alone or with its siblings.
   The three cost components add up to `annual_cost_pkr` on all 1,400 rows, which is why Matrix 3 has an R² of exactly 1.
2. **No column that is arithmetic on others already in X.** Keep the parent or the child, never both, and drop one level of every
   category. The rank is checked after every change to X.
3. **Nothing recorded after the target.** `meds_dispensed` is issued because of the diagnosis, so it doesn't exist when a prediction is needed.
4. **If nobody wrote the `kind` down, I ask one question: at the moment I need the prediction, would this value already exist, and
   would it be the same if the outcome were different?** If I can't answer, it stays out until someone who collected the data can.

Two tests help with an unlabelled column, but neither settles it. The rank finds exact arithmetic. An R² close to 1 finds a copied
target. But one component alone gives an R² of only 0.57, while the perfectly honest `severity_index` gives 0.79. A high score
doesn't convict a column, and an ordinary one doesn't clear it.

## The scale spread

The standard deviation is 248,695 for income and 4.69 for BMI, a ratio of **53,027×**. The brief calls that
"widest to narrowest", but the narrowest column is `insured` at 0.48, so the full spread is **518,382×**. Task B shows what
that does to gradient descent.

## Also noticed

`severity_index` is exactly 10.00 for 64 patients. The scale stops there, so those patients may differ more than the number shows.
No row was dropped for it.
