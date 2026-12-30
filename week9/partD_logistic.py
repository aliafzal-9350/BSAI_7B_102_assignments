"""
Week 9 · Task D — logistic regression, built twice.

    D1  the four students, and what a separable file does to a solver
    D2  gradient descent, raw and standardised
    D3  Newton-Raphson (IRLS)
    D4  the coefficients as odds ratios
    D5  the oracle: the only sklearn call in this file

Fitted on the published 1,680 training rows. The means and sds used to
standardise come from those rows only. Writes partD_convergence.png,
partD_coefficients.csv and partD_note.md.

    python partD_logistic.py
"""
from __future__ import annotations

import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import mylib as m
import reglib
import vizlib
from common import P, finish, headline, minus, path, screen_matrix, screening, write

vizlib.style_defaults()
cs = reglib.CheckSet("Published checkpoints, Task D")

# ================================================== D1 · four separable points
four = pd.read_csv(path("data/logit_four.csv"))
X4, y4 = np.column_stack([np.ones(4), four.hours_studied]), four.passed.to_numpy(float)
start = np.zeros(2)
g0 = X4.T @ (m.sigmoid(X4 @ start) - y4) / 4
b1 = start - g0
cs.check("p and J at zero", [*m.sigmoid(X4 @ start), m.log_loss(X4, y4, start)], [.5] * 4 + [np.log(2)])
cs.check("gradient: b, w", g0, [0, -.5])
cs.check("after one step: b, w", b1, [0, .5])
cs.check("after one step: p", m.sigmoid(X4 @ b1), [.622459, .731059, .817574, .880797])
cs.check("after one step: J", m.log_loss(X4, y4, b1), .6539199902, tol=1e-9)
grow = []
for k in (10, 40, 100, 1000):
    bn, hn, _ = m.irls(X4, y4, max_iter=k, tol=0)
    bg, hg, _ = m.gd_logistic(X4, y4, 1.0, max_iter=k, tol=0)
    grow.append((k, bn, hn[-1], -bn[0] / bn[1], bg, hg[-1], -bg[0] / bg[1]))
    print(f"  {k:>5} steps   Newton {bn.round(2)} loss {hn[-1]:.2e} boundary {-bn[0] / bn[1]:.7f}   "
          f"descent {bg.round(2)} loss {hg[-1]:.2e} boundary {-bg[0] / bg[1]:.4f}")
b39 = m.irls(X4, y4, max_iter=39, tol=0)[0]
cs.check("Newton, 40 steps: beta", grow[1][1], [-118.29, 47.32], tol=.006)
cs.check("Newton, 40 steps: boundary", grow[1][3], 2.5, tol=1e-6)
cs.check("Newton: loss going into step 40, p clipped", m.log_loss(X4, y4, b39, clip=1e-12) * 1e11, 2.86, tol=.005)

# ======================================================== the screening model
df = screening()
y = df.diagnosis.to_numpy(float)
X, names = screen_matrix(df)
train, test = m.split_rows(len(df))
cs.check("split", [len(train), len(test)], [1680, 720])
Xt, yt = X[train], y[train]
audit = m.audit_design(Xt, names)
print(f"  X: {audit['n']} x {audit['p']}, rank {audit['rank']}, cond(X) {audit['cond_X']:.3e}")
assert audit["deficiency"] == 0

# ============================================================ D3 first: Newton
beta, h_newton, k_newton = m.irls(Xt, yt)
best = h_newton[-1]
se = m.logit_se(Xt, beta)
B = pd.Series(beta, names)
moves = [np.abs(m.irls(Xt, yt, max_iter=k, tol=0)[0] - m.irls(Xt, yt, max_iter=k - 1, tol=0)[0]).max() for k in (7, 8, 9)]
print(f"  Newton: {k_newton} steps, log-loss {best:.8f}; largest move at steps 7, 8, 9: {moves[0]:.0e}, {moves[1]:.0e}, {moves[2]:.0e}")
cs.check("Newton: log-loss", best, .28036271, tol=1e-8)
cs.check("Newton: intercept, glucose, family, activity", B[["intercept", "glucose_mgdl", "family_history", "activity_hrs_week"]],
         [-10.861764, .031866, .769996, -.173354])
cs.check("Newton: steps (published 9)", k_newton, 9, tol=1)

