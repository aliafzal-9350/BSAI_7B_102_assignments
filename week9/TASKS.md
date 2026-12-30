# Week 9 — The model you wrote yourself: linear and logistic regression

**Five parts plus a bonus. Marked out of 25.**

Week 8 ended with a processed dataset and a note saying what could be
claimed from it. This week you fit something to it — and for the first
time the thing you hand in is not a figure or a table but a **procedure**:
a function that takes `X` and `y` and returns numbers.

There is one rule and everything follows from it.

> **You write the model. Not the library.**
>
> No `LinearRegression().fit()`. No `LogisticRegression().fit()`. No
> `r2_score`, no `roc_auc_score`, no `confusion_matrix`, no
> `train_test_split`. Every coefficient, every metric and every curve in
> your submission is produced by code you wrote, using `numpy` for linear
> algebra and nothing above it.
>
> `scikit-learn` appears in exactly **two** places — Task B6 and Task D5 —
> where you check your own answer against it and report the agreement to
> the decimal place. That is the only use that will be marked, and a
> submission that quietly fits with it elsewhere scores zero for that part.

This is not nostalgia. Four of the five ways a regression goes wrong are
invisible from the outside of a `.fit()` call, and all four are things the
library did *correctly* while you were not looking:

1. **The matrix was singular and nothing told you.** `np.linalg.inv()` does
   not raise on a rank-deficient `X'X`. It returns a matrix of entries
   around 1e+16 and the coefficients built from it are arithmetic noise —
   noise that still fits your data. On this week's file one such model has
   an **R² of −111.02** and another has coefficients of **4.4 × 10¹⁶**, and
   both ran without a warning.

2. **Gradient descent did not fail — your units did.** One column in rupees
   and one in BMI points puts a factor of **53,027** between two axes of
   the same bowl. On the raw columns, every learning rate either diverges
   in two steps or has not arrived after 20,000. Standardised, the same
   code converges in **617**. The fix is one line and it is not a smaller
   learning rate.

3. **The coefficient changed sign when you added a column.** Not a bug, and
   not a thing to average away. On this file an extra clinic visit is worth
   **+PKR 1,712** in a simple regression and **−PKR 573** in a multiple
   one. Both are correct arithmetic. They answer different questions, and
   only one of them is about the patient.

4. **The score was about the base rate.** At a prevalence of 0.0764,
   predicting "clear" for everybody scores **0.9236**. The honest model
   scores **0.9181** — *worse* — and has an **AUC of 0.7383**, which is to
   say it works. Accuracy could not tell you either of those things.

| | Marks |
|---|---|
| **Setup & hygiene** | 2 |
| **Task A** — the design matrix, before you solve anything | 3 |
| **Task B** — linear regression, five ways, and gradient descent | 4 |
| **Task C** — is it any good, and the memo's two claims | 4 |
| **Task D** — logistic regression, built twice | 4 |
| **Task E** — the honest number | 3 |
| | **20** |
| **Task F** — *bonus, reported separately* | 5 |

Task F is marked out of 5 and reported separately. It is awarded only when
A–E are all at a passing standard, so finish those first.

---

## Where every week returns

| From | The idea | Where it lands this week |
|---|---|---|
| **W1** | Missing is not zero | Task A — a NaN in `X` is a silent row drop in most solvers |
| **W1** | Statistics alone are not enough | Task C — same R², four different residual plots |
| **W3** | Declare every parameter | All of it. The learning rate and the threshold are parameters |
| **W3** | Arithmetically right and still wrong | Tasks B and C, twice each |
| **W4** | A mean of rates is not a rate | Task C — and a pooled slope is not a within-group slope |
| **W5** | Normalize, and name the denominator | Task E — precision and recall have different denominators |
| **W7** | The aggregate moves the other way | Task C — the same failure, now as a coefficient |
| **W8** | Scale before anything that uses variance | Task B — PCA's lesson, now gradient descent's |
| **W8** | A column recorded after the outcome | Task E5 — find it, then **price** it |
| **W8** | Fit on train only | Tasks C and E — no exceptions, and the split rule is published |
| **W8** | A score needs a baseline beside it | Task E — here the baseline wins |

---

## Setup

Everything is in this folder. Nothing to download.

```bash
cd week9/assignments
python3 selfcheck.py       # toolkits, data, and the two hand-arithmetic files
python3 reglib.py          # self-tests this week's toolkit
```

**Requirements:** Python 3.9+, and:

```bash
pip install pandas numpy matplotlib
pip install scikit-learn    # Tasks B6 and D5 only, as an oracle
```

No `scipy` is needed: `reglib` ships its own normal quantile function so
the QQ plot works without it.

| Path | What it is |
|---|---|
| `vizlib.py` | **Week 3's, unchanged** — palette, `cvd_report()`, `save_fig()` |
| `edalib.py` | **Week 8's, unchanged** — you will want `twin_columns()` in Task A |
| `reglib.py` | **New this week** — and it contains no solver and no metric |
| `data/` | Two real-sized files, three hand files, one GeoJSON |
| `data/DATA_DICTIONARY.md` | What every column means, and its `kind` |

### What is new in `reglib`

Nineteen functions and **zero** of them fit a model. Read the docstrings.

