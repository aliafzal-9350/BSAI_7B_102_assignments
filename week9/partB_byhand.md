# Task B1 · Two regressions by hand

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · Data: `data/ols_six.csv`, `data/ols_five.csv`

`partB_linear.py` repeats every number here in code and checks it.

## Six units, two predictors

| Unit | 1 | x₁ (staff) | x₂ (shifts) | y |
|---|---|---|---|---|
| U1 | 1 | −1 | −1 | 40 |
| U2 | 1 | −1 | +1 | 44 |
| U3 | 1 | 0 | −1 | 45 |
| U4 | 1 | 0 | +1 | 55 |
| U5 | 1 | +1 | −1 | 56 |
| U6 | 1 | +1 | +1 | 60 |

**1.** X is 6 × 3: a column of ones, x₁ and x₂.

**2. X′X.** Each entry is the dot product of two columns.

- 1·1 = 6
- x₁·x₁ = 1 + 1 + 0 + 0 + 1 + 1 = 4
- x₂·x₂ = 1 × 6 = 6
- 1·x₁ = −1 − 1 + 0 + 0 + 1 + 1 = 0
- 1·x₂ = −1 + 1 − 1 + 1 − 1 + 1 = 0
- x₁·x₂ = 1 − 1 + 0 + 0 − 1 + 1 = 0

So **X′X = diag(6, 4, 6)**.

**3. X′y.**

- 1·y = 40 + 44 + 45 + 55 + 56 + 60 = **300**
- x₁·y = −40 − 44 + 56 + 60 = **32**
- x₂·y = −40 + 44 − 45 + 55 − 56 + 60 = **18**

**4.** A diagonal matrix is inverted entry by entry: **(X′X)⁻¹ = diag(1/6, 1/4, 1/6)**.

**5. β** = (300/6, 32/4, 18/6) = **(50, 8, 3)**.

**6. Residuals.** ŷ = 50 + 8x₁ + 3x₂:

| Unit | ŷ | e = y − ŷ | e² |
|---|---|---|---|
| U1 | 50 − 8 − 3 = 39 | **+1** | 1 |
| U2 | 50 − 8 + 3 = 45 | **−1** | 1 |
| U3 | 50 + 0 − 3 = 47 | **−2** | 4 |
| U4 | 50 + 0 + 3 = 53 | **+2** | 4 |
| U5 | 50 + 8 − 3 = 55 | **+1** | 1 |
| U6 | 50 + 8 + 3 = 61 | **−1** | 1 |

**7. Three sums that must be zero.**

- Σe = 1 − 1 − 2 + 2 + 1 − 1 = **0**
- Σx₁e = −1 + 1 + 0 + 0 + 1 − 1 = **0**
- Σx₂e = −1 − 1 + 2 + 2 − 1 − 1 = **0**

They had to be. β was chosen by setting the slope of the cost to zero, and that condition *is* X′(y − Xβ) = 0. If one of these sums weren't
zero, moving that coefficient a little would lower the error, so β wouldn't be the minimum.

**8. Sums of squares.** SSE = 1 + 1 + 4 + 4 + 1 + 1 = **12**. The mean of y is 50, so SST = 100 + 36 + 25 + 25 + 36 + 100 = **322**.
SSR = 322 − 12 = **310**. (Check: ŷ − 50 is −11, −5, −3, 3, 5, 11, and 121 + 25 + 9 + 9 + 25 + 121 = 310.)

**9. R²** = 310 / 322 = 155 / 161 = **0.9627329193**.

**10. σ²** = SSE / (n − p) = 12 / (6 − 3) = **4**, so σ = **2**.

**11. Standard errors**, σ × √(diagonal of (X′X)⁻¹): 2√(1/6) = **0.816497**, 2√(1/4) = **1**, 2√(1/6) = **0.816497**.

**12. t for β₁** = 8 / 1 = **8**.

### The two sentences

- **X′X is diagonal because x₁ and x₂ are orthogonal: knowing one tells you nothing about the other.** So x₁ alone gives the same slope,
  32 / 4 = **8**, since leaving x₂ out leaves nothing for x₁ to stand in for. On `clinic_costs.csv` I expect the opposite. Sicker patients visit
  more, so visits will carry part of severity's share when severity is left out, and the coefficient will move when it comes in. (Task C: it
  changes sign.)
- **se(β₁) = σ × √((X′X)⁻¹₁₁) = 2 × √(1/4) = 2 × 1/2 = 1.** The 1/4 is one over Σx₁², so a predictor that is spread more widely gets a smaller
  standard error.

## Five students, one predictor

Hours 1 to 5, scores 25, 45, 50, 65, 65. The means are 3 and 250 / 5 = 50.

- Deviations in x: −2, −1, 0, 1, 2, so Sxx = 4 + 1 + 0 + 1 + 4 = **10**.
- Deviations in y: −25, −5, 0, 15, 15, so Sxy = 50 + 5 + 0 + 15 + 30 = **100**.
- β₁ = 100 / 10 = **10** and β₀ = 50 − 10 × 3 = **20**.
- Fitted 30, 40, 50, 60, 70, so residuals **−5, +5, 0, +5, −5** and SSE = 25 + 25 + 0 + 25 + 25 = **100**.
- SST = 625 + 25 + 0 + 225 + 225 = **1100**, so R² = 1 − 100 / 1100 = 10 / 11 = **0.9090909091**.
- RMSE = √(100 / 5) = √20 = **4.472136**. MAE = (5 + 5 + 0 + 5 + 5) / 5 = **4**.
