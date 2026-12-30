"""
Week 9 · Task C — is the cost model any good, and the memo's first two claims.

    C1  six metrics, checked on the five students
    C2  the memo's R2 = 0.931, and what five columns of noise do to R2
    C3  the sign flip
    C4  coefficients with standard errors, and the residual panel

C2 and C4 are fitted on the published 979 training rows; C3 and the noise
table use all 1,400, as the brief's own numbers do. Writes partC_metrics.csv,
partC_residuals.png, partC_signflip.png and partC_note.md.

    python partC_evaluate.py
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import BoundaryNorm, ListedColormap

import mylib as m
import reglib
import vizlib
from common import COST, P, cost_matrix, costs, finish, headline, minus, path, write

vizlib.style_defaults()
cs = reglib.CheckSet("Published checkpoints, Task C")

# ======================================================= C1 · the six metrics
five = pd.read_csv(path("data/ols_five.csv"))
y5 = five.exam_score.to_numpy(float)
f5 = 20 + 10 * five.hours_studied.to_numpy(float)
cs.check("five: r2, adj_r2", [m.r2(y5, f5), m.adj_r2(y5, f5, 2)], [10 / 11, 1 - (1 / 11) * 4 / 3])
cs.check("five: rmse, mae", [m.rmse(y5, f5), m.mae(y5, f5)], [4.472136, 4])
cs.check("five: residual se", m.residual_se(y5, f5, 2), np.sqrt(100 / 3))
cs.check("five: mape", m.mape(y5, f5), np.mean([5 / 25, 5 / 45, 0, 5 / 65, 5 / 65]))

# ========================================================= C2 · the memo's R2
df = costs()
y = df[COST].to_numpy(float)
train, test = m.split_rows(len(df))
cs.check("split", [len(train), len(test)], [979, 421])


def evaluate(X, names):
    a = m.audit_design(X[train], names)
    assert a["deficiency"] == 0
    b = m.ols_qr(X[train], y[train])
    ft, fe, p = X[train] @ b, X[test] @ b, X.shape[1]
    return b, dict(columns=p, rank=a["rank"], cond_X=a["cond_X"], train_r2=m.r2(y[train], ft), test_r2=m.r2(y[test], fe),
                   adj_r2=m.adj_r2(y[train], ft, p), train_rmse=m.rmse(y[train], ft), test_rmse=m.rmse(y[test], fe),
                   test_mae=m.mae(y[test], fe), test_mape=m.mape(y[test], fe), residual_se=m.residual_se(y[train], ft, p))


X, names = cost_matrix(df)
Xm, names_m = cost_matrix(df, extra=["cost_outpatient_pkr"])
b, honest = evaluate(X, names)
b_memo, memo = evaluate(Xm, names_m)
mean_only = np.full(len(test), y[train].mean())
base = dict(columns=1, rank=1, cond_X=1.0, train_r2=0.0, test_r2=m.r2(y[test], mean_only), adj_r2=0.0,
            train_rmse=m.rmse(y[train], np.full(len(train), y[train].mean())), test_rmse=m.rmse(y[test], mean_only),
            test_mae=m.mae(y[test], mean_only), test_mape=m.mape(y[test], mean_only), residual_se=float(y[train].std(ddof=1)))
cols = ["train_r2", "test_r2", "adj_r2", "test_rmse"]
cs.check("memo's model", [memo[c] for c in cols[:3]], [.930530, .938909, .929594])
cs.check("honest model", [honest[c] for c in cols[:3]], [.827416, .835934, .825272])
cs.check("test RMSE, both", [memo["test_rmse"], honest["test_rmse"]], [1547.41, 2535.87], tol=.006)
cs.check("honest test MAE; sd of cost", [honest["test_mae"], y.std(ddof=1)], [2018.15, 6100.60], tol=.006)

# Five columns of noise. The brief doesn't give this seed: 1234, drawn one column
# at a time, is the one that reproduces its table, and I found it by searching.
noise_rng, N, noise = np.random.default_rng(1234), X.copy(), []
for k in range(6):
    if k:
        N = np.column_stack([N, noise_rng.normal(size=len(df))])
    f = N @ m.ols_qr(N, y)
    noise.append((k, m.r2(y, f), m.adj_r2(y, f, N.shape[1])))
noise = pd.DataFrame(noise, columns=["noise_columns", "r2", "adj_r2"])
cs.check("noise: R2", noise.r2, [.830681, .830946, .831137, .831273, .831552, .831618], tol=1e-6)
cs.check("noise: adjusted R2", noise.adj_r2, [.829217, .829361, .829430, .829444, .829603, .829546], tol=1e-6)
rises = [np.mean(np.diff([m.adj_r2(y, (A := np.column_stack([X, Z[:, :j]])) @ m.ols_qr(A, y), A.shape[1]) for j in range(6)]) > 0)
         for Z in (np.random.default_rng([9, s]).normal(size=(len(df), 5)) for s in range(200))]
print(f"  over 200 other draws, a noise column raises adjusted R2 {np.mean(rises):.0%} of the time, and R2 every time")

metrics = pd.DataFrame({"mean only": base, "memo: honest + cost_outpatient_pkr": memo, "honest: nine measured + region": honest}).T
metrics.index.name = "model"
extra = noise.rename(columns={"r2": "train_r2"}).assign(
    model=lambda d: "all 1,400 rows, honest + " + d.noise_columns.astype(str) + " noise").set_index("model")
pd.concat([metrics, extra.drop(columns="noise_columns")]).to_csv(path("partC_metrics.csv"), float_format="%.6f")
print("wrote partC_metrics.csv")

# ========================================================== C3 · the sign flip
v, s = df.visits_year.to_numpy(float), df.severity_index.to_numpy(float)
one = np.ones(len(df))


def slope(rows):
    A = np.column_stack([one[rows], v[rows]])
    return m.ols_qr(A, y[rows])


Xs2 = np.column_stack([one, v, s])
bs, bm = slope(np.arange(len(df))), m.ols_qr(Xs2, y)
r_vs = float(np.corrcoef(v, s)[0, 1])
cs.check("simple slope and R2", [bs[1], m.r2(y, bs[0] + bs[1] * v)], [1711.87, .484902], tol=.006)
cs.check("with severity: visits, severity", bm[1:], [-572.65, 2837.24], tol=.006)
cs.check("with severity: R2; r(visits, severity)", [m.r2(y, Xs2 @ bm), r_vs], [.803884, .854553])
bands = {(lo, lo + 1): np.flatnonzero((s >= lo) & ((s < lo + 1) | ((lo == 9) & (s == 10)))) for lo in range(10)}
fits = {k: slope(i) for k, i in bands.items()}
cs.check("bands 1-2 to 9-10: n", [len(bands[k]) for k in list(bands)[1:]], [96, 203, 251, 225, 180, 150, 102, 76, 102])
cs.check("bands: slope", [round(fits[k][1]) for k in list(bands)[1:]], [-406, -420, -443, -745, -351, -546, -256, -207, -190], tol=1)
deciles = pd.qcut(pd.Series(s), 10, labels=False).to_numpy()
dec = [slope(np.flatnonzero(deciles == d))[1] for d in range(10)]
cs.check("deciles with a negative slope", int(np.sum(np.array(dec) < 0)), 10)

fig, axes = plt.subplots(1, 2, figsize=(11, 5.6), sharey=True)
fig.subplots_adjust(left=0.075, right=0.985, top=0.80, bottom=0.115, wspace=0.05)
jit = np.random.default_rng(m.SEED).uniform(-0.28, 0.28, len(df))
grid = np.array([v.min(), v.max()])
ax = axes[0]
ax.scatter(v + jit, y / 1000, s=9, lw=0, alpha=0.45, color=P["muted"])
ax.plot(grid, (bs[0] + bs[1] * grid) / 1000, color="white", lw=5.5)
ax.plot(grid, (bs[0] + bs[1] * grid) / 1000, color=P["ink"], lw=2.8)
ax.set_title(f"Everyone together: +{bs[1]:,.0f} PKR per visit", fontsize=10.5, loc="left")
ax = axes[1]
shades = ListedColormap([plt.get_cmap("Blues")(0.30 + 0.70 * i / 9) for i in range(10)])
norm = BoundaryNorm(range(11), 10)
sc = ax.scatter(v + jit, y / 1000, s=9, lw=0, alpha=0.55, c=s, cmap=shades, norm=norm)
for (lo, _), i in bands.items():
    a, c = fits[(lo, lo + 1)]
    g = np.array([np.percentile(v[i], 2), np.percentile(v[i], 98)])
    ax.plot(g, (a + c * g) / 1000, color="white", lw=5)
    ax.plot(g, (a + c * g) / 1000, color=P["highlight"], lw=2.4)
ax.set_title("One severity point at a time: all ten lines fall", fontsize=10.5, loc="left")
cax = ax.inset_axes([0.60, 0.075, 0.36, 0.028])
cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=shades), cax=cax, orientation="horizontal", ticks=[0, 2, 4, 6, 8, 10])
cb.outline.set_visible(False)
cb.ax.tick_params(labelsize=8, length=0)
cb.ax.set_title("severity index", fontsize=8.5, loc="left", pad=3)
for ax in axes:
    ax.set_xlabel("Clinic visits in the year")
    ax.set_xlim(-0.6, v.max() + 0.6)
axes[0].set_ylabel("Cost of the patient-year, thousand PKR")
headline(fig, "Patients who visit more cost more, but they are also sicker.\nAmong equally sick patients, those who visit more cost less")
finish(fig, "partC_signflip.png", "not cutting visits on the strength of the memo's +1,712.",
       f"1,400 patients, dots moved sideways by up to 0.28 so they don't hide each other. Bands are one severity point wide, 15 to 251 patients each. "
       f"r(visits, severity) = +{r_vs:.2f}. With severity in the model the slope is −{abs(bm[1]):,.0f}.\nThis is Week 7's reversal and Week 8's pooled-against-within correlation for the third time, now as a "
       "regression coefficient. Observational data: neither slope says what cutting a visit would do.")

# ================================================= C4 · coefficients, residuals
fit = X[train] @ b
se = m.ols_se(X[train], y[train], b)
coef = reglib.coef_table(names, b, se)
want = {"intercept": (8196.6588, 612.4957), "age_years": (29.5740, 5.4846), "bmi": (99.1211, 17.4986), "severity_index": (2756.1647, 88.2457),
        "chronic_conditions": (46.6116, 84.0616), "visits_year": (-564.3711, 62.2455), "days_inpatient": (135.6131, 94.0286),
        "distance_km": (29.7162, 9.2761), "insured": (-1323.3634, 168.6834), "income_household_pkr": (.0005, .0003),
        "region=North": (-167.4723, 220.2046), "region=South": (54.7569, 227.5326), "region=West": (-165.4670, 245.8969)}
cs.check("coefficients", coef.coefficient, [want[k][0] for k in names], tol=6e-5)
cs.check("standard errors", coef.std_error, [want[k][1] for k in names], tol=6e-5)
print(coef.to_string(float_format=lambda q: f"{q:,.4f}"))
e = y[train] - fit
fifth = np.array_split(np.argsort(fit), 5)
spread = [e[i].std(ddof=1) for i in fifth]
z = (e - e.mean()) / e.std()
skew, kurt = float(np.mean(z ** 3)), float(np.mean(z ** 4))
cook = reglib.leverage_report(X[train], y[train], fit, top=1).cooks_d.iloc[0]
r_cs = float(np.corrcoef(df.chronic_conditions, s)[0, 1])
region = [c for c in names if c.startswith("region=")]


def without(drop):
    keep = [i for i, c in enumerate(names) if c not in drop]
    return evaluate(X[:, keep], [names[i] for i in keep])[1]


no_region, no_chronic = without(region), without(["chronic_conditions"])
print(f"  residuals: spread by fifth of fitted {np.round(spread)}, skew {skew:.2f}, kurtosis {kurt:.2f}, largest Cook's distance {cook:.3f}")

fig, axes = plt.subplots(2, 2, figsize=(10.2, 7.0))
fig.subplots_adjust(left=0.085, right=0.985, top=0.86, bottom=0.08, wspace=0.22, hspace=0.42)
reglib.residual_panel(axes.ravel(), y[train] / 1000, fit / 1000)
axes[0, 0].set_xlabel("fitted cost, thousand PKR"), axes[0, 0].set_ylabel("residual, thousand PKR")
axes[1, 0].set_xlabel("fitted cost, thousand PKR"), axes[1, 0].set_ylabel("√|standardised residual|")
axes[1, 1].set_xlabel("residual, thousand PKR"), axes[1, 1].set_ylabel("patients")
for ax, t in zip(axes.ravel(), ("(a) No curve: a straight line is enough", "(b) On the line: close to normal",
                                "(c) No funnel: the spread stays the same", "(d) Centred on zero, no long tail")):
    ax.set_title(t, fontsize=10.5, loc="left")
headline(fig, f"The honest cost model breaks no assumption I can see, and it still misses\nthe average new patient by about {round(honest['test_mae'], -2):,.0f} rupees")
finish(fig, "partC_residuals.png", "trusting the standard errors, and quoting the error in rupees beside R².",
       f"979 training rows, 13 columns, least squares by QR. Residual spread by fifth of fitted cost: {min(spread):,.0f} to {max(spread):,.0f} PKR. "
       f"Skew {skew:.2f}, kurtosis {kurt:.2f} (normal is 0 and 3).\nLargest Cook's distance {cook:.3f}, so no patient moves the fit alone. "
       "(b) compares with a normal curve. 34 bins in (d).")
assert cs.report()

# ==================================================================== the note
rows_m = "\n".join(f"| {k} | {r['train_r2']:.6f} | {r['test_r2']:.6f} | {r['adj_r2']:.6f} | {r['test_rmse']:,.2f} | {r['test_mae']:,.2f} | {r['test_mape']:.1%} |"
                   for k, r in (("Mean cost for everyone", base), ("The memo's, with `cost_outpatient_pkr`", memo), ("**Honest, nine measured columns**", honest)))
rows_c = "\n".join(f"| `{c}` | {r.coefficient:,.4f} | {r.std_error:,.4f} | {r.t:.2f} |" for c, r in coef.iterrows())
band_n = " | ".join(f"{lo}–{hi}" for lo, hi in bands)
gap = bs[1] - bm[1]
write("partC_note.md", minus(f"""# Task C · Is the cost model any good?

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · Written by `partC_evaluate.py` · Metrics: [partC_metrics.csv](partC_metrics.csv)

