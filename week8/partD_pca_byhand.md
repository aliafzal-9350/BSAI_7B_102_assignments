# Task D1 · PCA on five patients, by hand

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · Data: `data/pca_five.csv`

`partD_pca.py` repeats every step with `edalib.pca_fit()` and with `sklearn`, and stops if any of the three disagree.

## Steps 1–2 · Centre, then scale

| Patient | BMI | SBP | BMI − 28 | SBP − 126 | z(BMI) | z(SBP) |
|---|---|---|---|---|---|---|
| PH-00001 | 24 | 118 | −4 | −8 | −1.26491 | −1.26491 |
| PH-00002 | 26 | 126 | −2 | 0 | −0.63246 | 0 |
| PH-00003 | 28 | 122 | 0 | −4 | 0 | −0.63246 |
| PH-00004 | 30 | 130 | +2 | +4 | +0.63246 | +0.63246 |
| PH-00005 | 32 | 134 | +4 | +8 | +1.26491 | +1.26491 |

- Means: (24 + 26 + 28 + 30 + 32) / 5 = 140 / 5 = **28**, and (118 + 126 + 122 + 130 + 134) / 5 = 630 / 5 = **126**.
- BMI: squares 16 + 4 + 0 + 4 + 16 = 40, variance 40 / 4 = 10, sd = √10 = **3.162278**.
- SBP: squares 64 + 0 + 16 + 16 + 64 = 160, variance 160 / 4 = 40, sd = √40 = **6.324555**.
- Then divide: −4 / 3.162278 = −1.26491, −8 / 6.324555 = −1.26491, and so on.

## Step 3 · The covariance matrix

Each standardised column has variance 1, so the diagonal is 1. Off the diagonal, multiply the two deviations in each row:

(−4)(−8) + (−2)(0) + (0)(−4) + (2)(4) + (4)(8) = 32 + 0 + 0 + 8 + 32 = 72

72 / (4 × √10 × √40) = 72 / (4 × 20) = **0.9**, exactly, because √10 × √40 = √400 = 20.

**S = [[1, 0.9], [0.9, 1]]**

## Steps 4–6 · The eigenvalues

det(S − λI) = (1 − λ)² − 0.9² = 0, so 1 − λ = ±0.9, so **λ₁ = 1.9** and **λ₂ = 0.1**.

## Step 7 · The eigenvectors

- λ₁ = 1.9: (1 − 1.9)a + 0.9b = 0, so a = b. Scaled to length 1: **w₁ = (0.707107, 0.707107)**.
- λ₂ = 0.1: (1 − 0.1)a + 0.9b = 0, so b = −a. Scaled to length 1: **w₂ = (−0.707107, 0.707107)**.

Either vector could be multiplied by −1 and still be right.

## Step 8 · Are they perpendicular?

w₁ · w₂ = −0.5 + 0.5 = **0**. It had to be. S is symmetric, so w₁ᵀSw₂ can be worked out from either side: it equals
λ₂(w₁ · w₂) and also λ₁(w₁ · w₂). The two λ are different, so w₁ · w₂ must be 0.

## Step 9 · The scores

PC1 = (z(BMI) + z(SBP)) / √2 and PC2 = (z(SBP) − z(BMI)) / √2.

| Patient | Sum | PC1 | Difference | PC2 |
|---|---|---|---|---|
| PH-00001 | −2.52982 | **−1.78885** | 0 | **0** |
| PH-00002 | −0.63246 | **−0.44721** | +0.63246 | **+0.44721** |
| PH-00003 | −0.63246 | **−0.44721** | −0.63246 | **−0.44721** |
| PH-00004 | +1.26491 | **+0.89443** | 0 | **0** |
| PH-00005 | +2.52982 | **+1.78885** | 0 | **0** |

## Step 10 · The share of variance

1.9 / 2 = **0.95** and 0.1 / 2 = **0.05**.

**Check.** The scores already average 0. PC1: (3.2 + 0.2 + 0.2 + 0.8 + 3.2) / 4 = 7.6 / 4 = **1.9**.
PC2: (0.2 + 0.2) / 4 = **0.1**. The variance of the scores is the eigenvalue, so the arithmetic closes.

## The two sentences

- **λ₁ + λ₂ = 2 because there are two columns and each was scaled to variance 1.** PCA rotates the axes. It moves
  variance from one axis to another but never creates or loses any.
- **The covariance matrix equals the correlation matrix exactly when every column has sd 1**, which is what step 2 did.
  Had I skipped it, S would be [[10, 18], [18, 40]], with λ = 48.43 and 1.57, and w₁ = (0.42, 0.91). PC1 would claim 96.9%
  and lean towards blood pressure, only because mmHg are bigger numbers than BMI points. That is the memo's mistake in
  miniature.
