"""
Week 9 · Task A — look at X before solving anything.

    A1  audit_design() on three matrices
    A2  the dummy trap
    A3  what may enter X, and the scale spread

Nothing is fitted here except the one check that three cost columns are the
target. Prints the audit and saves it as partA_audit.txt; writes partA_rules.md.

    python partA_design.py
"""
from __future__ import annotations

import contextlib
import io

import numpy as np

import edalib
import mylib as m
import reglib
from common import AFTER, CLINICAL, COMPONENTS, COST, MEASURED, cost_matrix, costs, minus, path, screening, write

df, scr = costs(), screening()
y = df[COST].to_numpy(float)
X1, n1 = cost_matrix(df)
X2, n2 = cost_matrix(df, drop_first=False)
X3, n3 = reglib.design_matrix(df, COMPONENTS)


def show(title, X, names):
    a = m.audit_design(X, names)
    print(f"\n{title}")
    print(f"  shape {a['n']} x {a['p']},  rank {a['rank']}" + (f",  DEFICIENT by {a['deficiency']}" if a["deficiency"] else ""))
    print(f"  cond(X)    {a['cond_X']:.4e}   costs {min(a['digits_X'], 16):.1f} of ~16 digits")
    print(f"  cond(X'X)  {a['cond_XtX']:.4e}   costs {min(a['digits_XtX'], 16):.1f} of ~16 digits")
    print(f"  constant columns {a['constant']},  columns with a NaN {a['has_nan'] or 'none'}")
    for d in a["dependent"]:
        print(f"  dependent set: {d}")
    with contextlib.redirect_stdout(io.StringIO()):
        r = reglib.condition_report(X, names, verbose=False)
    assert (a["rank"], a["deficiency"]) == (r["rank"], r["deficiency"])
    assert a["deficiency"] or np.isclose(a["cond_X"], r["cond_X"])
    return a


buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    print("Week 9 · Task A · design-matrix audit")
    print("\nThe two files, before any column is chosen")
    for name, d in (("clinic_costs", df), ("screening_outcomes", scr)):
        print(f"  {name:<20} {len(d):,} rows, blanks {int(d.isna().sum().sum())}, repeated rows {int(d.duplicated().sum())}, "
              f"repeated patients {int(d.patient_id.duplicated().sum())}")
    num = scr[CLINICAL + [AFTER]]
    print(f"  no operator codes: lowest value in any numeric column is {min(df[MEASURED + COMPONENTS].min().min(), num.min().min()):g}")
    capped = int((df.severity_index == 10).sum())
    print(f"  severity_index is exactly 10.00 for {capped} patients: the scale has a ceiling")

    a1 = show("Matrix 1: nine measured columns, intercept, region with one level dropped", X1, n1)
    a2 = show("Matrix 2: the same with all four region columns", X2, n2)
    a3 = show("Matrix 3: intercept and the three cost components", X3, n3)

    r2_parts = m.r2(y, X3 @ m.ols_qr(X3, y))
    gap = (df[COMPONENTS].sum(axis=1) - df[COST]).abs().max()
    print(f"\n  R2 of {COST} on the three components: {r2_parts:.10f};  largest gap between their sum and it: {gap:g} PKR")

    print("\nDoes Week 8's twin_columns() find the dummy trap?")
    dummies = [c for c in n2 if c.startswith("region=")]
    pairs = np.corrcoef(X2[:, [n2.index(c) for c in dummies]].T)[np.triu_indices(4, 1)]
    import pandas as pd
    found = edalib.twin_columns(pd.DataFrame(X2, columns=n2), dummies)["pairs"]
    print(f"  pairs above 0.95: {found or 'none'}.  Correlations between the four: {pairs.min():.2f} to {pairs.max():.2f}")

    print("\nWhat inv(X'X) does on Matrix 2")
    G = X2.T @ X2
    Z = np.linalg.inv(G)
    off = np.abs(Z @ G - np.eye(len(G))).max()
    print(f"  raised nothing. Largest entry {np.abs(Z).max():.2e}. inv(X'X) times X'X should be I; it misses by up to {off:,.0f}")

    print("\nScale spread, sample sd")
    sd = df[MEASURED].std(ddof=1).sort_values()
    for c, v in sd.items():
        print(f"  {c:<22}{v:>14,.4f}")
    ratio_bmi, ratio_all = sd["income_household_pkr"] / sd["bmi"], sd.iloc[-1] / sd.iloc[0]
    print(f"  income to bmi {ratio_bmi:,.0f}x;  widest to narrowest ({sd.index[-1]} to {sd.index[0]}) {ratio_all:,.0f}x")

    print("\nR2 of the target on each column alone")
    solo = {}
    for c in MEASURED + COMPONENTS:
        Xc = np.column_stack([np.ones(len(df)), df[c]])
        solo[c] = m.r2(y, Xc @ m.ols_qr(Xc, y))
    for c, v in sorted(solo.items(), key=lambda t: -t[1]):
        print(f"  {c:<22}{v:>8.3f}" + ("   part of the target" if c in COMPONENTS else ""))

    cs = reglib.CheckSet("Published checkpoints, Task A")
    cs.check("Matrix 1 shape and rank", [a1["n"], a1["p"], a1["rank"]], [1400, 13, 13])
    cs.check("Matrix 1 cond(X)", a1["cond_X"], 2.5180e6, tol=50)
    cs.check("Matrix 2 shape and rank", [a2["n"], a2["p"], a2["rank"]], [1400, 14, 13])
    cs.check("Matrix 3 rank", a3["rank"], 4)
    cs.check("Matrix 3 R2", r2_parts, 1.0, tol=1e-10)
    cs.check("sd of income", sd["income_household_pkr"], 248695.00, tol=0.01)
    cs.check("sd of bmi", sd["bmi"], 4.6900, tol=1e-4)
    cs.check("income sd over bmi sd", ratio_bmi, 53027, tol=1)
    ok = cs.report()
    print(f"  Matrix 2 cond(X): published 2.4535e+21, here {a2['cond_X']:.4e}. Both only mean 'infinite': the smallest")
    print("  singular value is rounding error, so its size depends on the machine.")