## C1 · Two lines about R²

- **R² can't fall when a column is added** to a fit on the same rows, however useless the column, and it never asks whether the column could be known in time.
- **Adjusted R² exists to charge for columns**: a new one has to explain more than luck would.

## C2 · "R² = 0.931, ready to use"

| Model | Train R² | Test R² | Adjusted R² | Test RMSE, PKR | Test MAE, PKR | Test MAPE |
|---|---|---|---|---|---|---|
{rows_m}

Fitted on 979 patients, tested on 421. The standard deviation of cost is {y.std(ddof=1):,.2f} PKR, and quoting the mean to everyone
misses by {base["test_rmse"]:,.0f} (RMSE), so the honest model removes {1 - honest["test_rmse"] / base["test_rmse"]:.0%} of that.

**The memo's number is real, and worthless.** `cost_outpatient_pkr` is part of the total cost, so the model has been handed a piece of the answer. The Ministry wants to
know what goes with cost before the year is over, and at that point this column is as unknown as the total. It isn't overfitting either: the test R² is *higher* than the
train R², because the piece is there in the test rows too. **A train/test split can't catch this. Only asking what the column is can.**

**Five columns of pure noise**, added one at a time (all 1,400 rows):

| Noise columns | {" | ".join(str(int(k)) for k in noise.noise_columns)} |
|---|{"---|" * 6}
| R² | {" | ".join(f"{q:.6f}" for q in noise.r2)} |
| Adjusted R² | {" | ".join(f"{q:.6f}" for q in noise.adj_r2)} |

