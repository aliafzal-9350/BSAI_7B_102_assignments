# Task C · Is the cost model any good?

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · Written by `partC_evaluate.py` · Metrics: [partC_metrics.csv](partC_metrics.csv)

## C1 · Two lines about R²

- **R² can't fall when a column is added** to a fit on the same rows, however useless the column, and it never asks whether the column could be known in time.
- **Adjusted R² exists to charge for columns**: a new one has to explain more than luck would.

## C2 · "R² = 0.931, ready to use"

| Model | Train R² | Test R² | Adjusted R² | Test RMSE, PKR | Test MAE, PKR | Test MAPE |
|---|---|---|---|---|---|---|
| Mean cost for everyone | 0.000000 | −0.000093 | 0.000000 | 6,260.93 | 5,072.58 | 25.3% |
| The memo's, with `cost_outpatient_pkr` | 0.930530 | 0.938909 | 0.929594 | 1,547.41 | 1,226.59 | 5.6% |
| **Honest, nine measured columns** | 0.827416 | 0.835934 | 0.825272 | 2,535.87 | 2,018.15 | 9.9% |

Fitted on 979 patients, tested on 421. The standard deviation of cost is 6,100.60 PKR, and quoting the mean to everyone
misses by 6,261 (RMSE), so the honest model removes 59% of that.

**The memo's number is real, and worthless.** `cost_outpatient_pkr` is part of the total cost, so the model has been handed a piece of the answer. The Ministry wants to
know what goes with cost before the year is over, and at that point this column is as unknown as the total. It isn't overfitting either: the test R² is *higher* than the
train R², because the piece is there in the test rows too. **A train/test split can't catch this. Only asking what the column is can.**

**Five columns of pure noise**, added one at a time (all 1,400 rows):

| Noise columns | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| R² | 0.830681 | 0.830946 | 0.831137 | 0.831273 | 0.831552 | 0.831618 |
| Adjusted R² | 0.829217 | 0.829361 | 0.829430 | 0.829444 | 0.829603 | 0.829546 |

R² rose every time, so "our R² went up when we added the feature" is true of random numbers too and is no evidence for the feature. Adjusted R² fell only at the fifth. That
makes it a weak guard: over 200 other random draws, a column of noise still raised it 33% of the time. A held-out test is the better question. (The brief doesn't state the seed for this
table. I searched for one and 1234 reproduces all twelve numbers.)

## C3 · "Each extra visit costs the system PKR 1,712"

| Model | Visits | Severity | R² |
|---|---|---|---|
| cost ~ visits | **+1,711.87** | not in the model | 0.484902 |
| cost ~ visits + severity | **−572.65** | +2,837.24 | 0.803884 |

Both are correct arithmetic. The first compares any two patients. The second compares two patients **of the same severity**. Sicker patients visit more (r = +0.854553) and cost more, so
when severity is left out, visits gets the credit for it. Holding severity fixed directly, without a model:

| Severity | 0–1 | 1–2 | 2–3 | 3–4 | 4–5 | 5–6 | 6–7 | 7–8 | 8–9 | 9–10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Patients | 15 | 96 | 203 | 251 | 225 | 180 | 150 | 102 | 76 | 102 |
| Slope on visits | −566 | −406 | −420 | −443 | −745 | −351 | −546 | −256 | −207 | −190 |

All ten are negative. (The brief lists nine; the 0–1 band has only 15 patients.) In ten equal-count groups, 10 of 10 are negative.
Figure: [partC_signflip.png](partC_signflip.png). It is Week 7's reversal and Week 8's pooled-against-within correlation again, this time as a coefficient.

- **What to tell the Ministry:** among equally sick patients, those with one more visit had a yearly cost about PKR 573 *lower*, so this data gives no support for cutting visits.
- **What acting on the memo would have cost:** it budgets for PKR 1,712 back per visit cut, or 2.4 million if each of these 1,400 patients lost one. If the within-severity
  figure held instead, the bill would *rise* by 0.8 million, a 3.2 million mistake. That "if" matters. Nobody was assigned their visits, so neither slope says what a cut would do. A trial would.

## C4 · Coefficients and residuals

Fitted on the 979 training rows. The intercept in Task B, 8,374.56, is from all 1,400.

| Column | β | se | t |
|---|---|---|---|
| `intercept` | 8,196.6588 | 612.4957 | 13.38 |
| `age_years` | 29.5740 | 5.4846 | 5.39 |
| `bmi` | 99.1211 | 17.4986 | 5.66 |
| `severity_index` | 2,756.1647 | 88.2457 | 31.23 |
| `chronic_conditions` | 46.6116 | 84.0616 | 0.55 |
| `visits_year` | −564.3711 | 62.2455 | −9.07 |
| `days_inpatient` | 135.6131 | 94.0286 | 1.44 |
| `distance_km` | 29.7162 | 9.2761 | 3.20 |
| `insured` | −1,323.3634 | 168.6834 | −7.85 |
| `income_household_pkr` | 0.0005 | 0.0003 | 1.44 |
| `region=North` | −167.4723 | 220.2046 | −0.76 |
| `region=South` | 54.7569 | 227.5326 | 0.24 |
| `region=West` | −165.4670 | 245.8969 | −0.67 |

**The three I would drop are the three region columns, together.** They have small t values (0.24 to 0.76), and a region can't be dropped on its own, because that would quietly change what the
others are compared with. Without them adjusted R² goes from 0.825272 to 0.825543, and test RMSE from 2,536 to 2,542. The choice rests on the training-row t values, not on the test score.

**|t| < 1 for `chronic_conditions` doesn't say that chronic illness doesn't matter.** It says this fit can't tell its coefficient from zero: 47 with a standard error of 84 allows anything from
about −120 to +215. It correlates with severity at 0.56, and once severity is in the model there is little left for it to add. "No effect" and "no effect beyond severity, as far as 979 patients can show"
are different sentences. I'd keep it, because a clinician would ask where it went.

I report no p-value. It would be a claim about how the data arose, and I haven't seen the generator.

**The residual panel** ([partC_residuals.png](partC_residuals.png)) shows no curve, no funnel and no long tail. The spread is 2,336 to 2,685 PKR in every fifth of the fitted range. So the straight line and
the standard errors are reasonable here. **It says nothing about C2 or C3.** The memo's models could pass the same check, because residuals can't show that a column shouldn't be there or that one is missing.
