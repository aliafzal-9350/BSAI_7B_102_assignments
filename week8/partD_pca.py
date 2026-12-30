"""
Week 8 · Task D — PCA: check the hand derivation, then run it on the file.

    D1  the five-patient example, three ways
    D2  the memo's "95% is a single factor", reproduced and explained
    D3  the 24 measured columns: scree, loadings, scores

Reads clean/ and data/pca_five.csv. Writes partD_scree.png, partD_scores.png
and partD_loadings.md.

Every blank is filled with its column's median here, the brief's reference
setting, so that no patient is dropped. The note prices that choice against
the regression fill chosen in Task B.

    python partD_pca.py
"""
from __future__ import annotations

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA

import edalib
import vizlib
from columns import CORE24, NICE, P, PANEL31, SOURCE

HERE = os.path.dirname(os.path.abspath(__file__))
vizlib.style_defaults()


def finish(fig, name, decision, note):
    fig.text(0.01, -0.005, f"Supports: {decision}", fontsize=8.5, style="italic", color=P["ink"], va="top")
    vizlib.save_fig(fig, os.path.join(HERE, name), note=f"{note}\n{SOURCE}")
    plt.close(fig)
    print(f"wrote {name}")


def headline(fig, text):
    fig.suptitle(text, fontsize=12, fontweight="bold", x=0.01, y=0.985, ha="left", va="top", color=P["ink"])


# ========================================================== D1 · three ways
five = pd.read_csv(os.path.join(HERE, "data", "pca_five.csv"))[["bmi", "sbp_mmhg"]].to_numpy(float)
z = (five - five.mean(0)) / five.std(0, ddof=1)
S = np.cov(z, rowvar=False)
hand_scores = np.array([[-1.78885, 0], [-.44721, .44721], [-.44721, -.44721], [.89443, 0], [1.78885, 0]])
lib = edalib.pca_fit(five)
sk = PCA().fit(z)
assert np.allclose(five.std(0, ddof=1), [3.162278, 6.324555]) and np.allclose(S, [[1, .9], [.9, 1]])
assert np.allclose(lib[2], [.95, .05]) and np.allclose(sk.explained_variance_ratio_, [.95, .05])
for scores in (lib[0], sk.transform(z)):                    # the sign of an axis is free
    assert np.allclose(np.abs(scores), np.abs(hand_scores), atol=1e-5)
    assert np.allclose(scores.var(0, ddof=1), [1.9, .1])
assert abs(lib[1][0] @ lib[1][1]) < 1e-12
raw5 = np.linalg.eigvalsh(np.cov(five, rowvar=False))[::-1]
print(f"D1 by hand = pca_fit = sklearn. Unscaled instead: eigenvalues {raw5.round(2)}, PC1 {raw5[0] / raw5.sum():.1%}")

# ===================================================== D2 · the memo's 95%
df = pd.read_csv(os.path.join(HERE, "clean", "screening_panel.csv"))
X31 = df[PANEL31].fillna(df[PANEL31].median())
ss = edalib.scale_sensitivity(X31, PANEL31)
var = X31.var(ddof=1)
share = var["income_household_pkr"] / var.sum() * 100
_, comp31, evr31, _, _ = edalib.pca_fit(X31.values)
k31 = [int(np.searchsorted(np.cumsum(evr31), t) + 1) for t in (.80, .90, .95)]
top31 = sorted(zip(PANEL31, comp31[0] * np.sign(comp31[0][PANEL31.index("bmi")])), key=lambda t: -abs(t[1]))[:3]
print(f"D2 raw PC1 {ss['raw']['pc1_pct']}% = {ss['raw_pc1_column']} ({share:.4f}% of the raw variance), k95 = "
      f"{ss['raw']['k_for_95pct']}; ratio {ss['variance_ratio_max_min']:.2g} ({var.idxmax()} / {var.idxmin()})")
