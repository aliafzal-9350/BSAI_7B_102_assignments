# Task B · Five solvers and a descent

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · Written by `partB_linear.py` · The hand derivation is in [partB_byhand.md](partB_byhand.md)

Every fit here uses all 1,400 rows. The question is whether each method reaches a known answer, not whether the model predicts.

## B2 · On a full-rank matrix, all five agree

| Route | Median ms | Largest difference from QR |
|---|---|---|
| `inv` | 0.171 | 2.2e-10 |
| `solve` | 0.077 | 6.0e-10 |
| `cholesky` | 0.180 | 6.1e-10 |
| `qr` | 0.906 | 0.0e+00 |
| `svd` | 0.899 | 8.9e-10 |

The worst disagreement between any two is **1.5e-09** rupees. Coefficients are in [partB_solvers.csv](partB_solvers.csv).

**Why I'd still use QR.** It works on X, where cond(X) = 2.5e+06 costs about 6 digits. Forming X′X squares that to 6.3e+12 and
costs about 13 of the 16. This matrix could afford it. The next one might not, and nothing would say so.

## B3 · On the singular matrix

| Route | max\|β\| | R² | R², rows reordered | max\|β\|, rows reordered | Reordered runs | The brief's run |
|---|---|---|---|---|---|---|
| `inv` | 8.046e+04 | −149.115281 | −2875 to −11.13 | 5.0e+04 to 1.0e+06 | never raised | 2.130 × 10⁵ / −111.02 |
| `solve` | 6.899e+03 | 0.830681 | 0.8307 to 0.8307 | 4.2e+03 to 4.5e+04 | never raised | 2.105 × 10⁵ / 0.830681 |
| `cholesky` | 1.185e+04 | 0.830681 | 0.8307 to 0.8307 | 5.9e+03 to 1.4e+04 | never raised | not given |
| `qr` | 5.887e+16 | 0.830689 | 0.8302 to 0.8306 | 9.1e+16 to 4.2e+17 | never raised | 4.375 × 10¹⁶ / 0.830681 |
| `svd` | 6.606e+03 | 0.830681 | 0.8307 to 0.8307 | 6.6e+03 to 6.6e+03 | never raised | 6.606 × 10³ / 0.830681 |

Reordering the patients changes nothing about the problem, so any number that moves is rounding error. That is also why my figures for
`inv`, `solve` and `qr` don't match the brief's digits, and why nobody's will on another machine. Only the SVD's 6,606 is a real answer.
QR's coefficients are so large that rounding even leaks into its R², which slips to 0.8302 in one order.

1. **How a model with no unique answer has a definite R².** R² depends on the fitted values Xβ. Add 100 to the intercept and take 100 off
   every region: β changes and Xβ doesn't. Every solution gives the same predictions, so the same R² of 0.830681.
2. **R² below 0 means worse than quoting the mean cost to everyone.** That can't happen to a true least-squares fit with an intercept on its own
   training rows, so it proves `inv` didn't return one. `inv` multiplies X′y by a matrix that is itself noise. `solve` never forms that matrix:
   its answer nearly satisfies the equations even when they have many solutions.
3. **What the pseudo-inverse returns.** Of all the coefficient vectors that fit equally well, it gives the shortest. That is one defined choice
   that doesn't depend on row order. It still isn't "the effect of living in East": with all four dummies, that number isn't identified.

**A fifth row the brief leaves out.** Cholesky needs X′X to be positive definite, and this one isn't. Rounding decides whether it notices, and in my six runs it raised 0 times.

**The fix:** drop one dummy. R² stays at 0.830681 and every coefficient has one value and one meaning.

## B4 · Gradient descent

On the raw columns, from β = 0:

| η | Verdict | Steps | Final J | max\|β − β_QR\| |
|---|---|---|---|---|
| 1e-01 | **DIVERGED** | 2 | 1.67e+48 | 5.49e+18 |
| 1e-06 | **DIVERGED** | 3 | 2.03e+38 | 6.06e+13 |
| 1e-12 | stalled | 20,000 | 1.5916e+08 | 8,374.56 |
| 1e-14 | stalled | 20,000 | 1.5917e+08 | 8,374.56 |

The exact J is **3,148,538.297439**. The two stalled runs are 8,374.56 away, and that is simply the intercept. After
20,000 steps only the income coefficient has moved enough to matter, and it has gone to 0.045 when the right value is 0.0006: it is
standing in for the other twelve, which are all still within 0.01 of zero.

Standardised, with η = 0.5, it converges in **615** steps to J = 3,148,538.29743937, and after the back-transform the largest difference from QR is **1.0e-11**.
(The brief counts 617. My rule stops when no coefficient moves by more than 1e−12, which is smaller than the gap between neighbouring
floats near the intercept, so rounding picks the last step or two.)

**The back-transform.** Fitting on z = (x − μ) / s gives ŷ = β̃₀ + Σ β̃ⱼ(xⱼ − μⱼ) / sⱼ. Multiply out and collect terms:

- each xⱼ is multiplied by β̃ⱼ / sⱼ, so **βⱼ = β̃ⱼ / sⱼ**, in rupees per visit instead of rupees per standard deviation of visits;
- what's left doesn't contain x, so **β₀ = β̃₀ − Σ β̃ⱼμⱼ / sⱼ**.

**The memo's claim.** Nothing was unsuitable about the data: income in rupees sat next to BMI in points, so no single learning rate suited both, and
one line of standardising fixed it. That is Week 8's lesson, where unscaled PCA found "one factor" that was household income. In numbers,
cond(X′X) is 6.3e+12 raw and 29 standardised.

## B5 · The path

In [partB_path.png](partB_path.png) the raw walk crosses the valley in a few steps and then takes 3,768 to follow its floor. The loss curve only says "slow";
the path says *why*: the steps point across the valley, not along it.

## B6 · The oracle

| Call, scikit-learn 1.9.1 | Rank it used | R² | max\|sklearn − my QR\| |
|---|---|---|---|
| `LinearRegression(fit_intercept=False)`, as the brief writes it | **11** of 13 | **0.7956** | **8,408** |
| the same with `tol=1e-12` | 13 of 13 | 0.8307 | **2.3e-09** |

**The oracle was wrong, and it didn't say so.** This version treats any direction smaller than `tol` times the largest as zero, and the default is 1e−6.
The smallest here is 4.0e-07 of the largest, because income is in rupees. So it dropped 2 real directions and returned a worse fit without a
warning. Told to keep them, it agrees with my QR to 2.3e-09, as the brief expects (about 3.8 × 10⁻⁹, from an older version). It is the same trap as B4,
now inside the library: the units, not the data. scikit-learn is used for nothing else in Tasks A to C.