R² rose every time, so "our R² went up when we added the feature" is true of random numbers too and is no evidence for the feature. Adjusted R² fell only at the fifth. That
makes it a weak guard: over 200 other random draws, a column of noise still raised it {np.mean(rises):.0%} of the time. A held-out test is the better question. (The brief doesn't state the seed for this
table. I searched for one and 1234 reproduces all twelve numbers.)

## C3 · "Each extra visit costs the system PKR 1,712"

| Model | Visits | Severity | R² |
|---|---|---|---|
| cost ~ visits | **+{bs[1]:,.2f}** | not in the model | {m.r2(y, bs[0] + bs[1] * v):.6f} |
| cost ~ visits + severity | **{bm[1]:,.2f}** | +{bm[2]:,.2f} | {m.r2(y, Xs2 @ bm):.6f} |

Both are correct arithmetic. The first compares any two patients. The second compares two patients **of the same severity**. Sicker patients visit more (r = +{r_vs:.6f}) and cost more, so
when severity is left out, visits gets the credit for it. Holding severity fixed directly, without a model:

| Severity | {band_n} |
|---|{"---|" * 10}
| Patients | {" | ".join(str(len(i)) for i in bands.values())} |
| Slope on visits | {" | ".join(f"{fits[k][1]:,.0f}" for k in bands)} |