print(f"   standardised {(evr31[:3] * 100).round(2)}, k80/90/95 = {k31}, PC1 {[(c, round(float(v), 3)) for c, v in top31]}")
assert ss["raw"]["pc1_pct"] == 99.997 and ss["raw"]["k_for_95pct"] == 1 and round(share, 4) == 99.9968
assert k31 == [15, 20, 23] and round(evr31[0] * 100, 2) == 17.15

# ================================================ D3 · the measured panel
NAMES = ["Sugar and weight, HDL opposite", "Blood and nutrition stores", "Liver and kidney markers",
         "Blood pressure and pulse"]


def run(X):
    scores, comp, evr, _, _ = edalib.pca_fit(np.asarray(X, float))
    flip = np.sign(comp[np.arange(len(comp)), np.abs(comp).argmax(1)])      # largest loading positive
    return scores * flip, comp * flip[:, None], evr


med = df[CORE24].fillna(df[CORE24].median())
scores, comp, evr = run(med)
assert np.allclose(PCA().fit((med - med.mean()) / med.std(ddof=1)).explained_variance_ratio_, evr)
cum = np.cumsum(evr)
ks = {t: int(np.searchsorted(cum, t) + 1) for t in (.80, .90, .95)}
print("D3 % per component", (evr[:10] * 100).round(1), "cumulative", (cum[:5] * 100).round(1), "k", ks)
print("   first differences", (-np.diff(evr[:7]) * 100).round(1))
print(edalib.loading_table(comp, CORE24).to_string())
assert (evr[:10] * 100).round(1).tolist() == [17.9, 14.0, 12.2, 8.6, 4.9, 4.3, 3.7, 3.6, 3.3, 2.9]
assert list(ks.values()) == [12, 17, 19]

fig, ax = plt.subplots(figsize=(9.4, 5.2))
fig.subplots_adjust(left=0.08, right=0.98, top=0.86, bottom=0.11)
K, k95 = edalib.scree(ax, evr, target=0.95, label=False)
assert (K, k95) == (4, 19)
ax.text(K + 0.25, 97, f"Chosen: k = {K}, the elbow rule\n{cum[K - 1]:.0%} of the variance in {K} numbers", fontsize=9.5,
        fontweight="bold", va="top", color=P["ink"], bbox=dict(facecolor="white", edgecolor=P["highlight"], lw=1.3, pad=4))
ax.text(k95 - 0.3, 55, f"The 95% rule: k = {k95}\ndrops only 5 of 24 columns", fontsize=8.5, ha="right", va="center",
        color=P["ink"])
ax.annotate(f"after PC4 the next step falls from\n{evr[3]:.1%} to {evr[4]:.1%}, then it is flat", xy=(5.1, evr[4] * 100),
            xytext=(6.2, 24), fontsize=8.5, color=P["ink"], arrowprops=dict(arrowstyle="-", color=P["ink"], lw=0.8))
ax.text(23.9, 90, "cumulative", fontsize=8.5, ha="right", color=P["ink"])
ax.text(23.9, 6, "each component", fontsize=8.5, ha="right", color=P["ink"])
ax.set_xticks(range(1, 25))
ax.set_xlabel("Principal component")
ax.set_ylabel("% of the variance in the 24 standardised columns")
ax.grid(axis="x", visible=False)
headline(fig, "Four components stand clear of the rest. Reaching 95% would take nineteen,\nwhich is hardly a reduction from 24")
finish(fig, "partD_scree.png", "keeping four scores per patient. Task E checks what a model loses by it.",
       "n = 9,000, 24 measured columns, standardised, blanks filled with the column median. Elbow = the largest second "
       f"difference in the scree. Other targets: 80% needs {ks[.80]}, 90% needs {ks[.90]}.\nLeft out: 3 columns that are "
       "arithmetic on others (glucose in mmol/L, LDL, eGFR), 3 analyser readings, and household income.")

