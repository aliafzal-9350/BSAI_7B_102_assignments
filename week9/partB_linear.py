"""
Week 9 · Task B — linear regression five ways, then gradient descent.

    B1  the hand-worked files, checked in code   (the arithmetic is in partB_byhand.md)
    B2  five solvers on a full-rank matrix
    B3  the same five on the singular one
    B4  gradient descent on raw columns, then on standardised ones
    B5  the walk over the cost surface
    B6  the oracle: the only sklearn call in Tasks A to C

Every fit here uses all 1,400 rows, because the task is to reach a known
optimum and not to predict. Writes partB_solvers.csv, partB_convergence.png,
partB_path.png and partB_note.md.

    python partB_linear.py
"""
from __future__ import annotations

import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import mylib as m
import reglib
import vizlib
from common import COST, P, cost_matrix, costs, finish, headline, minus, path, write

vizlib.style_defaults()
cs = reglib.CheckSet("Published checkpoints, Task B")

# ================================================== B1 · the two hand files
six = pd.read_csv(path("data/ols_six.csv"))
X6 = np.column_stack([np.ones(6), six.x1_staff_delta, six.x2_shift_delta])
y6 = six.y_throughput.to_numpy(float)
b6 = m.ols_qr(X6, y6)
e6 = y6 - X6 @ b6
cs.check("six: X'X", X6.T @ X6, np.diag([6, 4, 6]))
cs.check("six: X'y", X6.T @ y6, [300, 32, 18])
cs.check("six: beta", b6, [50, 8, 3])
cs.check("six: residuals", e6, [1, -1, -2, 2, 1, -1])
cs.check("six: X'e", X6.T @ e6, [0, 0, 0])
sst6 = float(np.sum((y6 - y6.mean()) ** 2))
cs.check("six: SSE, SST, SSR", [e6 @ e6, sst6, sst6 - e6 @ e6], [12, 322, 310])
cs.check("six: R2", m.r2(y6, X6 @ b6), 155 / 161, tol=1e-10)
cs.check("six: residual standard error", m.residual_se(y6, X6 @ b6, 3), 2)
cs.check("six: se(beta)", m.ols_se(X6, y6, b6), [0.816497, 1, 0.816497])
cs.check("six: t for x1", b6[1] / m.ols_se(X6, y6, b6)[1], 8)
cs.check("six: slope of y on x1 alone", m.ols_qr(X6[:, :2], y6)[1], 8)
five = pd.read_csv(path("data/ols_five.csv"))
X5, y5 = np.column_stack([np.ones(5), five.hours_studied]), five.exam_score.to_numpy(float)
b5 = m.ols_qr(X5, y5)
f5 = X5 @ b5
cs.check("five: beta", b5, [20, 10])
cs.check("five: R2, RMSE, MAE", [m.r2(y5, f5), m.rmse(y5, f5), m.mae(y5, f5)], [10 / 11, 4.472136, 4])

# ============================================================ B2 · five solvers
df = costs()
y = df[COST].to_numpy(float)
X1, n1 = cost_matrix(df)
X2, n2 = cost_matrix(df, drop_first=False)
a1 = m.audit_design(X1, n1)
good = {k: f(X1, y) for k, f in m.SOLVERS.items()}
table = reglib.solver_table(good, n1, reference="qr")
agree = reglib.agreement_matrix(good)
ms = {}
for k, f in m.SOLVERS.items():
    runs = []
    for _ in range(200):
        t0 = time.perf_counter()
        f(X1, y)
        runs.append((time.perf_counter() - t0) * 1000)
    ms[k] = float(np.median(runs))
print("\nMatrix 1, rank", a1["rank"], "of", a1["p"], f", cond(X) {a1['cond_X']:.3e}")
print(table.to_string(float_format=lambda v: f"{v:.8g}"))
print(agree.to_string(float_format=lambda v: f"{v:.1e}"))
print("median ms over 200 runs:", {k: round(v, 3) for k, v in ms.items()})
worst = agree.to_numpy().max()
beta = pd.Series(good["qr"], n1)
cs.check("worst disagreement below 4e-9", worst, 0, tol=4e-9)
cs.check("severity, visits, insured", beta[["severity_index", "visits_year", "insured"]], [2817.22, -591.49, -1353.04], tol=.006)