All ten are negative. (The brief lists nine; the 0–1 band has only 15 patients.) In ten equal-count groups, {int(np.sum(np.array(dec) < 0))} of 10 are negative.
Figure: [partC_signflip.png](partC_signflip.png). It is Week 7's reversal and Week 8's pooled-against-within correlation again, this time as a coefficient.

- **What to tell the Ministry:** among equally sick patients, those with one more visit had a yearly cost about PKR {abs(bm[1]):,.0f} *lower*, so this data gives no support for cutting visits.
- **What acting on the memo would have cost:** it budgets for PKR {bs[1]:,.0f} back per visit cut, or {bs[1] * 1400 / 1e6:.1f} million if each of these 1,400 patients lost one. If the within-severity
  figure held instead, the bill would *rise* by {abs(bm[1]) * 1400 / 1e6:.1f} million, a {gap * 1400 / 1e6:.1f} million mistake. That "if" matters. Nobody was assigned their visits, so neither slope says what a cut would do. A trial would.

## C4 · Coefficients and residuals

Fitted on the 979 training rows. The intercept in Task B, {8374.56:,.2f}, is from all 1,400.

| Column | β | se | t |
|---|---|---|---|
{rows_c}

**The three I would drop are the three region columns, together.** They have small t values (0.24 to 0.76), and a region can't be dropped on its own, because that would quietly change what the
others are compared with. Without them adjusted R² goes from {honest['adj_r2']:.6f} to {no_region['adj_r2']:.6f}, and test RMSE from {honest['test_rmse']:,.0f} to {no_region['test_rmse']:,.0f}. The choice rests on the training-row t values, not on the test score.

**|t| < 1 for `chronic_conditions` doesn't say that chronic illness doesn't matter.** It says this fit can't tell its coefficient from zero: 47 with a standard error of 84 allows anything from
about −120 to +215. It correlates with severity at {r_cs:.2f}, and once severity is in the model there is little left for it to add. "No effect" and "no effect beyond severity, as far as 979 patients can show"
are different sentences. I'd keep it, because a clinician would ask where it went.

I report no p-value. It would be a claim about how the data arose, and I haven't seen the generator.

**The residual panel** ([partC_residuals.png](partC_residuals.png)) shows no curve, no funnel and no long tail. The spread is {min(spread):,.0f} to {max(spread):,.0f} PKR in every fifth of the fitted range. So the straight line and
the standard errors are reasonable here. **It says nothing about C2 or C3.** The memo's models could pass the same check, because residuals can't show that a column shouldn't be there or that one is missing.
"""))