fid = edalib.distance_fidelity((med - med.mean()) / med.std(ddof=1), scores[:, :2])["spearman_r"]
print("   distances kept by the 2-D view:", fid)
assert abs(fid - 0.695) < 0.02        # it samples 1,500 rows, so the third decimal depends on row order
pos = df.diagnosis.to_numpy() == 1
fig, ax = plt.subplots(figsize=(9.4, 6.0))
fig.subplots_adjust(left=0.08, right=0.98, top=0.87, bottom=0.10)
mix = np.random.default_rng(8).permutation(len(df))
ax.scatter(scores[mix, 0], scores[mix, 1], s=7, lw=0, alpha=0.40,
           c=np.where(pos, P["series"][1], P["series"][0])[mix])
for mask, colour, lab, side in ((~pos, P["series"][0], "Negative", "right"), (pos, P["series"][1], "Diagnosed", "left")):
    m = np.median(scores[mask, 0])
    ax.plot([m, m], [-6.2, 6.2], color="white", lw=4)
    ax.plot([m, m], [-6.2, 6.2], color=colour, lw=2, ls="--")
    ax.text(m, 6.4, f"{lab}: median {m:+.1f}".replace("-", "−"), fontsize=9.5, fontweight="bold", ha=side, va="bottom",
            color=P["ink"], bbox=dict(facecolor="white", edgecolor=colour, lw=1.3, pad=2.5))
ax.set_ylim(-7, 7.6)
ax.set_aspect("equal")
ax.set_xlabel(f"PC1, {evr[0]:.1%} of variance: {NAMES[0].lower().replace('hdl', 'HDL')}")
ax.set_ylabel(f"PC2, {evr[1]:.1%}: {NAMES[1].lower()}")
headline(fig, "Diagnosed patients sit further along PC1, but there is one cloud here,\nnot two groups")
finish(fig, "partD_scores.png", "using PC1 as one input to a risk score, not as a way to sort patients into types.",
       f"9,000 patients. The diagnosis only colours the points: PCA never saw it. These two axes hold {cum[1]:.1%} of the "
       f"variance, so {1 - cum[1]:.0%} of what separates patients is not on this page.\nDistances here agree with the full "
       f"24-column distances at Spearman {fid:.2f}: two dots close together may still be unlike each other.")

# ============================ what the answer depends on, one change at a time
b = np.polyfit(*df.loc[df.hba1c_pct.notna(), ["glucose_mgdl", "hba1c_pct"]].to_numpy().T, 1)
reg_fill = med.assign(hba1c_pct=df.hba1c_pct.fillna(b[1] + b[0] * df.glucose_mgdl))
cc = df[CORE24].dropna()
rows = [("this note: median fill, 9,000 rows", evr, comp)]
for lab, X in (("HbA1c by regression on glucose, 9,000 rows", reg_fill), (f"complete rows only, {len(cc):,}", cc)):
    _, c2, e2 = run(X)
    rows.append((lab, e2, c2))


def bends(e):
    """How sharply the scree bends after each component, in points."""
    d = -np.diff(e) * 100
    return d[:-1] - d[1:]


def k_elbow(e):
    return int(bends(e).argmax()) + 1


def tops(c, n=5):
    o = np.argsort(-np.abs(c))[:n]
    return ", ".join(f"{NICE[CORE24[j]]} {c[j]:+.2f}".replace("-", "−") for j in o)


lt = "\n".join(f"| **PC{i + 1}** | {evr[i]:.1%} | {tops(comp[i])} | **{NAMES[i]}** |" for i in range(4))
full = "\n".join("| " + NICE[c] + " | " + " | ".join(
    (f"**{comp[i][j]:+.2f}**" if abs(comp[i][j]) >= .25 else f"{comp[i][j]:+.2f}").replace("-", "−") for i in range(4)) + " |"
    for j, c in enumerate(CORE24))
for lab, e, c in rows:
    print("   ", lab, "| scree", (e[:6] * 100).round(1), "| bends", bends(e)[:5].round(2))