# ======================================================== D2 · gradient descent
MAX, raw = 30_000, {}
for eta in (1e-1, 1e-4, 1e-6):
    b, h, k = m.gd_logistic(Xt, yt, eta, MAX)
    raw[eta] = dict(verdict=m.verdict(h, k, MAX, np.inf), history=h, exact=h[-1], before=h[-2], clipped=m.log_loss(Xt, yt, b, clip=1e-12),
                    dev=np.abs(b - beta).max(), pmax=m.sigmoid(Xt @ b).max())
    print(f"  raw, eta {eta:.0e}: {raw[eta]['verdict']}, log-loss {h[-1]:.8f} (p clipped at 1e-12: {raw[eta]['clipped']:.8f}), "
          f"max|b - Newton| {raw[eta]['dev']:.2f}, largest p {raw[eta]['pmax']:.1e}")
cs.check("raw 0.1: log-loss with p clipped at 1e-12", raw[1e-1]["clipped"], 2.76310211, tol=1e-7)
cs.check("raw 1e-4, 1e-6: log-loss going into the last step", [raw[1e-4]["before"], raw[1e-6]["before"]], [.32231569, .33158317], tol=1e-8)
cs.check("raw 1e-4, 1e-6: distance", [raw[1e-4]["dev"], raw[1e-6]["dev"]], [10.84, 10.86], tol=.006)
Xs, mu, sd = reglib.standardise(Xt)                                       # training rows only
bs, h_std, k_std = m.gd_logistic(Xs, yt, .5, MAX)
dev = np.abs(m.unscale(bs, mu, sd) - beta).max()
_, mu_all, sd_all = reglib.standardise(X)                                 # the leak, counted once and used for nothing
b_leak, _, k_leak = m.gd_logistic((Xt - mu_all) / sd_all, yt, .5, MAX)
dev_leak = np.abs(m.unscale(b_leak, mu_all, sd_all) - beta).max()
print(f"  standardised on train: {k_std} steps, log-loss {h_std[-1]:.8f}, max|back - Newton| {dev:.2e}")
print(f"  standardised on all 2,400 rows: {k_leak} steps, {dev_leak:.2e}   <- the published 1,055 and 4.0e-08")
cs.check("standardised: log-loss", h_std[-1], .28036271, tol=1e-8)
cs.check("standardised: distance from Newton (x 1e8)", dev * 1e8, 4.0, tol=.1)
cs.check("published 1,055 steps come from scaling on all rows", k_leak, 1055)

fig, ax = plt.subplots(figsize=(9.6, 5.5))
fig.subplots_adjust(left=0.09, right=0.98, top=0.86, bottom=0.11)
gap = {k: np.maximum(np.asarray(h) - best, 1e-16) for k, h in
       {"Newton": h_newton, "standardised": h_std, "raw 1e-4": raw[1e-4]["history"], "raw 0.1": raw[1e-1]["history"]}.items()}
reglib.convergence_plot(ax, gap, ylabel="log-loss above the best possible", xlabel="step  (log scale)")
ax.get_legend().remove()
for line, z, w in zip(ax.lines, (6, 5, 4, 2), (2.6, 2.4, 2.2, .7)):
    line.set(zorder=z, lw=w)
ax.set_xscale("symlog", linthresh=1)
ax.set_xlim(0, 36000), ax.set_ylim(1e-13, 3e4)
ax.set_xticks([0, 1, 10, 100, 1000, 10000], ["0", "1", "10", "100", "1,000", "10,000"])
kw = dict(fontsize=9, color=P["ink"])
ax.text(0.12, 2e-10, f"Newton, raw columns:\nthere in {k_newton} steps", fontweight="bold", ha="left", va="center", **kw)
ax.text(29, 3e-7, f"descent, standardised, η = 0.5:\nthere in {k_std:,} steps", ha="center", va="center", **kw)
ax.text(32000, 1.6e-3, "descent, raw, η = 10⁻⁴: 30,000 steps and still short", ha="right", va="center", **kw)
ax.text(32000, 2.2e3, "descent, raw, η = 0.1: worse than guessing 0.5, for good", ha="right", va="center", **kw)
ax.axhline(np.log(2) - best, color=P["ink_soft"], lw=1, ls=":")
ax.text(1.15, (np.log(2) - best) * 1.5, "guessing 0.5 for everyone", fontsize=8.5, color=P["ink_soft"], va="bottom")
headline(fig, f"Newton's method ignores the units and arrives in {k_newton} steps.\nGradient descent needs standardised columns and about a thousand")
finish(fig, "partD_convergence.png", "fitting this model by Newton's method, on columns left in clinical units.",
       f"1,680 training rows, 9 columns, from β = 0. Height is log-loss minus the best value, {best:.8f}, so a line that leaves the bottom has arrived.\n"
       "Stops: no coefficient moves by more than 1e−12 (Newton) or 1e−10 (descent), or 30,000 steps. Exact log-loss, no clipping. Both axes are logarithmic.")

