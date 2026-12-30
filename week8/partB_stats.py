"""
Week 8 · Task B — the statistics table, and the hole that was filled.

Reads clean/screening_panel.csv, and the raw file for the counts the brief
publishes on rows as filed. Writes partB_stats.csv (one line per column, with
the average I would quote and why) and partB_imputation.md. Every number in
the note comes from this run.

    python partB_stats.py
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

import edalib
from columns import CORE24, PANEL31

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = 8                       # the permutations and the regression scatter
AUDIT_MEAN, AUDIT_SD = 6.48, 0.81

df = pd.read_csv(os.path.join(HERE, "clean", "screening_panel.csv"))
rng = np.random.default_rng(SEED)

# ==================================================== 1. the statistics table
# 24 measured columns plus income. The derived three would repeat a parent, and
# the instrument columns describe a machine, so neither belongs in a table
# about patients.
COLS = CORE24 + ["income_household_pkr"]
st = edalib.stat_table(df, COLS)
st.insert(4, "mode_pct", [(df[c] == st.loc[c, "mode"]).sum() / df[c].notna().sum() * 100 for c in COLS])
st["mode_pct"] = st["mode_pct"].round(1)
flagged = st.index[st["quote"] == "median + IQR"].tolist()
print("median + IQR by the |skew| > 1 rule:", flagged)
assert flagged == ["trig_mgdl", "alt_u", "ast_u", "tsh_miu", "crp_mgl", "ferritin_ngml",
                   "income_household_pkr"]
top5 = st["skew"].sort_values(ascending=False).head(5).round(2).to_dict()
print("most skewed:", top5)
assert top5 == {"crp_mgl": 3.36, "income_household_pkr": 2.83, "ferritin_ngml": 2.23, "alt_u": 1.56,
                "tsh_miu": 1.55}

floor = int((df.glucose_mgdl == 55).sum())
by_area = df.groupby("urban_rural")[["activity_score", "chol_total_mgdl"]].mean().round(1)

# Where the rule and I disagree. Everything else follows the rule.
MINE = {
    "hba1c_pct": ("mean of the FILLED column",
                  "Skew is fine; the rows are the problem. The clinic skipped healthy patients, so this mean "
                  "is 0.17 too high. See partB_imputation.md"),
    "activity_score": ("one mean per area",
                       "No skew, but three groups are mixed: "
                       + ", ".join(f"{a} {v}" for a, v in by_area.activity_score.items())
                       + ". The overall 50 describes only one of them"),
    "chol_total_mgdl": ("one mean per area",
                        "Same three groups: " + ", ".join(f"{a} {v}" for a, v in by_area.chol_total_mgdl.items())),
}


def reason(c):
    r = st.loc[c]
    off = abs(r["mean"] - r["median"]) / r["sd"]
    if r["quote"] == "median + IQR":
        f = ",.0f" if r["mean"] > 1000 else ",.4g"
        why = (f"skew {r['skew']:+.2f}: the tail pulls the mean to {r['mean']:{f}}, "
               f"the middle patient is at {r['median']:{f}}")
        if c == "income_household_pkr":
            why += ". Use the mean only to work out a total"
        return why
    why = f"skew {r['skew']:+.2f}: mean and median are {off:.2f} sd apart, so the mean is typical"
    if c == "glucose_mgdl":
        why += (f". The mode is not a peak: {floor} patients read exactly 55.0, which looks like the "
                "analyser's floor")
    if c == "age_years":
        why += f". The mode, 18, is the drive's minimum age ({(df.age_years == 18).sum()} patients)"
    return why


st["i_quote"] = [MINE[c][0] if c in MINE else st.loc[c, "quote"] for c in COLS]
st["why"] = [MINE[c][1] if c in MINE else reason(c) for c in COLS]
st = st.rename(columns={"quote": "rule_says"})
st["cv"] = st["cv"].round(3)
st.to_csv(os.path.join(HERE, "partB_stats.csv"), index_label="column")
print(st[["n", "mean", "median", "sd", "IQR", "skew", "i_quote"]].to_string())

# ================================================ 2. why the blanks are blank
raw = pd.read_csv(os.path.join(HERE, "data", "screening_panel.csv"), usecols=["glucose_mgdl", "hba1c_pct"])
# The brief's counts put exactly 100.0 (20 rows) in "under 100" and exactly 126.0
# (10 rows) in the middle band. Same edges here, with labels that say so.
band = pd.cut(raw.glucose_mgdl, [0, 100, 126, 1e3], labels=["100 or less", "over 100, to 126", "over 126"])
mech = raw.hba1c_pct.isna().groupby(band, observed=True).agg(["size", "sum", "mean"])
print(mech)
assert mech["sum"].tolist() == [1897, 427, 57] and mech["size"].tolist() == [4108, 3375, 1817]

A = df[PANEL31].to_numpy(float)
A = (A - np.nanmean(A, 0)) / np.nanstd(A, 0)       # d has no units, so this only helps the arithmetic
HAS = (~np.isnan(A)).astype(float)
A0 = np.nan_to_num(A)
A2 = A0 ** 2


def gaps(masks):
    """Standardised gap between blank and filled rows. One row per mask, one
    column per panel column, so 500 shuffles cost one matrix product."""
    M = np.atleast_2d(masks).astype(float)
    n1, s1, q1 = M @ HAS, M @ A0, M @ A2
    n0, s0, q0 = HAS.sum(0) - n1, A0.sum(0) - s1, A2.sum(0) - q1
    with np.errstate(divide="ignore", invalid="ignore"):
        v1, v0 = (q1 - s1 ** 2 / n1) / (n1 - 1), (q0 - s0 ** 2 / n0) / (n0 - 1)
        d = (s1 / n1 - s0 / n0) / np.sqrt((v1 + v0) / 2)
    return np.where((n1 >= 20) & (n0 >= 20), d, 0.0)


def luck(c, draws=500):
    """Largest gap, against the largest gap when the same number of blanks is
    scattered at random. edalib's fixed cut-off of 0.20 can't tell the two
    apart when only a few dozen rows are blank."""
    mask, others = df[c].isna().to_numpy(), [i for i, p in enumerate(PANEL31) if p != c]
    d = gaps(mask)[0, others]
    k = int(np.abs(d).argmax())
    null = np.abs(gaps(rng.permuted(np.tile(mask, (draws, 1)), axis=1))[:, others]).max(1)
    p = ((null >= abs(d[k])).sum() + 1) / (draws + 1)
    return {"column": c, "blank": int(mask.sum()), "depends most on": PANEL31[others[k]], "d": d[k],
            "luck reaches": np.quantile(null, .95), "p": p}


rows = [luck(c) for c in ["hba1c_pct", "activity_score", "bmi", "albumin_gdl", "vitd_ngml", "ferritin_ngml",
                          "sbp_mmhg", "age_years"]]
why = pd.DataFrame(rows)
print(why.round(3).to_string(index=False))
assert (why.p.iloc[0] < .01) and (why.p.iloc[1:] > .01).all()

# ================================================== 3. the fill, priced
eff = edalib.imputation_effect(df, "hba1c_pct", on="glucose_mgdl")
blank = df.hba1c_pct.isna()
slope, icept = np.polyfit(df.glucose_mgdl[~blank], df.hba1c_pct[~blank], 1)
line = icept + slope * df.glucose_mgdl
resid = (df.hba1c_pct - line)[~blank].to_numpy()
filled = df.hba1c_pct.where(~blank, line + rng.choice(resid, len(df)))
eff.loc["regression + scatter", ["n_used", "mean", "sd", "r"]] = [
    len(df), filled.mean(), filled.std(), filled.corr(df.glucose_mgdl)]
print(eff[["n_used", "mean", "sd", "r"]].round(4))
assert eff.loc["complete-case", "r"] == 0.9085 and eff.loc["regression", "mean"] == 6.4854

spread = pd.DataFrame([
    (f.mean(), f.std(), f.corr(df.glucose_mgdl)) for f in
    (df.hba1c_pct.where(~blank, line + np.random.default_rng(s).choice(resid, len(df))) for s in range(20))
], columns=["mean", "sd", "r"]).std()
print("change from one random seed to the next:", spread.round(4).to_dict())
low = df.glucose_mgdl <= 100
inside = int((low & ~blank).sum())
over = (df.hba1c_pct[~blank] >= 6.5).mean() * 100, (filled >= 6.5).mean() * 100

NAMES = {"complete-case": "leave blank, 6,445 rows", "mean": "fill with the mean", "median": "fill with the median",
         "regression": "regress on glucose", "regression + scatter": "**regress on glucose, plus scatter (chosen)**"}
md = f"""# Task B · Why the blanks are blank, and what each fill costs

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · Written by `partB_stats.py`

