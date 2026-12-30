"""
Week 9 · Task F5 (bonus) — could the sign flip be luck?

Draws 1,400 patients with replacement 2,000 times and refits both models of
Task C3 on each draw, with the same rows for both. Writes partF_bootstrap.png,
partF_bootstrap.csv and partF_note.md.

    python partF_bootstrap.py
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import mylib as m
import vizlib
from common import COST, P, costs, finish, headline, minus, path, write

B = 2_000
vizlib.style_defaults()
df = costs()
y = df[COST].to_numpy(float)
v, s = df.visits_year.to_numpy(float), df.severity_index.to_numpy(float)
X = {"simple": np.column_stack([np.ones(len(y)), v]), "multiple": np.column_stack([np.ones(len(y)), v, s])}
for k, A in X.items():
    a = m.audit_design(A, ["intercept", "visits_year", "severity_index"][:A.shape[1]])
    print(f"  {k}: rank {a['rank']} of {a['p']}, cond(X) {a['cond_X']:.1f}")
    assert a["deficiency"] == 0
point = {k: m.ols_qr(A, y)[1] for k, A in X.items()}
theory = {k: m.ols_se(A, y, m.ols_qr(A, y))[1] for k, A in X.items()}

rng = np.random.default_rng(m.SEED)
draws = np.empty((B, 2))
for b in range(B):
    i = rng.integers(0, len(y), len(y))
    draws[b] = [m.ols_qr(A[i], y[i])[1] for A in X.values()]
boot = pd.DataFrame(draws, columns=list(X))
boot["change"] = boot.multiple - boot.simple
point["change"] = point["multiple"] - point["simple"]
rows = []
for k in boot:
    lo, hi = np.percentile(boot[k], [2.5, 97.5])
    rows.append(dict(quantity=k, estimate=point[k], boot_se=boot[k].std(ddof=1), formula_se=theory.get(k, np.nan), low_95=lo, high_95=hi,
                     smallest=boot[k].min(), largest=boot[k].max(), share_positive=(boot[k] > 0).mean()))
tab = pd.DataFrame(rows).set_index("quantity")
tab.to_csv(path("partF_bootstrap.csv"), float_format="%.4f")
print(tab.round(2).to_string())
S, M = tab.loc["simple"], tab.loc["multiple"]
assert M.high_95 < 0 < S.low_95 and M.largest < S.smallest       # what the figure and the note say

fig, ax = plt.subplots(figsize=(9.4, 4.7))
fig.subplots_adjust(left=0.085, right=0.985, top=0.80, bottom=0.125)
edges = np.arange(-900, 2050, 25)
top = 0
for k, col in (("multiple", P["highlight"]), ("simple", P["series"][0])):
    h, _, _ = ax.hist(boot[k], bins=edges, color=col, edgecolor="white", lw=0.4, zorder=3)
    top = max(top, h.max())
for k, lab in (("multiple", "same severity: cost ~ visits + severity"), ("simple", "any two patients: cost ~ visits")):
    r = tab.loc[k]
    ax.plot([r.low_95, r.high_95], [top * 1.08] * 2, color=P["ink"], lw=3, solid_capstyle="butt", zorder=4)
    ax.text(r.estimate, top * 1.13, f"{lab}\n{r.estimate:+,.0f} PKR per visit, 95% {r.low_95:+,.0f} to {r.high_95:+,.0f}".replace("-", "−"),
            ha="center", va="bottom", fontsize=9, color=P["ink"], linespacing=1.4)
ax.axvline(0, color=P["ink"], lw=1.2, zorder=2)
ax.text(12, top * .5, "no difference", fontsize=8.5, color=P["ink_soft"])
ax.set_xlim(-1250, 2450), ax.set_ylim(0, top * 1.42)
ax.set_xlabel("coefficient of clinic visits, PKR per visit"), ax.set_ylabel(f"resamples, of {B:,}")
headline(fig, f"The sign flip is not luck: in all {B:,} resamples the two\ncoefficients stay on opposite sides of zero")
finish(fig, "partF_bootstrap.png", "treating the reversal as real, and still not as a causal effect.",
       f"{B:,} resamples of 1,400 patients with replacement, seed {m.SEED}, both models refitted by QR on the same rows. Bins of 25 PKR.\n"
       "Black bars: the middle 95% of resamples.")

write("partF_note.md", minus(f"""# Bonus F5 · Could the sign flip be luck?

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · Written by `partF_bootstrap.py` · Table: [partF_bootstrap.csv](partF_bootstrap.csv)

I drew 1,400 patients with replacement {B:,} times and refitted both models on each draw.

| Coefficient of `visits_year` | Estimate | Bootstrap se | Formula se | 95% interval | Range of all {B:,} |
|---|---|---|---|---|---|
| cost ~ visits | {S.estimate:+,.2f} | {S.boot_se:.1f} | {S.formula_se:.1f} | {S.low_95:+,.0f} to {S.high_95:+,.0f} | {S.smallest:+,.0f} to {S.largest:+,.0f} |
| cost ~ visits + severity | {M.estimate:+,.2f} | {M.boot_se:.1f} | {M.formula_se:.1f} | {M.low_95:+,.0f} to {M.high_95:+,.0f} | {M.smallest:+,.0f} to {M.largest:+,.0f} |

The intervals don't overlap, and neither do the full ranges: the largest multiple-model slope is {M.largest:+,.0f} and the smallest simple slope {S.smallest:+,.0f}. Because each pair of models saw the same rows, I can also look at the change itself:
adding severity moves the coefficient by {tab.estimate['change']:+,.0f} PKR, 95% {tab.low_95['change']:+,.0f} to {tab.high_95['change']:+,.0f}. The bootstrap standard errors agree with the formula from Task C, which is a check on both.

**What this establishes.** The reversal isn't an accident of which 1,400 patients happened to be sampled. Another sample drawn the same way would show it too.

**What it doesn't.**

- **That one of the two is wrong.** They answer different questions, and both are estimated well.
- **That a visit lowers cost.** A resample repeats whatever bias the file has. If something unmeasured goes with both visits and cost, it is in all {B:,} resamples. The bootstrap measures sampling error and nothing else.
- **That −573 is final.** Severity changed the sign when it came in, so another missing variable could move it again. In the full 13-column fit of Task C it is −564 on the training rows, which is reassuring only about the columns we have.
"""))