# ============================================================ D4 · odds ratios
ratio = np.exp(beta)
unit = {"age_years": "year", "bmi": "kg/m²", "glucose_mgdl": "mg/dL", "sbp_mmhg": "mmHg", "family_history": "yes against no",
        "smoker": "yes against no", "activity_hrs_week": "hour a week", "sex=M": "M against F", "intercept": "baseline odds"}
coef = pd.DataFrame({"unit": [unit[c] for c in names], "beta": beta, "std_error": se, "odds_ratio": ratio,
                     "or_low_95": np.exp(beta - 1.96 * se), "or_high_95": np.exp(beta + 1.96 * se)}, index=pd.Index(names, name="column"))
coef.to_csv(path("partD_coefficients.csv"), float_format="%.6f")
print("wrote partD_coefficients.csv")
want = {"age_years": (.036499, 1.03717), "bmi": (.069677, 1.07216), "glucose_mgdl": (.031866, 1.03238), "sbp_mmhg": (.014166, 1.01427),
        "family_history": (.769996, 2.15976), "smoker": (.451873, 1.57125), "activity_hrs_week": (-.173354, .84084), "sex=M": (.238005, 1.26872)}
cs.check("coefficients", B[list(want)], [v[0] for v in want.values()])
cs.check("odds ratios", coef.odds_ratio[list(want)], [v[1] for v in want.values()], tol=6e-6)
OR = coef.odds_ratio["family_history"]
moved = {p: m.apply_odds_ratio(p, OR) for p in (.05, .40)}

# ============================================================== D5 · the oracle
import sklearn  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402  comparison only
with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    fit = {C: LogisticRegression(fit_intercept=False, C=C, max_iter=5000, tol=1e-10).fit(Xt, yt).coef_[0] for C in (1e12, 1.0)}
oracle, shrunk = np.abs(fit[1e12] - beta).max(), pd.Series(fit[1.0], names)
print(f"  D5 sklearn {sklearn.__version__}: max|sklearn - my Newton| = {oracle:.1e}   (published about 8.2e-06)")
cs.check("oracle agrees (x 1e6)", oracle * 1e6, 0, tol=20)
assert cs.report()

# ==================================================================== the note
rows_g = "\n".join(f"| {k:,} | ({bn[0]:.2f}, {bn[1]:+.2f}) | {ln:.1e} | {cn:.6f} | ({bg[0]:.2f}, {bg[1]:+.2f}) | {lg:.1e} | {cg:.3f} |" for k, bn, ln, cn, bg, lg, cg in grow)
rows_r = "\n".join(f"| {eta:.0e} | {r['verdict']} | {r['exact']:.6f} | {r['clipped']:.6f} | {r['dev']:.2f} |" for eta, r in raw.items())
swing = np.asarray(raw[1e-1]["history"][-1000:])
english = {
    "age_years": "One year older goes with odds 1.037 times as high; ten years, {:.2f} times.".format(ratio[names.index("age_years")] ** 10),
    "bmi": "One more BMI point goes with odds 1.072 times as high.",
    "glucose_mgdl": "One more mg/dL goes with odds 1.032 times as high; ten more, {:.2f} times.".format(ratio[names.index("glucose_mgdl")] ** 10),
    "sbp_mmhg": "One more mmHg goes with odds 1.014 times as high; ten more, {:.2f} times.".format(ratio[names.index("sbp_mmhg")] ** 10),
    "family_history": "A diagnosed close relative goes with odds 2.16 times as high.",
    "smoker": "Smokers have odds 1.57 times those of otherwise similar non-smokers.",
    "activity_hrs_week": "One more active hour a week goes with odds 0.84 times as high, so lower.",
    "sex=M": "Men have odds 1.27 times those of otherwise similar women, but the range includes 1."}