# ======================================================= B3 · the singular one
EXPECT_R2 = 0.830681
bad = {k: f(X2, y) for k, f in m.SOLVERS.items()}
sing = pd.DataFrame({"max_abs_beta": {k: np.abs(b).max() for k, b in bad.items()},
                     "r2": {k: m.r2(y, X2 @ b) for k, b in bad.items()}})
# the same 1,400 patients in five other orders: a real answer can't move
span = {k: [] for k in m.SOLVERS}
for s in range(5):
    o = np.random.default_rng(s).permutation(len(y))
    for k, f in m.SOLVERS.items():
        try:
            b = f(X2[o], y[o])
            span[k].append((np.abs(b).max(), m.r2(y, X2 @ b)))
        except np.linalg.LinAlgError:
            span[k].append((np.nan, np.nan))
sing["beta_low"], sing["beta_high"] = zip(*[(np.nanmin([a for a, _ in span[k]]), np.nanmax([a for a, _ in span[k]])) for k in sing.index])
sing["r2_low"], sing["r2_high"] = zip(*[(np.nanmin([b for _, b in span[k]]), np.nanmax([b for _, b in span[k]])) for k in sing.index])
sing["refused"] = [sum(np.isnan(a) for a, _ in span[k]) for k in sing.index]
print("\nMatrix 2, one rank short. File order, then the range over five other row orders")
print(sing.to_string(float_format=lambda v: f"{v:.6g}"))
cs.check("singular: R2 of solve and svd", sing.r2[["solve", "svd"]], [EXPECT_R2] * 2, tol=2e-6)
cs.check("singular: max|beta| of svd", sing.max_abs_beta["svd"], 6606, tol=1)
assert sing.r2["inv"] < 0 and sing.max_abs_beta["qr"] > 1e15
fixed = m.r2(y, X1 @ good["qr"])
cs.check("fixed by dropping a dummy: same R2", fixed, EXPECT_R2, tol=1e-6)

out = table.drop(columns="max_abs_dev").add_prefix("full_rank_")
out["full_rank_max_abs_dev"] = table.max_abs_dev
out = out.join(pd.DataFrame(bad, index=n2).add_prefix("singular_"), how="outer").reindex(n2)
out.index.name = "column"
out.to_csv(path("partB_solvers.csv"), float_format="%.10g")
print("wrote partB_solvers.csv")

# ======================================================== B4 · gradient descent
MAX = 20_000
b_qr, j_star = good["qr"], m.cost_linear(X1, y, good["qr"])
raw = {}
print(f"\nexact J from QR {j_star:.8f}\nraw columns, from beta = 0")
for eta in (1e-1, 1e-6, 1e-12, 1e-14):
    b, h, k = m.gd_linear(X1, y, eta, MAX)
    raw[eta] = dict(verdict=m.verdict(h, k, MAX), steps=k, J=h[-1], dev=np.abs(b - b_qr).max(), history=h, beta=b)
    print(f"  eta {eta:.0e}  {raw[eta]['verdict']:<10} {k:>6} steps   J {h[-1]:.4e}   max|b - b_qr| {raw[eta]['dev']:.6g}")
Xs, mu, sd = reglib.standardise(X1)
bs, hs, ks = m.gd_linear(Xs, y, 0.5, MAX)
back = m.unscale(bs, mu, sd)
dev = np.abs(back - b_qr).max()
print(f"standardised, eta 0.5: {ks} steps, J {hs[-1]:.8f}, max|back-transformed - b_qr| {dev:.2e}")
cs.check("exact J", j_star, 3148538.297439, tol=1e-5)
cs.check("raw: steps before it blew up", [raw[1e-1]["steps"], raw[1e-6]["steps"]], [2, 3])
cs.check("raw: J when it blew up (log10)", np.log10([raw[1e-1]["J"], raw[1e-6]["J"]]), np.log10([1.67e48, 2.03e38]), tol=.003)
cs.check("raw: stalled J", [raw[1e-12]["J"], raw[1e-14]["J"]], [1.5916e8, 1.5917e8], tol=1e4)
cs.check("raw: stalled distance", [raw[1e-12]["dev"], raw[1e-14]["dev"]], [8374.56] * 2, tol=.006)
cs.check("standardised: steps, within rounding", ks, 617, tol=3)
cs.check("standardised: J", hs[-1], 3148538.29743937, tol=1e-6)
cs.check("standardised: distance from QR", dev, 1.05e-11, tol=5e-12)
hess_raw, hess_std = m.audit_design(X1, n1)["cond_XtX"], m.audit_design(Xs, n1)["cond_XtX"]