| Function | What it does |
|---|---|
| `design_matrix(df, numeric, categorical, intercept, drop_first)` | Builds `X` and its column names. `drop_first=False` is the default **on purpose** — it will hand you a singular matrix without a word |
| `condition_report(X, names)` | Rank, cond(X), cond(X'X), digits lost, and whether it is safe to invert |
| `dependent_sets(X, names)` | Which columns are an exact linear combination of the others — found via the SVD null space, which a correlation check cannot do |
| `standardise(X)` | Returns `(Xs, mu, sd)`, leaving an intercept column alone. The back-transform is **not** here; Task B5 asks you for it |
| `solver_table(solutions, names)` | Your solvers' coefficients side by side, plus the worst disagreement |
| `agreement_matrix(solutions)` | Pairwise max abs difference between every pair of your solvers |
| `convergence_plot(ax, histories, target)` | Loss against iteration on a log axis, with the known optimum drawn |
| `descent_path_plot(ax, path, cost_fn, ...)` | The walk over the cost surface, for a two-parameter fit |
| `residual_panel(axes, y, yhat)` | The four residual diagnostics. Computes nothing you must report |
| `coef_table(names, beta, se)` | Formats coefficients, adds `t` when you supply standard errors |
| `leverage_report(X, y, yhat)` | Hat-matrix leverage and Cook's distance per row |
| `confusion_plot(ax, tp, fn, fp, tn)` | Draws the 2×2 **you** computed. Note the orientation |
| `roc_plot(ax, fpr, tpr, auc)` | Draws your arrays. Does not sweep, does not integrate |
| `pr_plot(ax, recall, precision, baseline)` | Same, with the prevalence line it is useless without |
| `calibration_plot(ax, p, y, bins)` | Predicted probability against observed frequency |
| `threshold_plot(ax, thresholds, curves, chosen)` | Metrics against threshold, with yours marked |
| `check(label, got, expected)` | One published checkpoint, PASS or FAIL |
| `CheckSet(title)` | Collect checks, `.report()` once per part |
| `has_sklearn()` | Whether the oracle is available |

---

## The case

You are still at the federation's **Federal Ministry of Health**. Week 8's
screening drive is over and the processed file is trusted. Two questions
have come down from the Secretary's office:

- **How much does a patient-year cost, and what drives it?** The Ministry
  is deciding whether to fund more outpatient clinics.
- **Can we tell, at the point of screening, who will be diagnosed?** A
  positive prediction books a confirmatory test that costs PKR 4,000; a
  missed diagnosis costs an estimated PKR 180,000 in later treatment.

The analyst who left last year got there first. The memo they left behind
has five claims on it:

- **"Each extra clinic visit costs the system PKR 1,712. Cutting
  unnecessary visits is the saving."**
- **"The cost model explains 93% of the variance (R² = 0.931). It is ready
  to use."**
- **"We solved it with the normal equations, β = (X′X)⁻¹X′y, so the answer
  is exact."**
- **"Gradient descent would not converge on this data, which suggests the
  data is unsuitable for modelling."**
- **"The screening classifier is 91.8% accurate."**

Every one of those sentences is arithmetically defensible. Every one of
them is wrong, and the fifth is wrong in a way that would pass most code
review. Your five tasks are, in effect, the five refutations.

---

## Before you fit anything

Three rules that apply to all five parts, and that the deduction list
enforces.

**One: the split is published, so everybody's numbers match.** Wherever a
task says train/test, use exactly this, and state it in your script:

```python
SEED = 9
perm   = np.random.default_rng(SEED).permutation(len(df))
n_train = int(0.70 * len(df))
train, test = perm[:n_train], perm[n_train:]
```

That gives **979 / 421** on `clinic_costs.csv` and **1680 / 720** on
`screening_outcomes.csv`. If your counts differ, you have a different
split and none of the published checkpoints will match.

**Two: anything that learns, learns from train only.** A mean, a standard
deviation, a threshold. Standardising on all the rows before you split is
the same leak Week 8 measured, and it is on the deduction list.

**Three: write the cost function down before you write the solver.** Both
of this week's models minimise something, and every line of your solver is
a statement about that one expression:

```
linear     J(β) = (1 / 2n) · Σ (yᵢ − xᵢ′β)²
logistic   J(β) = −(1 / n) · Σ [ yᵢ log pᵢ + (1 − yᵢ) log(1 − pᵢ) ],  pᵢ = σ(xᵢ′β)
```

---

## Task A · The design matrix, before you solve anything  (3 marks)

Nobody is asked to fit anything in this part. The entire task is to look
at `X` first, which is the step the memo skipped.

| | |
|---|---|
| **A1** A design-matrix audit function of your own, and its output on three matrices | 1 |
| **A2** The dummy trap found, explained and fixed | 1 |
| **A3** The component columns found, and a written rule for what may enter `X` | 1 |

### A1 · Audit before you invert

Write `audit_design(X, names)` returning, at minimum: `n`, `p`, rank,
rank deficiency, cond(X), cond(X′X), how many of a float64's ~16 digits
that condition number consumes, any column that is constant, and any
column containing a NaN. `reglib.condition_report()` does this and you may
compare against it, but the function in your submission must be yours.

Run it on three matrices built from `clinic_costs.csv`:

1. the nine `measured` numeric columns, an intercept, and `region` with
   `drop_first=True`;
2. the same, with **all four** region dummies;
3. an intercept and the three `cost_*_pkr` component columns.

| Check | Expected |
|---|---|
| Matrix 1 — shape, rank | **1400 × 13**, rank **13** |
| Matrix 1 — cond(X) | **2.5180 × 10⁶** |
| Matrix 2 — shape, rank | **1400 × 14**, rank **13** — deficient by 1 |
| Matrix 2 — cond(X) | **2.4535 × 10²¹** |
| Matrix 3 — rank | **4** of 4 |
| Matrix 3 — R² of `annual_cost_pkr` on those three columns | **1.0000000000** |

### A2 · The dummy trap

`region` has four levels. Encode all four and keep an intercept and the
four dummy columns add to the intercept column exactly, so `X` loses a
rank. Report the dependent set you found, in the form

```
intercept − region=East − region=North − region=South − region=West = 0
```

Then answer, in writing: **what does `np.linalg.inv(X.T @ X)` do on this
matrix?** Run it. It does not raise. Say what it returns and why nothing
stopped you — and note that `edalib.twin_columns()` from Week 8 will *not*
find this, because each dummy correlates only about −0.33 with the others.
A pairwise check cannot see a four-way dependency. The SVD can.

### A3 · What may enter X

Matrix 3 has an R² of exactly 1.0, because
`cost_outpatient_pkr + cost_inpatient_pkr + cost_pharmacy_pkr` **is**
`annual_cost_pkr`, to the rupee, on all 1,400 rows.

Write the rule your scripts will follow, in three or four sentences,
covering: a column that is part of the target, a column derived from other
columns in `X`, and a column recorded after the target. The data dictionary
marks each with a `kind`. Your rule has to survive a column whose `kind` is
not written down anywhere, which is the normal case.

Also report the scale spread, which Task B will need:

| Check | Expected |
|---|---|
| sd(`income_household_pkr`) | **248,695.00** |
| sd(`bmi`) | **4.6900** |
| ratio, widest to narrowest column | **53,027×** |

---

## Task B · Linear regression, five ways  (4 marks)

| | |
|---|---|
| **B1** The hand derivation on `ols_six.csv`, all checkpoints matched | 1 |
| **B2** Five solvers written, agreeing on a well-conditioned matrix | 1 |
| **B3** The same five on the singular matrix, and what each one did | 1 |
| **B4** Gradient descent: made to fail, then made to work | 1 |

### B1 · By hand first  (`ols_six.csv`)

Six rows, two predictors, and `X′X` comes out **diagonal** — so you can
invert it in your head and check every line of your matrix code before you
point it at 1,400 rows. Do this on paper or in a notebook, showing the
arithmetic, then reproduce it in code.

| Step | Quantity | Expected |
|---|---|---|
| 1 | `X` with intercept | 6 × 3 |
| 2 | **X′X** | **diag(6, 4, 6)** — exactly |
| 3 | **X′y** | **(300, 32, 18)** |
| 4 | (X′X)⁻¹ | **diag(1/6, 1/4, 1/6)** |
| 5 | **β** | **(50, 8, 3)** — exactly |
| 6 | residuals `e` | **(+1, −1, −2, +2, +1, −1)** |
| 7 | Σe, Σx₁e, Σx₂e | **0, 0, 0** — say why all three had to be |
| 8 | SSE / SST / SSR | **12** / **322** / **310** |
| 9 | R² | **310/322 = 155/161 = 0.9627329193** |
| 10 | σ² = SSE/(n−p) | **4**, so σ = **2** |
| 11 | se(β) | **(0.816497, 1.000000, 0.816497)** |
| 12 | t for β₁ | **8.000000** exactly |

Two sentences are required with it:

- `X′X` came out diagonal. Say what that means about `x₁` and `x₂`, and
  confirm that regressing `y` on `x₁` **alone** also gives 8. Then predict
  what will happen on `clinic_costs.csv`, where the predictors are not
  orthogonal.
- se(β₁) is exactly 1. Show where that comes from, given σ = 2 and
  `(X′X)⁻¹₁₁ = 1/4`.

Then repeat the one-predictor case on `ols_five.csv` — the lecture's five
students — and confirm **β = (20, 10)**, **R² = 10/11 = 0.9090909091**,
**RMSE = 4.472136**, **MAE = 4.000000**.

### B2 · Five solvers

Write all five, each as a function taking `(X, y)` and returning `β`:

| # | Route | The one line that matters |
|---|---|---|
| 1 | Normal equations, inverted | `inv(X.T @ X) @ X.T @ y` |
| 2 | Normal equations, solved | `solve(X.T @ X, X.T @ y)` — never forms the inverse |
| 3 | Cholesky | `X'X = LL'`, then two triangular solves |
| 4 | QR | `X = QR`, then solve `Rβ = Q′y` |
| 5 | SVD / pseudo-inverse | `X = USV′`, then `β = V S⁻¹ U′y` |

Run all five on Matrix 1 from Task A. Report `reglib.solver_table()` and
`reglib.agreement_matrix()`, plus a timing for each.

| Check | Expected |
|---|---|
| Worst disagreement between any two solvers | **< 4 × 10⁻⁹** |
| β(`severity_index`) | **+2817.22** |
| β(`visits_year`) | **−591.49** |
| β(`insured`) | **−1353.04** |

The point of this table is that it is boring. Say in one sentence why you
would still prefer QR, given that all five agreed here — and connect it to
the two condition numbers you printed in Task A.

### B3 · The same five, on the singular matrix

Now run them on Matrix 2 — the one with all four dummies. Do not catch the
exception; there is not going to be one.

| Solver | max\|β\| | R² of its own fit |
|---|---|---|
| `inv(X'X)` | **2.130 × 10⁵** | **−111.023525** |
| `solve(X'X)` | **2.105 × 10⁵** | **0.830681** |
| QR | **4.375 × 10¹⁶** | **0.830681** |
| SVD / pinv | **6.606 × 10³** | **0.830681** |

Three things to write down:

1. **Three of the four fit the data identically.** R² = 0.830681 for
   `solve`, QR and pinv, on a matrix that has no unique solution. Explain
   how a model with no unique answer can still have a definite R².
2. **One of them does not even fit.** `inv(X′X)` returns an R² of
   **−111.02** — worse than predicting the mean, on training data it was
   handed. Say what R² < 0 means and why only this route produced it.
3. **Only pinv gives coefficients you could show anyone.** QR's reach
   4 × 10¹⁶. Say what the pseudo-inverse returns when the solution is not
   unique, and why that choice is the defensible one.

Then fix the matrix and say which fix you chose: drop a dummy, drop the
intercept, or use pinv and report that the individual coefficients are not
identified.

### B4 · Gradient descent

Implement batch gradient descent on `J(β) = (1/2n)‖y − Xβ‖²`, returning
`(beta, history, n_iter)`, with a stated stopping rule.

**First, run it on the raw columns of Matrix 1** at each of these learning
rates. Report the verdict, the final `J` and `max|β − β_QR|`:

| η | Verdict | Final J | max\|β − β_QR\| |
|---|---|---|---|
| 1 × 10⁻¹ | **DIVERGED** after 2 steps | 1.67 × 10⁴⁸ | 5.49 × 10¹⁸ |
| 1 × 10⁻⁶ | **DIVERGED** after 3 steps | 2.03 × 10³⁸ | 6.06 × 10¹³ |
| 1 × 10⁻¹² | **stalled** at 20,000 steps | 1.5916 × 10⁸ | 8,374.56 |
| 1 × 10⁻¹⁴ | **stalled** at 20,000 steps | 1.5917 × 10⁸ | 8,374.56 |

The optimum, from QR, is **J = 3,148,538.297439**. Note that the two
stalled runs have not merely failed to converge — `max|β − β_QR| = 8374.56`
is the intercept, meaning β is still essentially **zero**, its starting
value, after twenty thousand steps.

**Then standardise and run it again.**

| Check | Expected |
|---|---|
| Standardised, η = 0.5 — iterations to converge | **617** |
| Final J | **3,148,538.29743937** |
| The exact J from QR | **3,148,538.29743937** |
| max\|β_backtransformed − β_QR\| | **≈ 1.05 × 10⁻¹¹** |

The back-transform is yours to derive. Fitting on standardised columns
gives you `β̃`; the reader wants rupees per visit, not rupees per standard
deviation of visits. Show the algebra for both

```
βⱼ = β̃ⱼ / sdⱼ        and        β₀ = β̃₀ − Σⱼ β̃ⱼ · muⱼ / sdⱼ
```

and then confirm it numerically against your QR answer.

**The sentence that earns the mark:** the memo says gradient descent would
not converge, "which suggests the data is unsuitable for modelling". Say
what was actually unsuitable, in one sentence, and name the Week 8 lesson
it repeats.

Draw **one figure**: `reglib.convergence_plot()` with the raw and
standardised runs on the same log axis and the exact `J` drawn as the
target line.

### B5 · *(within B4's mark)* — the two-parameter picture

Using only `visits_year` and an intercept, draw
`reglib.descent_path_plot()` over the cost surface, with the exact solution
starred. One sentence on what the path's shape tells you that the loss
curve does not.

### B6 · The oracle

Fit `sklearn.linear_model.LinearRegression(fit_intercept=False)` on Matrix 1
and report `max |sklearn − your QR|`. Expected: **≈ 3.8 × 10⁻⁹**.

This is the only linear-model call to `sklearn` permitted in the whole
submission, and its output must appear as a *comparison*, never as a
reported coefficient.

---

## Task C · Is it any good, and the memo's two claims  (4 marks)

| | |
|---|---|
| **C1** Six metrics written from scratch, verified on `ols_five.csv` | 1 |
| **C2** The memo's R² claim refuted, on a train/test split | 1 |
| **C3** The sign flip, measured and drawn | 1 |
| **C4** The residual panel, and what it says about the model | 1 |

### C1 · The metrics

Write, from scratch: `r2`, `adj_r2`, `rmse`, `mae`, `mape` and the residual
standard error. Verify them on `ols_five.csv`, where you already know every
answer from B1, before using them anywhere else.

Write down, in one line each, the thing about R² that Task C2 is going to
exploit, and the reason adjusted R² exists.

### C2 · The memo's R², and the column that should not be there

The memo quotes **R² = 0.931**. Reproduce it: it is the honest nine
columns **plus `cost_outpatient_pkr`**, fitted on the training rows.

| Model | train R² | test R² | adj R² | test RMSE |
|---|---|---|---|---|
| Memo's — with `cost_outpatient_pkr` | **0.930530** | **0.938909** | **0.929594** | **1,547.41** |
| Honest — the nine measured columns | **0.827416** | **0.835934** | **0.825272** | **2,535.87** |

Report also: test MAE **2,018.15**, and sd(`annual_cost_pkr`) =
**6,100.60**, so that the RMSE means something.

The memo's number is real. It is also worthless, and the reason is not
overfitting — note that its *test* R² is **higher** than its train R².
Say in two sentences what `cost_outpatient_pkr` is and why a model
containing it cannot answer the Ministry's question.

**Then show that R² cannot fall.** Add five columns of pure random noise to
the honest matrix, one at a time, and report both R² and adjusted R²:

| Noise columns added | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| R² | 0.830681 | 0.830946 | 0.831137 | 0.831273 | 0.831552 | **0.831618** |
| adjusted R² | 0.829217 | 0.829361 | 0.829430 | 0.829444 | **0.829603** | 0.829546 |

R² rose every single time. Adjusted R² rose four times and then fell. Say
what that means for "our R² went up when we added the new feature".

### C3 · The sign flip — the memo's first claim

| Model | β(`visits_year`) | R² |
|---|---|---|
| `cost ~ visits` | **+1,711.87** | 0.484902 |
| `cost ~ visits + severity` | **−572.65** | 0.803884 |

with β(`severity_index`) = **+2,837.24** and
r(`visits_year`, `severity_index`) = **+0.854553**.

The memo read the first row and recommended cutting visits. Show that the
second row is the one about patients, by **holding severity fixed** two
ways:

**Equal-width bands of one severity point** — all nine negative:

| Severity band | 1–2 | 2–3 | 3–4 | 4–5 | 5–6 | 6–7 | 7–8 | 8–9 | 9–10 |
|---|---|---|---|---|---|---|---|---|---|
| n | 96 | 203 | 251 | 225 | 180 | 150 | 102 | 76 | 102 |
| β(visits) | −406 | −420 | −443 | −745 | −351 | −546 | −256 | −207 | −190 |

**Equal-count deciles** — **10 of 10** negative.

Draw it: a scatter of cost against visits with the pooled line, and the
same scatter coloured by severity band with each band's own line. This is
Week 7's reversal and Week 8's pooled-vs-within correlation, for the third
time, now as a regression coefficient — say so in the caption.

One sentence on what the Ministry should be told, and one on what it would
have cost to act on the memo.

### C4 · The residual panel

Draw `reglib.residual_panel()` for the honest model and report the
coefficient table with standard errors — which you compute as
`se = sqrt(diag(σ² (X′X)⁻¹))`, σ² = SSE/(n−p).

| Column | β | se | t |
|---|---|---|---|
| intercept | 8196.6588 | 612.4957 | 13.3824 |
| `age_years` | 29.5740 | 5.4846 | 5.3922 |
| `bmi` | 99.1211 | 17.4986 | 5.6645 |
| `severity_index` | 2756.1647 | 88.2457 | **31.2329** |
| `chronic_conditions` | 46.6116 | 84.0616 | 0.5545 |
| `visits_year` | −564.3711 | 62.2455 | **−9.0669** |
| `days_inpatient` | 135.6131 | 94.0286 | 1.4423 |
| `distance_km` | 29.7162 | 9.2761 | 3.2035 |
| `insured` | −1323.3634 | 168.6834 | −7.8453 |
| `income_household_pkr` | 0.0005 | 0.0003 | 1.4359 |
| `region=North` | −167.4723 | 220.2046 | −0.7605 |
| `region=South` | 54.7569 | 227.5326 | 0.2407 |
| `region=West` | −165.4670 | 245.8969 | −0.6729 |

*(Fitted on the 979 training rows. Your intercept will differ slightly from
B2's, which was fitted on all 1,400 — say which you are reporting.)*

Name the three columns you would drop and why, and say what `|t| < 1` means
for `chronic_conditions` given that clinical sense says it matters. Do not
report a p-value: this data came from a generator you have not seen, and a
p-value would be a claim about how it arose.

---

## Task D · Logistic regression, built twice  (4 marks)

| | |
|---|---|
| **D1** The hand step on `logit_four.csv`, and the separability demonstration | 1 |
| **D2** Gradient descent, written and made to converge | 1 |
| **D3** Newton–Raphson / IRLS, written, and the two agreeing | 1 |
| **D4** Coefficients read correctly, as odds ratios | 1 |

### D1 · By hand  (`logit_four.csv`)

The lecture's four students. Start at `w = b = 0`, where every `p` is
exactly 0.5 and the arithmetic is exact.

| Step | Quantity | Expected |
|---|---|---|
| 1 | `p` at `w = b = 0` | **(0.5, 0.5, 0.5, 0.5)** |
| 2 | `J` | **0.6931471806** = ln 2 |
| 3 | ∂J/∂b | **0** exactly — say why |
| 4 | ∂J/∂w | **−0.5** exactly |
| 5 | After one step at η = 1 | **w = 0.5, b = 0** |
| 6 | `p` after that step | **(0.622459, 0.731059, 0.817574, 0.880797)** |
| 7 | `J` after that step | **0.6539199902** |

**Then run your solver to convergence and watch it fail to converge.**
These four points are perfectly separable, so the maximum-likelihood
weights do not exist.

| Check | Expected |
|---|---|
| IRLS after 40 iterations — β | ≈ **(−118.29, +47.32)** |
| … log-loss | **2.86 × 10⁻¹¹** |
| … decision boundary `−β₀/β₁` | **2.5000000** |

Report the weights at 10, 100 and 1,000 iterations and show that they keep
growing while the boundary does not move. Two sentences: why separability
makes the MLE non-existent, and why `−β₀/β₁` is nonetheless the quantity
you would report to a reader.

### D2 · Gradient descent on `screening_outcomes.csv`

Features: `age_years`, `bmi`, `glucose_mgdl`, `sbp_mmhg`, `family_history`,
`smoker`, `activity_hrs_week`, and `sex` with `drop_first=True`. Target:
`diagnosis`. Published split: **1680 train / 720 test**.

Run on the **raw** columns first:

| η | Verdict after 30,000 steps | log-loss | max\|β − β_IRLS\| |
|---|---|---|---|
| 1 × 10⁻¹ | stalled | 2.76310211 | 30.75 |
| 1 × 10⁻⁴ | stalled | 0.32231569 | 10.84 |
| 1 × 10⁻⁶ | stalled | 0.33158317 | 10.86 |

Note that η = 0.1 reaches a log-loss of **2.763** — far *worse* than the
0.693 you get from predicting 0.5 for everybody.

Then standardise:

| Check | Expected |
|---|---|
| Standardised, η = 0.5 — steps | **1,055** |
| Final train log-loss | **0.28036271** |
| max\|β_backtransformed − β_IRLS\| | **≈ 4.0 × 10⁻⁸** |

### D3 · Newton–Raphson (IRLS)

Write the second-order solver. One Newton step is

```
β ← β + (X′WX)⁻¹ X′(y − p),        W = diag(pᵢ(1 − pᵢ))
```

or equivalently a weighted least-squares solve against the working
response `z = Xβ + (y − p)/W`. Use a **solve**, never an inverse.

Run it on the **raw, unstandardised** columns.

| Check | Expected |
|---|---|
| Iterations to convergence | **9** |
| Train log-loss | **0.28036271** |
| β(intercept) | **−10.861764** |
| β(`glucose_mgdl`) | **+0.031866** |
| β(`family_history`) | **+0.769996** |
| β(`activity_hrs_week`) | **−0.173354** |

**The comparison that earns the mark:** IRLS converged in **9** iterations
on the raw columns. Gradient descent needed standardising *and* **1,055**
steps to reach the same log-loss to eight decimal places. Explain why
Newton's method did not care about the scale of the columns, in terms of
what `(X′WX)⁻¹` does that a fixed learning rate cannot — and then say what
IRLS costs that gradient descent does not, and when you would still choose
gradient descent.

### D4 · Reading the coefficients

Report every coefficient as an odds ratio with one sentence of plain
English. A coefficient of +0.77 is not "77% more likely".

| Column | β | odds ratio |
|---|---|---|
| `age_years` | +0.036499 | **1.03717** per year |
| `bmi` | +0.069677 | **1.07216** per kg/m² |
| `glucose_mgdl` | +0.031866 | **1.03238** per mg/dL |
| `sbp_mmhg` | +0.014166 | **1.01427** per mmHg |
| `family_history` | +0.769996 | **2.15976** |
| `smoker` | +0.451873 | **1.57125** |
| `activity_hrs_week` | −0.173354 | **0.84084** per hour |
| `sex=M` | +0.238005 | **1.26872** |

Then answer: an odds ratio of 2.16 for family history — what is the
**probability** for a patient whose other covariates put them at p = 0.05,
and at p = 0.40? Show that the same odds ratio moves the two differently.
This is the memo-writer's favourite mistake and it is on the deduction list.

### D5 · The oracle

`LogisticRegression(fit_intercept=False, C=1e12, max_iter=5000, tol=1e-10)`
on the same matrix. Expected `max |sklearn − your IRLS|` ≈ **8.2 × 10⁻⁶**.
Say why `C` has to be set so large for the comparison to be fair.

---

## Task E · The honest number  (3 marks)

| | |
|---|---|
| **E1** Every classification metric written from scratch, and the baseline | 1 |
| **E2** ROC and AUC computed three ways, by hand first | 1 |
| **E3** A threshold chosen from costs, and the leaked column priced | 1 |

### E1 · The metrics, and the model that beats yours

Write from scratch: `confusion`, `accuracy`, `precision`, `recall`,
`specificity`, `f1`. Then evaluate your IRLS model on the **720 test rows**
at the default threshold of 0.50.

| Check | Expected |
|---|---|
| Test prevalence | **0.076389** |
| Accuracy of predicting "clear" for everybody | **0.923611** |
| Confusion at t = 0.50 — TP / FN / FP / TN | **1** / **54** / **5** / **660** |
| Accuracy | **0.918056** |
| Precision | **0.166667** |
| Recall | **0.018182** |
| F1 | **0.032787** |
| Specificity | **0.992481** |

Read that table before you write anything. Your model, fitted properly and
converged to eight decimals, **scores 0.0056 below the do-nothing
baseline** and finds **one** of the 55 diagnosed patients in the test set.

Draw `reglib.confusion_plot()`. State its orientation in the caption, and
note that it is the opposite of `sklearn.metrics.confusion_matrix`.

Write the two sentences the Ministry needs: what the memo's "91.8%
accurate" actually described, and what a do-nothing model scores.

### E2 · ROC and AUC

**First by hand.** Take these ten test patients — five diagnosed, five not
— ranked by your model's predicted probability:

| Patient | y | p |
|---|---|---|
| Q00005 | 0 | 0.600578 |
| Q01578 | 1 | 0.557679 |
| Q00204 | 1 | 0.212158 |
| Q00841 | 1 | 0.123537 |
| Q00444 | 0 | 0.114367 |
| Q00678 | 1 | 0.074773 |
| Q00484 | 0 | 0.061313 |
| Q00250 | 0 | 0.032861 |
| Q00641 | 1 | 0.016037 |
| Q01644 | 0 | 0.004317 |

Count the concordant pairs — positive scored above negative — out of
5 × 5 = 25.

| Check | Expected |
|---|---|
| Concordant pairs | **16 of 25** |
| AUC | **0.64** |

**Then on all 720.** Write the threshold sweep and compute AUC three ways:
by the trapezoid rule over your ROC points, by counting concordant pairs
(the Mann–Whitney form), and finally with `sklearn.metrics.roc_auc_score`
as the oracle.

| Check | Expected |
|---|---|
| Distinct thresholds in the sweep | **721** |
| AUC, trapezoid | **0.73834586** |
| AUC, concordant pairs | **0.73834586** |
| AUC, sklearn | **0.73834586** |

All three to eight decimal places. Say why the trapezoid rule and the
pair-counting rule are the same number, which is not obvious.

Draw the ROC with `reglib.roc_plot()`, the PR curve with `reglib.pr_plot()`
— with the baseline at the prevalence, not 0.5 — and the calibration curve
with `reglib.calibration_plot()`. One sentence on what the calibration plot
says that the ROC cannot.

### E3 · A threshold, and the price of the leak

**The threshold.** Sweep it and report:

| t | TP | FN | FP | TN | precision | recall | F1 | accuracy |
|---|---|---|---|---|---|---|---|---|
| 0.05 | 50 | 5 | 392 | 273 | 0.1131 | **0.9091** | 0.2012 | 0.4486 |
| 0.10 | 37 | 18 | 195 | 470 | 0.1595 | 0.6727 | **0.2578** | 0.7042 |
| 0.15 | 22 | 33 | 115 | 550 | 0.1606 | 0.4000 | 0.2292 | 0.7944 |
| 0.20 | 14 | 41 | 65 | 600 | 0.1772 | 0.2545 | 0.2090 | 0.8528 |
| 0.30 | 8 | 47 | 22 | 643 | 0.2667 | 0.1455 | 0.1882 | 0.9042 |
| 0.50 | 1 | 54 | 5 | 660 | 0.1667 | 0.0182 | 0.0328 | 0.9181 |
| 0.70 | 0 | 55 | 0 | 665 | 0 | 0 | 0 | 0.9236 |
| 0.90 | 0 | 55 | 0 | 665 | 0 | 0 | 0 | 0.9236 |

Best F1 is at **t = 0.10**, F1 = **0.257840**.

Now use the Ministry's numbers rather than F1. A false positive books a
confirmatory test at **PKR 4,000**; a false negative costs an estimated
**PKR 180,000**. Compute total expected cost at each threshold, choose one,
and defend it in two sentences. Mark it on `reglib.threshold_plot()`.

Note what happens at t = 0.70: the model predicts "clear" for all 720 and
scores its **best accuracy of the entire sweep**.

**The leak.** `meds_dispensed` is marked `after` in the data dictionary.
Add it and refit.

| Check | Honest model | With `meds_dispensed` |
|---|---|---|
| Accuracy at t = 0.50 | 0.918056 | **0.966667** |
| F1 | 0.032787 | **0.796610** |
| AUC | 0.738346 | **0.968530** |
| β(`meds_dispensed`) | — | **+6.42007** |
| its odds ratio | — | **614.05** |

An odds ratio of **614** is not a risk factor; it is the same event written
twice. Say how you would have found this column if the data dictionary had
not told you, and what it would have cost to deploy a model that needs a
column recorded after the thing it predicts.

---

## Task F · Bonus  (5 marks, reported separately)

Pick **one**. Marked on depth, not breadth.

1. **Ridge from scratch, and the singular matrix made solvable.**
   Implement `β = (X′X + λI)⁻¹X′y` and run it on Matrix 2 — the rank-
   deficient one. Show that any λ > 0 makes it unique, trace the
   coefficients as λ goes from 1e−8 to 1e6, and explain what the ridge
   solution converges to as λ → 0 and how that relates to pinv's answer.
   Choose λ by a cross-validation loop you wrote.

2. **Your own solver benchmark.** Time all five OLS routes against `n` and
   `p` over a sensible grid, on matrices whose condition number you control.
   Plot accuracy against speed. Find the point where the normal equations
   stop being merely faster and start being wrong, and state it as a
   condition number.

3. **Poisson regression by IRLS.** `visits_year` is a count. Fit it with a
   log link using the same IRLS loop, changing only `W` and the working
   response. Compare against the linear model on the same column and say
   which assumptions you bought back.

4. **Multinomial logistic, from scratch.** Predict `region` from the
   clinical columns with a softmax and cross-entropy, by gradient descent.
   Report the full 4×4 confusion matrix, per-class precision and recall,
   and a macro F1 — and say what a 4-class baseline is.

5. **Bootstrap the sign flip.** Resample `clinic_costs.csv` 2,000 times and
   produce the sampling distribution of β(`visits_year`) in both the simple
   and the multiple model. Show that the two intervals do not overlap and
   say what that does and does not establish.

---

## Setup & hygiene  (2 marks)

| | |
|---|---|
| The submitted folder has the structure below, with the names below; every script runs from a clean checkout with no absolute path from your machine, and the stated seed wherever anything is random | 1 |
| `requirements.txt` naming the libraries and versions you used, and a `README.md` of ten lines: what you ran, in what order, and what it writes. The raw files in `data/` are unmodified | 1 |

---

## What you hand in

One ZIP.

```
README.md                 ten lines: what to run, in what order
requirements.txt          the libraries and versions you used
mylib.py                  YOUR solvers and YOUR metrics, importable, docstringed
test_mylib.py             your checks against every published checkpoint
partA_design.py           + partA_audit.txt, partA_rules.md
partB_linear.py           + partB_solvers.csv, partB_convergence.png,
                            partB_path.png, partB_byhand.md
partC_evaluate.py         + partC_metrics.csv, partC_residuals.png,
                            partC_signflip.png, partC_note.md
partD_logistic.py         + partD_convergence.png, partD_coefficients.csv,
                            partD_byhand.md
partE_honest.py           + partE_confusion.png, partE_roc.png, partE_pr.png,
                            partE_calibration.png, partE_threshold.png,
                            partE_note.md
partF_*                   bonus, optional
```

`mylib.py` is the deliverable the rest of the week hangs on. It must import
cleanly, contain no `sklearn` import, and every function in it must have a
docstring saying what it computes and what it assumes.

Do not re-commit the files in `data/` — they are unchanged, and that is the
point. All data in this folder is synthetic and generated for CDB601220.

---

## Automatic deductions

Everything on Week 8's list still applies. In full, with this week's
additions at the bottom:

- a hand-edited CSV, or a cleaning step done outside the script
- a row dropped with no rule and no count
- an operator code treated as a number
- a mean of percentages passed off as a rate
- a count mapped to colour over an area, or a legend with no denominator
- class breaks not printed, or a rainbow colormap for a quantity
- a truncated bar axis, a second y-axis, or a palette that fails
  `vizlib.cvd_report()`
- `plt.plot()` / `plt.scatter()` instead of `ax` methods
- an export below 300 dpi, or a figure with no source note
- any parameter that changed the picture and was not declared
- a derived column reported as independent evidence, or counted twice
- a column recorded after the outcome used to predict that outcome
- any model score from a pipeline whose scaler, imputer or selector was
  fitted outside the split
- a model accuracy reported with no baseline beside it
- **any coefficient, probability, metric or curve in the submission
  produced by `scikit-learn`, `statsmodels` or `scipy.stats` rather than
  by your own code** — outside the two comparison points in B6 and D5
- **`inv()` used where a `solve()` would do**
- **a design matrix solved without its rank or condition number reported**
- **a categorical encoded into k dummies alongside an intercept**
- **gradient descent reported as converged with no comparison against the
  exact solution, or with no learning rate stated**
- **a coefficient fitted on standardised columns reported in those units,
  without the back-transform**
- **a regression coefficient described with a causal verb** — "causes",
  "saves", "drives", "leads to" — on observational data
- **an odds ratio reported as a probability or a percentage change in risk**
- **a classification metric reported without the class balance beside it**
- **a threshold left at 0.50 with no statement that it was a choice**
- **an ROC curve with no chance diagonal, or a PR curve with no prevalence
  baseline**
- **R² quoted for a logistic model**

---

## Readings

- **James, Witten, Hastie & Tibshirani (2021)**, *An Introduction to
  Statistical Learning*, 2nd ed. Chapter 3 for linear, 4.3 for logistic.
  Free PDF. Chapter 3.2 is the sign flip, done properly.
- **Géron (2022)**, *Hands-On ML*, 3rd ed. Chapter 4 — the only chapter
  that writes the solvers out before calling them.
- **Trefethen & Bau (1997)**, *Numerical Linear Algebra*, Lectures 11 and
  18–19 — why QR and not the normal equations. Short, and the source of
  the "squares the condition number" argument you are asked to make in B2.
- **Wilke (2019)**, *Fundamentals of Data Visualization*, ch. 14 and 16 —
  plotting a fit and showing uncertainty honestly. Free online.
- `scikit-learn` user guide 1.1 (linear models) and 3.3 (metrics) — read
  these for the definitions, not for the code.

---

## One sentence to leave with

A library will fit anything you hand it, converge on nothing, invert a
singular matrix without comment and report a score that belongs to the base
rate — so the only part of a model you can actually vouch for is the part
you understand well enough to have written yourself.