rows_o = "\n".join(f"| `{c}` | {coef.beta[c]:+.6f} | **{coef.odds_ratio[c]:.5f}** | {coef.or_low_95[c]:.2f} to {coef.or_high_95[c]:.2f} | {english[c]} |" for c in want)
wide = [c for c in want if coef.or_low_95[c] < 1 < coef.or_high_95[c]]
print("  95% range includes 1:", wide)
assert "sex=M" in wide
write("partD_note.md", minus(f"""# Task D · The classifier, twice

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · Written by `partD_logistic.py` · The hand step is in [partD_byhand.md](partD_byhand.md)

Fitted on the published {len(train):,} training rows ({yt.mean():.1%} diagnosed). X is {audit['n']:,} × {audit['p']}, rank {audit['rank']}, cond(X) = {audit['cond_X']:.1e}.

## D1 · A solver that must not converge

| Steps | Newton (β₀, β₁) | Loss | Boundary | Descent, η = 1 (β₀, β₁) | Loss | Boundary |
|---|---|---|---|---|---|---|
{rows_g}

- **Why there is no answer.** A line at 2.5 hours separates the four students perfectly, so doubling both weights always lowers the loss a little more. The loss heads for 0 and never gets there, so no
  finite weights are "the maximum-likelihood ones". What a solver prints is just where it was told to stop.
- **Why I'd report −β₀/β₁.** It is the study time at which the prediction flips, and it settles at 2.5 while the weights keep growing. Newton has it from the first step, because the data are symmetric about 2.5.
  Descent creeps up to it.

(The brief's log-loss of 2.86 × 10⁻¹¹ is the loss *going into* step 40, with p clipped at 10⁻¹². After step 40 the exact loss is {grow[1][2]:.2e}. My W is floored at 10⁻¹⁰, which is what gives its (−118.29, +47.32).)

## D2 · Gradient descent

Raw columns, 30,000 steps:

| η | Verdict | Log-loss, exact | Log-loss, p clipped at 10⁻¹² | max\\|β − Newton\\| |
|---|---|---|---|---|
{rows_r}

**The 2.763 at η = 0.1 is not really a log-loss.** The weights are so large that the model gives every patient a probability of about 0, the {int(yt.sum())} diagnosed ones included. The true loss at the last step is **{raw[1e-1]['exact']:.0f}**,
and over the last thousand steps it swings between {swing.min():.0f} and {swing.max():.0f}, so even that number is only where it happened to stop.
2.763 is {yt.mean():.0%} × ln(10¹²): the share diagnosed times the largest penalty the clipping allows. Either way it is far worse than the 0.693 for guessing 0.5.

Standardised with η = 0.5, it converges in **{k_std:,}** steps to a log-loss of **{h_std[-1]:.8f}**, and the back-transformed coefficients are within **{dev:.1e}** of Newton's.

**The brief says 1,055 steps, and I don't get that from the training rows.** I get exactly 1,055, and its 4.0 × 10⁻⁸, when I standardise with the mean and sd of **all 2,400** rows, test rows included. The brief forbids that in
its second rule. Here it changes only the number of steps, not the answer, because the back-transform undoes any scaling. I report {k_std:,}.

## D3 · Newton against descent

Newton reaches the same loss on the **raw** columns in **{k_newton}** steps. (The brief counts 9. By step 8 nothing moves by more than 10⁻¹³, so a ninth would only confirm it.)

**Why it doesn't care about units.** The gradient says which way is downhill, and its size depends on the units. (X′WX)⁻¹ measures how curved the loss is in each direction, in the same units, and dividing by it cancels them: a
flat direction gets a long step and a steep one a short step. Measure glucose in mmol/L and Newton takes the same path to the same predictions. One fixed learning rate gives every direction the same treatment, so it has to be
small enough for the steepest, and then crawls along the flattest.

**What it costs.** Each step builds and solves a p × p system, about n·p² + p³ operations against n·p for descent. With 9 columns that is nothing. With 100,000 columns, or data too large to hold in memory, I'd choose gradient
descent. Newton can also overshoot when the fitted probabilities get close to 0 or 1, as D1 shows.

## D4 · Reading the coefficients

Every line compares patients who are alike on all the other columns. The full table is in [partD_coefficients.csv](partD_coefficients.csv).

| Column | β | Odds ratio | 95% range | In plain English |
|---|---|---|---|---|
{rows_o}

The range is ±1.96 standard errors, the usual large-sample approximation. These are associations, not effects.

**An odds ratio is not a change in probability.** For family history, 2.16:

| Probability without it | Odds | × 2.16 | Probability with it | Probability multiplied by |
|---|---|---|---|---|
| 0.05 | 0.0526 | {.05 / .95 * OR:.4f} | **{moved[.05]:.3f}** | {moved[.05] / .05:.2f} |
| 0.40 | 0.6667 | {.4 / .6 * OR:.4f} | **{moved[.40]:.3f}** | {moved[.40] / .40:.2f} |

The same ratio adds {100 * (moved[.05] - .05):.0f} points to one patient and {100 * (moved[.40] - .40):.0f} to the other. "116% more likely" is wrong for both.

## D5 · The oracle

`LogisticRegression(C=1e12, …)` in scikit-learn {sklearn.__version__} differs from my Newton by at most **{oracle:.1e}** (the brief quotes 8.2 × 10⁻⁶). It is used for nothing else here.

**Why C must be so large.** scikit-learn adds a penalty that pulls coefficients towards zero, and C is one over its strength. At the default C = 1 it answers a different question. On this matrix family history becomes
{shrunk['family_history']:+.3f} instead of {B['family_history']:+.3f}, and the intercept {shrunk['intercept']:.2f} instead of {B['intercept']:.2f}. C = 10¹² makes the penalty too small to matter.
"""))