fig, ax = plt.subplots(figsize=(9.4, 5.4))
fig.subplots_adjust(left=0.09, right=0.98, top=0.86, bottom=0.11)
reglib.convergence_plot(ax, {"standardised, η = 0.5": hs, "raw, η = 1e−6": raw[1e-6]["history"],
                             "raw, η = 1e−12": raw[1e-12]["history"]}, target=j_star, ylabel="cost J")
ax.get_legend().remove()
ax.set_xscale("symlog", linthresh=1)
ax.set_xlim(0, 26000)
ax.set_ylim(1.6e6, 3e10)
ax.set_xticks([0, 1, 10, 100, 1000, 10000], ["0", "1", "10", "100", "1,000", "10,000"])
ax.set_xlabel("step  (log scale)")
ax.text(1.35, 8e9, f"raw rupees, η = 10⁻⁶: gone after {raw[1e-6]['steps']} steps\n(η = 10⁻¹ needs {raw[1e-1]['steps']})", fontsize=9, va="center", color=P["ink"])
ax.text(22000, 2.1e8, "raw rupees, η = 10⁻¹²: 20,000 steps, stuck far above the answer", fontsize=9, ha="right", va="bottom", color=P["ink"])
ax.text(7.5, 2.2e7, f"standardised, η = 0.5:\nconverged in {ks} steps", fontsize=9, va="center", fontweight="bold", color=P["ink"])
ax.text(22000, 2.7e6, f"exact answer from QR, J = {j_star:,.0f}", fontsize=9, ha="right", va="top", color=P["ink"])
ax.scatter([ks], [hs[-1]], s=60, color=P["series"][0], zorder=5)
headline(fig, "In raw units gradient descent either explodes or gets stuck.\nStandardise the columns and the same code lands on the exact answer")
finish(fig, "partB_convergence.png", "using this data for modelling. The units were unsuitable, not the data.",
       "Batch gradient descent from β = 0 on all 1,400 rows, 13 columns, J = (1/2n)·SSE. Stops when no coefficient moves by more than 1e−12,\n"
       "when J passes 1e30, or after 20,000 steps. Both axes are logarithmic, and the diverging run leaves the top of the plot.")

# ================================================= B5 · the walk, two parameters
Xv = np.column_stack([np.ones(len(y)), df.visits_year])
b_v = m.ols_qr(Xv, y)
Zv, mv, sv = reglib.standardise(Xv)
b_z = m.ols_qr(Zv, y)
top = np.linalg.eigvalsh(Xv.T @ Xv / len(y))
eta_raw = round(1.8 / top[-1], 3)                               # just under the 2 / largest-eigenvalue limit
_, hv, kv, walk_raw = m.gd_linear(Xv, y, eta_raw, MAX, tol=1e-6, path=True)
_, hz, kz, walk_std = m.gd_linear(Zv, y, 0.5, MAX, tol=1e-6, path=True)
cs.check("two-parameter fit: slope", b_v[1], 1711.87, tol=.006)
print(f"two parameters: raw eta {eta_raw}, {kv} steps; standardised eta 0.5, {kz} steps; eigenvalues of X'X/n {top.round(3)}")

fig, axes = plt.subplots(1, 2, figsize=(10.8, 5.2))
fig.subplots_adjust(left=0.075, right=0.985, top=0.80, bottom=0.12, wspace=0.24)
for ax, X, walk, best, title, r0, r1, xl, yl in (
        (axes[0], Xv, walk_raw, b_v, f"Raw visits, η = {eta_raw}: {kv:,} steps", (-1500, 15500), (-400, 6400),
         "intercept, PKR", "slope, PKR per visit"),
        (axes[1], Zv, walk_std, b_z, f"Standardised visits, η = 0.5: {kz} steps", (-2500, 29500), (-9500, 18000),
         "intercept, PKR", "slope, PKR per sd of visits")):
    reglib.descent_path_plot(ax, walk, lambda a, b, X=X: np.log10(m.cost_linear(X, y, np.array([a, b]))), r0, r1, optimum=best)
    ax.set_xlim(r0), ax.set_ylim(r1)
    ax.set_title(title, fontsize=10.5, loc="left")
    ax.set_xlabel(xl), ax.set_ylabel(yl)
    ax.grid(False)
    leg = ax.get_legend()
    leg.set_frame_on(True), leg.get_frame().set(facecolor="white", edgecolor="none", alpha=0.9)