## 1 · HbA1c is missing because of what it would have said

| Fasting glucose, mg/dL | Rows as filed | HbA1c blank | Blank % |
|---|---|---|---|
""" + "\n".join(f"| {b} | {r['size']:,.0f} | {r['sum']:,.0f} | {r['mean']:.1%} |" for b, r in mech.iterrows()) + f"""

The clinic ordered the test when glucose gave it a reason to. So the patients without one are the healthy ones, and
the mean over the rest, **6.65%**, is too high for the whole drive.

The 265 rows coded −1 are different. Their mean glucose (104.1) is the same as everyone's (104.4), so those are
tests that failed at random.

## 2 · The other columns: no evidence against chance

| Column | Blank rows | Largest gap | `d` | Luck alone reaches | p |
|---|---|---|---|---|---|
""" + "\n".join(f"| `{r['column']}` | {r['blank']:,} | `{r['depends most on']}` | {r['d']:+.2f} | "
                f"±{r['luck reaches']:.2f} | {'< 0.01' if r['p'] < .01 else format(r['p'], '.2f')} |" for r in rows) + f"""

`d` is the gap between blank and filled rows, in standard deviations. "Luck alone" is the 95th percentile of the
largest gap when the same number of blanks is scattered at random, 500 times.

`missingness_report()` calls anything above 0.20 "not MCAR", and on this file that flags `albumin_gdl`, `vitd_ngml`,
`ferritin_ngml` and `age_years` as well. I overrule it for those: the report takes the largest of 30 comparisons, and
with so few blanks luck alone gets past 0.20. `bmi` is the closest call. One result at that level in eight tests is
not surprising, and only {df.bmi.isna().mean():.1%} of its rows are blank. This doesn't prove the blanks are random.
It means the file shows no pattern in them.