mb, rb = bends(rows[0][1]), bends(rows[1][1])
assert k_elbow(rows[1][1]) == 1 and abs(rb[0] - rb[3]) < .005           # the text below relies on this
sens = "\n".join(f"| {lab} | {e[0]:.1%} | {k_elbow(e)} | {int(np.searchsorted(np.cumsum(e), .95) + 1)} | {tops(c[0], 3)} |"
                 for lab, e, c in rows)
md = f"""# Task D · What the components are

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · Figures: [scree](partD_scree.png), [scores](partD_scores.png)

Written by `partD_pca.py`, so every number here comes from the run.

## D2 · The memo's "95% is a single factor"

I can reproduce it. On the 31 panel columns, centred but **not** scaled, PC1 holds **{ss['raw']['pc1_pct']}%** of the
variance and one component passes 95%. That component is `income_household_pkr`, loading 1.000.

Income has a standard deviation of {df.income_household_pkr.std():,.0f} rupees. Creatinine has one of
{df.creatinine_mgdl.std():.2f} mg/dL. PCA looks for variance, and variance has units, so it found the column with the
biggest numbers. Written in millions of rupees, the same incomes would almost vanish. **The 95% is a fact about how the
spreadsheet is written. It says nothing about patients.**

Standardise the same 31 columns and PC1 falls to **{evr31[0]:.2%}**, and it takes {k31[2]} components to reach 95%. Its two
largest loadings are then `glucose_mgdl` and `glucose_mmol`, {abs(top31[0][1]):.3f} each: one blood test voting twice
because it's in the file twice. That is why D3 drops the derived columns first.

## D3 · How many components

**I kept k = {K}, by the elbow rule.** The first four explain {evr[0]:.1%}, {evr[1]:.1%}, {evr[2]:.1%} and {evr[3]:.1%}; the
fifth drops to {evr[4]:.1%} and the rest tail off slowly.

The other rule, 95% of the variance, gives **k = {k95}**. That discards five columns out of 24 and leaves nineteen axes, most
of which nobody could name. I prefer four because each can be explained to a doctor. The price is stated: four components
keep {cum[3]:.0%} of the variance, so {1 - cum[3]:.0%} is gone. Task E measures what a model loses by it.

## The loadings

| | Variance | Five largest loadings | My name for it |
|---|---|---|---|
{lt}

- **PC1 is a contrast.** Sugar, weight and triglycerides go up while HDL, the "good" cholesterol, goes down. HDL's −0.35 is
  one of the biggest loadings on the axis. A high PC1 score means high sugar *and* low HDL.
- **PC3 is mixed.** Creatinine is a kidney marker and AST and ALT are liver enzymes, so the name says both.
- PCA was never told which tests belong together. These four groups match the four blocks in
  [partC_3.png](partC_3.png), which used the correlations directly.
- The sign of a component is arbitrary. I flipped each so that its largest loading is positive.

<details><summary>All 24 loadings (0.25 or more in bold)</summary>

| Column | PC1 | PC2 | PC3 | PC4 |
|---|---|---|---|---|
{full}

</details>

## Does the fill change the answer?

| Rows and fill | PC1 | Elbow k | 95% k | PC1's top three |
|---|---|---|---|---|
{sens}

Task B chose a regression fill for HbA1c. This note uses the median so that it can be checked against the brief's reference
run. The names and the 95% rule survive the switch. **The elbow rule doesn't.** It picks the sharpest bend in the scree, and
with the median the bend after PC4 is clearly sharper than the one after PC1, {mb[3]:.2f} points against {mb[0]:.2f}. With the
regression fill they tie at {rb[3]:.2f}, and the rule happens to hand the tie to PC1.

So k = 4 is my judgement as well as the rule's. One component would throw away three that have a clear meaning, and in both
runs everything after PC4 is flat. Anyone quoting this k should say which fill it came from.
"""
with open(os.path.join(HERE, "partD_loadings.md"), "w", encoding="utf-8") as fh:
    fh.write(md)
print("wrote partD_loadings.md")
