"""
Week 8 · Task E — reduce, select, and report an honest number.

    E1  the column recorded after the diagnosis
    E2  selection against extraction, same rows, same folds
    E3  the memo's 66%, reproduced and then measured honestly

Every score is 5-fold stratified cross-validation. The fill, the scaler, the
selector and the PCA all sit inside the pipeline, except where the leak is
the thing being shown. Reads clean/, writes partE_note.md.

    python partE_reduce.py
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.feature_selection import SelectKBest, VarianceThreshold, f_classif
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

import edalib
from columns import AFTER, CORE24, LABEL, NICE, PANEL31, RANDOM

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = 0
FOLDS = StratifiedKFold(5, shuffle=True, random_state=SEED)

df = pd.read_csv(os.path.join(HERE, "clean", "screening_panel.csv"))
y = df[LABEL]
base = max(y.mean(), 1 - y.mean())
print(f"baseline, always say 'negative': accuracy {base:.4f}")
assert round(base, 4) == 0.7410


def score(X, *steps):
    """Mean accuracy, its spread over the folds, and AUC. Nothing is fitted
    outside the pipeline."""
    pipe = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), *steps,
                         LogisticRegression(max_iter=5000))
    r = cross_validate(pipe, X, y, cv=FOLDS, scoring=["accuracy", "roc_auc"])
    return r["test_accuracy"].mean(), r["test_accuracy"].std(ddof=1), r["test_roc_auc"].mean()


def near(got, want, tol=0.0006):
    """The brief kept 17 negative concentrations that Task A blanks, so the
    last decimal may differ."""
    assert abs(got - want) <= tol, (got, want)


# ================================================== E1 · the 'after' column
e1 = {"always say “negative”": (base, 0, .5),
      f"`{AFTER}` alone": score(df[[AFTER]]),
      "24 lab columns": score(df[CORE24]),
      f"24 lab columns + `{AFTER}`": score(df[CORE24 + [AFTER]])}
for (k, v), want in zip(e1.items(), (.7410, .9686, .8707, .9753)):
    print(f"E1 {k:<40} accuracy {v[0]:.4f}  AUC {v[2]:.4f}")
    near(v[0], want)
r_after, r_random = y.corr(df[AFTER]), y.corr(df[RANDOM])
print(f"   r with the diagnosis: {AFTER} {r_after:+.4f}, {RANDOM} {r_random:+.4f}")
assert (round(r_after, 4), round(r_random, 4)) == (0.9204, -0.0008)

# ========================================== E2 · selection and extraction
wide = df[PANEL31 + ["consent_flag"]]
wide = wide.fillna(wide.median())
vt_std = int((~VarianceThreshold(.01).fit(StandardScaler().fit_transform(wide)).get_support()).sum())
vt_raw = [c for c, keep in zip(wide, VarianceThreshold(.01).fit(wide).get_support()) if not keep]
partner = [p[:2] for p in edalib.twin_columns(df, PANEL31)["pairs"]]
kb31 = [c for c, k in zip(PANEL31, SelectKBest(f_classif, k=10).fit(wide[PANEL31], y).get_support()) if k]
kb24 = [c for c, k in zip(CORE24, SelectKBest(f_classif, k=10).fit(wide[CORE24], y).get_support()) if k]
print(f"E2 VarianceThreshold: standardised drops {vt_std}, raw drops {vt_raw} (variance {wide.consent_flag.var():.6f})")
print("   correlation filter partners", partner, "\n   k best of 31", kb31, "\n   k best of 24", kb24)
assert vt_std == 0 and vt_raw == ["consent_flag"]
assert {"glucose_mgdl", "glucose_mmol"} <= set(kb31)

e2 = {"All 24 columns": e1["24 lab columns"],
      "**SelectKBest, 10 real columns**": score(df[CORE24], SelectKBest(f_classif, k=10)),
      "LDA, 1 component": score(df[CORE24], LinearDiscriminantAnalysis(n_components=1))}
for k, tag in ((2, ""), (4, " (the elbow)"), (6, ""), (10, ""), (19, " (the 95% rule)"), (24, "")):
    e2[f"PCA, k = {k}{tag}"] = score(df[CORE24], PCA(k))
for (k, v), want in zip(e2.items(), (.8707, .8708, .8701, .8360, .8537, .8613, .8656, .8686, .8708)):
    print(f"E2 {k:<34} accuracy {v[0]:.4f} ± {v[1]:.4f}  AUC {v[2]:.4f}")
    near(v[0], want)
fold_sd = np.mean([v[1] for v in e2.values()])

# What my own fills and scaling would have cost, had I fitted them on all rows.
Z = wide[CORE24]
Z = (Z - Z.mean()) / Z.std(ddof=1)
outside = cross_validate(LogisticRegression(max_iter=5000), Z, y, cv=FOLDS)["test_score"].mean()
print(f"fill and scale fitted on all rows first: {outside:.4f} against {e2['All 24 columns'][0]:.4f} inside the pipeline")

# ========================================================= E3 · the memo's 66%
filled = df[PANEL31].fillna(df[PANEL31].median())
arm = df[RANDOM].to_numpy()
pilot = (df.cohort == "pilot").to_numpy()
small = edalib.honest_vs_leaked(filled[pilot], arm[pilot], k=10)
plain = edalib.honest_vs_leaked(filled[pilot], arm[pilot], k=8, interactions=False)
full = edalib.honest_vs_leaked(filled, arm, k=10)
for tag, r in (("pilot, 496 products", small), ("pilot, no products", plain), ("all 9,000", full)):
    print(f"E3 {tag:<20} honest {r['honest_mean']:.4f} (sd {r['honest_sd']:.4f}), leaked {r['leaked_mean']:.4f} "
          f"(sd {r['leaked_sd']:.4f}), gap {r['gap']:+.4f}, chance {r['chance']:.4f}")
assert (small["n"], small["p_expanded"], small["chance"]) == (200, 496, .525)
assert (small["honest_mean"], small["leaked_mean"], small["gap"]) == (.5275, .6610, .1335)
near(plain["honest_mean"], .4845, .003), near(plain["leaked_mean"], .5580, .003)


def lucky_r(X, lab, k=10):
    """|r| with the label of the k products that SelectKBest picks."""
    W = PolynomialFeatures(2, interaction_only=True, include_bias=False).fit_transform(StandardScaler().fit_transform(X))
    r = np.abs(StandardScaler().fit_transform(W).T @ StandardScaler().fit_transform(lab[:, None].astype(float)))[:, 0] / len(lab)
    return np.sort(r)[-k:].mean(), r.mean()


top_small, all_small = lucky_r(filled[pilot], arm[pilot])
top_full, _ = lucky_r(filled, arm)
print(f"   mean |r| of the ten winners: {top_small:.3f} at n = 200, {top_full:.3f} at n = 9,000")

# ================================================================= the note
pct = lambda v: f"{v:.4f}"
e1_rows = "\n".join(f"| {k} | {v[0]:.4f} | {v[2]:.4f} |" for k, v in e1.items())
e2_rows = "\n".join(f"| {k} | {v[0]:.4f} | {v[2]:.4f} |" for k, v in e2.items())
kb = e2["**SelectKBest, 10 real columns**"]
el = e2["PCA, k = 4 (the elbow)"]
md = f"""# Task E · Reduce, select, and an honest number

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · Written by `partE_reduce.py`