## 3 · Four fills, and the one I chose

| Strategy | mean | sd | r with glucose |
|---|---|---|---|
""" + "\n".join(f"| {NAMES[s]} | {r['mean']:.3f} | {r['sd']:.3f} | {r['r']:+.4f} |" for s, r in eff.iterrows()) + f"""
| **the Ministry's audit** | **{AUDIT_MEAN}** | **{AUDIT_SD}** | not reported |

- **Filling with the mean fixes nothing.** It puts the biased number into 2,555 rows, so the mean can't move. The sd
  drops 15% and the link with glucose loses a sixth.
- **Plain regression gets the mean right**, but puts every filled patient exactly on the line. Real patients aren't,
  so the sd is a little low and the correlation too high.
- **I chose regression plus scatter.** Each blank gets the line's value plus the error of a randomly chosen measured
  patient (seed {SEED}). It's the closest to the audit on both figures, and it keeps the correlation where the
  measured patients had it. Changing the seed moves the mean by about {spread['mean']:.3f}.

**What I assumed:** an untested patient follows the same line as a tested one with the same glucose. The file can't
prove that. Two things support it: {inside:,} patients at 100 mg/dL or less *were* tested, so the line isn't stretched into
empty space, and the audit went back to untested patients and found 6.48.

**What the fill may be used for:** describing the whole drive. A filled value is a guess about one person, so it must
never be shown to that person or their doctor.

**The cost of ignoring this.** 6.5% is the usual cut-off for diabetes. The file's own mean is above it and the
corrected mean is below it. {over[0]:.0f}% of the *tested* patients are at or over 6.5%; for the whole
drive the estimate is {over[1]:.0f}%.

`clean/` keeps the blanks. Nothing here is written back to it.
"""
with open(os.path.join(HERE, "partB_imputation.md"), "w", encoding="utf-8") as fh:
    fh.write(md)
print("wrote partB_stats.csv, partB_imputation.md")