headline(fig, "In raw units the walk bounces across a narrow valley, then creeps along its floor.\nStandardising makes the valley round, and the walk goes straight in")
finish(fig, "partB_path.png", "standardising first, rather than hunting for a better learning rate.",
       "cost ~ intercept + visits_year, all 1,400 rows, from (0, 0), stopping when nothing moves by more than 1e−6. Every step is a dot. Darker is lower cost;\n"
       "shading is 22 even levels of log₁₀ J. The two panels have different units, so compare the shapes and not the axes.")

# ============================================================== B6 · the oracle
import sklearn  # noqa: E402
from sklearn.linear_model import LinearRegression  # noqa: E402  comparison only
asked = LinearRegression(fit_intercept=False).fit(X1, y)                 # the brief's call, word for word
tight = LinearRegression(fit_intercept=False, tol=1e-12).fit(X1, y)      # the same, keeping every direction
off, oracle = np.abs(asked.coef_ - b_qr).max(), np.abs(tight.coef_ - b_qr).max()
r2_asked = m.r2(y, X1 @ asked.coef_)
print(f"\nB6 sklearn {sklearn.__version__}: as asked, max|sklearn - my QR| = {off:,.1f}, sklearn used rank {asked.rank_} of 13, R2 {r2_asked:.4f}")
print(f"   with tol=1e-12, max|sklearn - my QR| = {oracle:.1e}   (published about 3.8e-09)")
cs.check("oracle agrees once it keeps full rank", oracle, 0, tol=4e-9)
assert cs.report()

# ================================================================== the answers
stuck = pd.Series(raw[1e-12]["beta"], n1)
order = list(m.SOLVERS)
rows_t = "\n".join(f"| `{k}` | {ms[k]:.3f} | {agree.loc[k, 'qr']:.1e} |" for k in order)
brief = {"inv": "2.130 × 10⁵ / −111.02", "solve": "2.105 × 10⁵ / 0.830681", "cholesky": "not given", "qr": "4.375 × 10¹⁶ / 0.830681",
         "svd": "6.606 × 10³ / 0.830681"}


def refused(k):
    c = int(sing.refused[k])
    return f"raised an error in {c} of 5" if c else "never raised"


rows_s = "\n".join(f"| `{k}` | {sing.max_abs_beta[k]:.3e} | {sing.r2[k]:.6f} | {sing.r2_low[k]:.4g} to {sing.r2_high[k]:.4g} | "
                   f"{sing.beta_low[k]:.1e} to {sing.beta_high[k]:.1e} | {refused(k)} | {brief[k]} |" for k in order)
rows_g = "\n".join(f"| {eta:.0e} | {r['verdict']} | {r['steps']:,} | {r['J']:.4e} | {r['dev']:,.2f} |" if r["dev"] < 1e6 else
                   f"| {eta:.0e} | **{r['verdict']}** | {r['steps']:,} | {r['J']:.2e} | {r['dev']:.2e} |" for eta, r in raw.items())