All scores are 5-fold stratified cross-validation (seed {SEED}), with every learned step inside the pipeline unless the row
says "leaked". The baseline is always saying "negative", which is right {base:.1%} of the time.

## E1 · The column that must not be there

| Inputs | Accuracy | AUC |
|---|---|---|
{e1_rows}

`{AFTER}` is one 0/1 column, and it beats the whole lab panel. That is a warning sign, not a success. The pharmacy hands
out medication **after** the clinician has decided, so the column records the decision. A model that uses it reports that
the pharmacy and the clinician agreed, which the Ministry already knew. The model is supposed to flag someone when their blood
results arrive, and at that moment this column is empty for everyone. It is the most dangerous column in the file because it
looks like the best one: nothing would seem wrong until the model met a real new patient. I removed it. The honest figure is
**{e1['24 lab columns'][0]:.3f}** accuracy against a baseline of {base:.3f}.

## E2 · Choosing columns, or mixing them

**Two filters that mislead.**

- `VarianceThreshold(0.01)` drops **{vt_std}** columns from standardised data, because every variance is 1. On raw data it
  drops only `{vt_raw[0]}` (variance {wide.consent_flag.var():.6f}). It would also drop any useful column written in small
  units, so it measures units and not usefulness. I used `constant_columns()` instead, which has no units.
- `SelectKBest` over all 31 columns keeps **both** `glucose_mgdl` and `glucose_mmol`. It scores each column alone, so it can't
  see that they are the same test. The correlation filter at 0.95 does catch them.

| Model | Accuracy | AUC |
|---|---|---|
{e2_rows}

Accuracy moves by about ±{fold_sd:.3f} from fold to fold, so differences in the third or fourth decimal mean nothing.

**My recommendation: choose columns. Use the ten that `SelectKBest` keeps:** {", ".join(NICE[c] for c in kb24)}.