print(buf.getvalue())
write("partA_audit.txt", buf.getvalue())
assert ok and a2["cond_X"] > 1e16

write("partA_rules.md", minus(f"""# Task A · What may enter X

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · Written by `partA_design.py`, numbers in [partA_audit.txt](partA_audit.txt)

## The three matrices

| | Shape | Rank | cond(X) | cond(X′X) | Safe to invert? |
|---|---|---|---|---|---|
| 1 · measured columns, one region dropped | {a1['n']} × {a1['p']} | {a1['rank']} | {a1['cond_X']:.3e} | {a1['cond_XtX']:.2e} | Yes, but X′X costs {a1['digits_XtX']:.0f} of 16 digits |
| 2 · all four regions | {a2['n']} × {a2['p']} | **{a2['rank']}** | {a2['cond_X']:.2e} | beyond float64 | **No** |
| 3 · the cost components | {a3['n']} × {a3['p']} | {a3['rank']} | {a3['cond_X']:.2e} | {a3['cond_XtX']:.2e} | Yes, and it is still not a model |

## The dummy trap

The dependent set, read from the SVD:

    {a2['dependent'][0]}

Every patient lives in exactly one region, so the four columns add up to the column of ones.

**What does `inv(X′X)` do here?** It returns a matrix. No error, no warning. Its largest entry is {np.abs(Z).max():.1e}, and multiplied by
X′X it should give the identity but misses by up to {off:,.0f}. Nothing stopped me because `inv()` only raises when a pivot is *exactly*
zero. Rounding leaves something tiny there instead, and dividing by something tiny gives something huge.

**Why Week 8's `twin_columns()` misses it.** It compares two columns at a time. The four region columns correlate at only
{pairs.min():.2f} to {pairs.max():.2f} with one another. The dependency needs all four and the intercept together, and only the SVD looks at
them all at once.

**The fix I use everywhere:** drop one region. East becomes the baseline, and each region coefficient then reads "compared with East".

## The rule

1. **No part of the target.** If a column is a piece of what I'm predicting, it stays out, alone or with its siblings.
   The three cost components add up to `{COST}` on all {len(df):,} rows, which is why Matrix 3 has an R² of exactly 1.
2. **No column that is arithmetic on others already in X.** Keep the parent or the child, never both, and drop one level of every
   category. The rank is checked after every change to X.
3. **Nothing recorded after the target.** `{AFTER}` is issued because of the diagnosis, so it doesn't exist when a prediction is needed.
4. **If nobody wrote the `kind` down, I ask one question: at the moment I need the prediction, would this value already exist, and
   would it be the same if the outcome were different?** If I can't answer, it stays out until someone who collected the data can.

Two tests help with an unlabelled column, but neither settles it. The rank finds exact arithmetic. An R² close to 1 finds a copied
target. But one component alone gives an R² of only {solo['cost_outpatient_pkr']:.2f}, while the perfectly honest `severity_index` gives {solo['severity_index']:.2f}. A high score
doesn't convict a column, and an ordinary one doesn't clear it.

## The scale spread

The standard deviation is {sd['income_household_pkr']:,.0f} for income and {sd['bmi']:.2f} for BMI, a ratio of **{ratio_bmi:,.0f}×**. The brief calls that
"widest to narrowest", but the narrowest column is `{sd.index[0]}` at {sd.iloc[0]:.2f}, so the full spread is **{ratio_all:,.0f}×**. Task B shows what
that does to gradient descent.

## Also noticed

`severity_index` is exactly 10.00 for {capped} patients. The scale stops there, so those patients may differ more than the number shows.
No row was dropped for it.
"""))