write("partB_note.md", minus(f"""# Task B · Five solvers and a descent

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · Written by `partB_linear.py` · The hand derivation is in [partB_byhand.md](partB_byhand.md)

Every fit here uses all 1,400 rows. The question is whether each method reaches a known answer, not whether the model predicts.

## B2 · On a full-rank matrix, all five agree

| Route | Median ms | Largest difference from QR |
|---|---|---|
{rows_t}

The worst disagreement between any two is **{worst:.1e}** rupees. Coefficients are in [partB_solvers.csv](partB_solvers.csv).

**Why I'd still use QR.** It works on X, where cond(X) = {a1['cond_X']:.1e} costs about {a1['digits_X']:.0f} digits. Forming X′X squares that to {a1['cond_XtX']:.1e} and
costs about {a1['digits_XtX']:.0f} of the 16. This matrix could afford it. The next one might not, and nothing would say so.

## B3 · On the singular matrix

| Route | max\\|β\\| | R² | R², rows reordered | max\\|β\\|, rows reordered | Reordered runs | The brief's run |
|---|---|---|---|---|---|---|
{rows_s}

Reordering the patients changes nothing about the problem, so any number that moves is rounding error. That is also why my figures for
`inv`, `solve` and `qr` don't match the brief's digits, and why nobody's will on another machine. Only the SVD's {sing.max_abs_beta['svd']:,.0f} is a real answer.
QR's coefficients are so large that rounding even leaks into its R², which slips to {sing.r2_low['qr']:.4f} in one order.

1. **How a model with no unique answer has a definite R².** R² depends on the fitted values Xβ. Add 100 to the intercept and take 100 off
   every region: β changes and Xβ doesn't. Every solution gives the same predictions, so the same R² of {EXPECT_R2}.
2. **R² below 0 means worse than quoting the mean cost to everyone.** That can't happen to a true least-squares fit with an intercept on its own
   training rows, so it proves `inv` didn't return one. `inv` multiplies X′y by a matrix that is itself noise. `solve` never forms that matrix:
   its answer nearly satisfies the equations even when they have many solutions.
3. **What the pseudo-inverse returns.** Of all the coefficient vectors that fit equally well, it gives the shortest. That is one defined choice
   that doesn't depend on row order. It still isn't "the effect of living in East": with all four dummies, that number isn't identified.

**A fifth row the brief leaves out.** Cholesky needs X′X to be positive definite, and this one isn't. Rounding decides whether it notices, and in my six runs it raised {int(sing.refused["cholesky"])} times.

**The fix:** drop one dummy. R² stays at {fixed:.6f} and every coefficient has one value and one meaning.

## B4 · Gradient descent

On the raw columns, from β = 0:

| η | Verdict | Steps | Final J | max\\|β − β_QR\\| |
|---|---|---|---|---|
{rows_g}

The exact J is **{j_star:,.6f}**. The two stalled runs are {raw[1e-12]['dev']:,.2f} away, and that is simply the intercept. After
20,000 steps only the income coefficient has moved enough to matter, and it has gone to {stuck['income_household_pkr']:.3f} when the right value is {beta['income_household_pkr']:.4f}: it is
standing in for the other twelve, which are all still within {stuck.drop('income_household_pkr').abs().max():.2f} of zero.

Standardised, with η = 0.5, it converges in **{ks}** steps to J = {hs[-1]:,.8f}, and after the back-transform the largest difference from QR is **{dev:.1e}**.
(The brief counts 617. My rule stops when no coefficient moves by more than 1e−12, which is smaller than the gap between neighbouring
floats near the intercept, so rounding picks the last step or two.)

**The back-transform.** Fitting on z = (x − μ) / s gives ŷ = β̃₀ + Σ β̃ⱼ(xⱼ − μⱼ) / sⱼ. Multiply out and collect terms:

- each xⱼ is multiplied by β̃ⱼ / sⱼ, so **βⱼ = β̃ⱼ / sⱼ**, in rupees per visit instead of rupees per standard deviation of visits;
- what's left doesn't contain x, so **β₀ = β̃₀ − Σ β̃ⱼμⱼ / sⱼ**.

**The memo's claim.** Nothing was unsuitable about the data: income in rupees sat next to BMI in points, so no single learning rate suited both, and
one line of standardising fixed it. That is Week 8's lesson, where unscaled PCA found "one factor" that was household income. In numbers,
cond(X′X) is {hess_raw:.1e} raw and {hess_std:.0f} standardised.

## B5 · The path

In [partB_path.png](partB_path.png) the raw walk crosses the valley in a few steps and then takes {kv:,} to follow its floor. The loss curve only says "slow";
the path says *why*: the steps point across the valley, not along it.

## B6 · The oracle

| Call, scikit-learn {sklearn.__version__} | Rank it used | R² | max\\|sklearn − my QR\\| |
|---|---|---|---|
| `LinearRegression(fit_intercept=False)`, as the brief writes it | **{asked.rank_}** of 13 | **{r2_asked:.4f}** | **{off:,.0f}** |
| the same with `tol=1e-12` | {tight.rank_} of 13 | {m.r2(y, X1 @ tight.coef_):.4f} | **{oracle:.1e}** |

**The oracle was wrong, and it didn't say so.** This version treats any direction smaller than `tol` times the largest as zero, and the default is 1e−6.
The smallest here is {1 / a1['cond_X']:.1e} of the largest, because income is in rupees. So it dropped {13 - asked.rank_} real directions and returned a worse fit without a
warning. Told to keep them, it agrees with my QR to {oracle:.1e}, as the brief expects (about 3.8 × 10⁻⁹, from an older version). It is the same trap as B4,
now inside the library: the units, not the data. scikit-learn is used for nothing else in Tasks A to C.
"""))