- Ten real columns score the same as all 24 ({kb[0]:.3f} against {e2['All 24 columns'][0]:.3f}), and the Ministry can stop paying for
  the other tests *for this purpose*. PCA saves no tests: every component needs all 24 measured first.
- The 95% rule is a poor buy. Nineteen components score {e2['PCA, k = 19 (the 95% rule)'][0]:.3f} and no one can name them.
- The elbow is a better buy than the rule: four numbers reach {el[0]:.3f}, {el[0] / e2['All 24 columns'][0]:.0%} of the full accuracy.
  I would use those four to *describe* patients, not to screen them.
- LDA matches the full model with **one** number ({e2['LDA, 1 component'][0]:.3f}). It was told the diagnosis and looked for the direction that
  separates it. PCA looks for spread, and never sees the diagnosis.

**When mixing would win.** Here the signal sits in a few columns that a doctor can read. Extraction would win if it were spread
thinly over many noisy, overlapping columns (spectra, images, sensor traces), if there were more columns than patients, or if
nobody needed to know what each input means.

I drew no t-SNE. Nothing here needed one, and its gaps and cluster sizes can't be read as evidence.

## E3 · The memo's 66%

`{RANDOM}` was set by a random number generator, so nothing should predict it. On the 200 pilot patients, chance is
{small['chance']:.4f}.

| Setup | Honest | Leaked | Gap |
|---|---|---|---|
| Pilot, 31 columns → 496 products, best 10 | **{small['honest_mean']:.4f}** (sd {small['honest_sd']:.4f}) | {small['leaked_mean']:.4f} (sd {small['leaked_sd']:.4f}) | **+{small['gap']:.4f}** |
| Pilot, no products, best 8 | {plain['honest_mean']:.4f} | {plain['leaked_mean']:.4f} | +{plain['gap']:.4f} |
| All 9,000 patients, same setup as row 1 | {full['honest_mean']:.4f} | {full['leaked_mean']:.4f} | +{full['gap']:.4f} |

The memo's 66% is the leaked number. The honest one is {small['honest_mean']:.4f}: a coin toss. **There is no evidence that the
two questionnaires were given out unevenly.**

1. **Where the 13 points came from.** `SelectKBest` saw all 200 labels and kept the ten products that happened to line up with
   them best. In 200 patients pure noise lines up a little (mean |r| {all_small:.2f}), and the best ten of 496 line up more (mean
   |r| {top_small:.2f}). They were picked *because* they fit those rows, including every row later used as a test, so testing on
   those rows had to beat chance.
2. **Why the gap shrinks with more data.** Chance alignment fades as the sample grows: the ten winners average |r|
   {top_full:.2f} at 9,000 patients. The gap falls to {full['gap'] / small['gap']:.0%} of its size at 200. The uncomfortable part is that the leak is
   largest when the sample is smallest, which is exactly when I would most want to believe a good number.
3. **What would catch it in the code.** Look for any `.fit()` or `.fit_transform()` that touches the full table before the split,
   above all one that is also given `y`. The habit that makes the mistake impossible is to put every learned step in one
   `Pipeline` and give `cross_val_score` the untouched data.

## My own Tasks B–D, under the same test

Every fill, scale and PCA in Tasks A–D was fitted on all 9,000 patients. If the Ministry asked me to predict `{LABEL}` tomorrow:

- **These would move inside the pipeline, because they learn something from the rows:** the median fill, the HbA1c regression
  (its slope, intercept and scatter), the means and sds used to standardise, the PCA axes, the choice of k = 4, and the choice of
  ten columns above. The ten were listed using all rows; the {kb[0]:.4f} beside them was not, because each fold chose its own ten.
- **These can stay where they are, because they are fixed rules that learn nothing:** removing duplicates, repairing spellings and
  dates, turning codes into blanks, and the range limits for BMI and blood pressure. They would treat one new patient exactly as they
  treated the file. Leaving out derived columns and `{AFTER}` came from the dictionary, not from a score.
- **These were only descriptive, and claim nothing about new patients:** the statistics table, the blanks analysis, the four figures,
  and the PCA scree and names.

The size of the risk differs too. Filling and scaling on all rows first gives {outside:.4f} against {e2['All 24 columns'][0]:.4f} inside the
pipeline, which is nothing, because neither step looks at the diagnosis. The selector does, and it cost 13 points. I would still put
all of them inside: it takes one line and there is then nothing to argue about.
"""
with open(os.path.join(HERE, "partE_note.md"), "w", encoding="utf-8") as fh:
    fh.write(md)
print("wrote partE_note.md")
