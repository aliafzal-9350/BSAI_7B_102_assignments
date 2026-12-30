"""
Week 9 · Task E — the number to quote for the screening model.

    E1  the confusion matrix at 0.50, beside the model that does nothing
    E2  ROC and AUC, on ten patients by hand and then three ways on 720
    E3  a threshold chosen from the two costs, and the leaked column priced

Fitted on the published 1,680 training rows by my own Newton solver; every
metric is from mylib.py. sklearn is called once, for the AUC oracle that E2
asks for. Writes five figures and partE_note.md.

    python partE_honest.py
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import mylib as m
import reglib
import vizlib
from common import AFTER, CLINICAL, P, finish, headline, minus, screen_matrix, screening, write

COST_FP, COST_FN = 4_000, 180_000          # PKR: a confirmatory test, a missed diagnosis
RULE = COST_FP / (COST_FP + COST_FN)       # flag when p * COST_FN > (1 - p) * COST_FP

vizlib.style_defaults()
cs = reglib.CheckSet("Published checkpoints, Task E")
METRICS = {"accuracy": m.accuracy, "precision": m.precision, "recall": m.recall, "F1": m.f1, "specificity": m.specificity}


def scores(c):
    return {k: f(*c) for k, f in METRICS.items()}


def money(c):
    return m.expected_cost(*c, COST_FP, COST_FN)


# ================================================================ the model
df = screening()
y = df.diagnosis.to_numpy(int)
X, names = screen_matrix(df)
train, test = m.split_rows(len(df))
audit = m.audit_design(X[train], names)
print(f"  X: {audit['n']} x {audit['p']}, rank {audit['rank']}, cond(X) {audit['cond_X']:.3e}")
assert audit["deficiency"] == 0
beta, _, _ = m.irls(X[train], y[train].astype(float))
p_all = m.sigmoid(X @ beta)
p, yt = p_all[test], y[test]
n, n1 = len(yt), int(yt.sum())
base_rate = n1 / n

# ============================================================== E1 · metrics
half = m.confusion(yt, p >= .5)
nobody = m.confusion(yt, np.zeros(n, bool))
s_half = scores(half)
cs.check("test prevalence", base_rate, .076389)
cs.check("accuracy of calling everyone clear", m.accuracy(*nobody), .923611)
cs.check("t = 0.50: TP, FN, FP, TN", half, [1, 54, 5, 660])
cs.check("t = 0.50: accuracy, precision, recall", [s_half[k] for k in ("accuracy", "precision", "recall")], [.918056, .166667, .018182])
cs.check("t = 0.50: F1, specificity", [s_half["F1"], s_half["specificity"]], [.032787, .992481])

# ============================================================= E2 · ROC, AUC
ten = df.set_index(df.columns[0]).index.get_indexer(
    ["Q00005", "Q01578", "Q00204", "Q00841", "Q00444", "Q00678", "Q00484", "Q00250", "Q00641", "Q01644"])
cs.check("ten patients: p", p_all[ten], [.600578, .557679, .212158, .123537, .114367, .074773, .061313, .032861, .016037, .004317])
assert np.isin(ten, test).all()
a10, w10, k10 = m.auc_pairs(y[ten], p_all[ten])
cs.check("ten patients: concordant pairs, AUC", [w10, k10, a10], [16, 25, .64])
fpr, tpr = m.roc_points(yt, p)
trap = m.auc_trapezoid(fpr, tpr)
pairs, won, total = m.auc_pairs(yt, p)
from sklearn.metrics import roc_auc_score  # noqa: E402  the oracle E2 asks for, used for nothing else
oracle = roc_auc_score(yt, p)
cs.check("distinct thresholds", len(fpr), 721)
cs.check("AUC: trapezoid, pairs, sklearn", [trap, pairs, oracle], [.73834586] * 3, tol=5e-9)
rec, prec = m.pr_points(yt, p)
ap = m.average_precision(rec, prec)

# ============================================================ E3 · threshold
grid = {t: m.confusion(yt, p >= t) for t in (.05, .10, .15, .20, .30, .50, .70, .90)}
published = {.05: (50, 5, 392, 273), .10: (37, 18, 195, 470), .15: (22, 33, 115, 550), .20: (14, 41, 65, 600),
             .30: (8, 47, 22, 643), .50: (1, 54, 5, 660), .70: (0, 55, 0, 665), .90: (0, 55, 0, 665)}
cs.check("eight thresholds: TP, FN, FP, TN", np.array(list(grid.values())), np.array(list(published.values())))
cs.check("best F1 of the eight, and where", [max(m.f1(*c) for c in grid.values()), max(grid, key=lambda t: m.f1(*grid[t]))], [.257840, .10])
chosen = m.confusion(yt, p >= RULE)
everybody = m.confusion(yt, np.ones(n, bool))
p_tr, y_tr = p_all[train], y[train]
fine = np.round(np.arange(.001, .9005, .001), 3)
cost_train = np.array([money(m.confusion(y_tr, p_tr >= t)) for t in fine])
cost_test = np.array([money(m.confusion(yt, p >= t)) for t in fine])
t_train, t_peek = fine[cost_train.argmin()], fine[cost_test.argmin()]
print(f"  cost rule t = {RULE:.4f}: {chosen} costs {money(chosen):,}; cheapest on training rows t = {t_train}, "
      f"on test rows t = {t_peek} ({cost_test.min():,}, not used)")

# =============================================================== E3 · leak
XL, names_l = screen_matrix(df, extra=[AFTER])
assert m.audit_design(XL[train], names_l)["deficiency"] == 0
bl, _, _ = m.irls(XL[train], y[train].astype(float))
j = names_l.index(AFTER)
pl = m.sigmoid(XL[test] @ bl)
leak = m.confusion(yt, pl >= .5)
auc_l = m.auc_pairs(yt, pl)[0]
cs.check("leak: accuracy, F1, AUC", [m.accuracy(*leak), m.f1(*leak), auc_l], [.966667, .796610, .968530])
cs.check("leak: beta", bl[j], 6.42007, tol=6e-6)
cs.check("leak: odds ratio", np.exp(bl[j]), 614.05, tol=.006)
empty = XL[test].copy()                    # the day it is used: nobody has been given anything yet
empty[:, j] = 0
pd0 = m.sigmoid(empty @ bl)
live = m.confusion(yt, pd0 >= .5)
live_rule = m.confusion(yt, pd0 >= RULE)
alone = pd.Series({c: max(a := m.auc_pairs(y[train], df[c].to_numpy(float)[train])[0], 1 - a) for c in CLINICAL + [AFTER]}).sort_values(ascending=False)
print("  one column at a time, AUC on training rows:", alone.round(3).to_dict())
print(f"  leaked model at 0.5: {leak}; with the column empty: {live}; at the cost rule, empty: {live_rule}, {money(live_rule):,}")
assert money(chosen) == money(grid[.05]) and chosen[1] + 4 == grid[.05][1] and chosen[2] - 180 == grid[.05][2]    # said in the note
cross = pd.crosstab(df[AFTER], df.diagnosis)

# =================================================================== figures
bal = f"{n} test patients, {n1} diagnosed ({base_rate:.1%})"
fit = "Fitted on 1,680 other rows by Newton's method."

fig, axes = plt.subplots(1, 2, figsize=(10.4, 4.5))
fig.subplots_adjust(left=0.115, right=0.985, top=0.76, bottom=0.08, wspace=0.42)
for ax, c, t in ((axes[0], half, "t = 0.50, the library's default"), (axes[1], chosen, f"t = {RULE:.4f}, from the two costs")):
    reglib.confusion_plot(ax, *c)
    ax.set_title(f"{t}\naccuracy {m.accuracy(*c):.1%}, cost of mistakes {money(c) / 1e6:.2f} million PKR", fontsize=10, loc="left")
headline(fig, f"The memo's \"91.8% accurate\" model finds {half[0]} of {n1} diagnosed patients.\nMoving the threshold finds {chosen[0]}, and accuracy collapses")
finish(fig, "partE_confusion.png", "not using accuracy to judge this model.",
       f"{bal}. Calling everyone clear scores {m.accuracy(*nobody):.1%}. Rows are the truth and columns the prediction, with diagnosed first:\n"
       f"the opposite order from sklearn.metrics.confusion_matrix, which puts the negatives first. {fit}")

fig, ax = plt.subplots(figsize=(6.9, 6.0))
fig.subplots_adjust(left=0.105, right=0.98, top=0.85, bottom=0.10)
reglib.roc_plot(ax, fpr, tpr, trap, label="honest model", points=False)
ax.set_ylim(-.02, 1.09)
for c, t, dx, dy in ((half, "t = 0.50", .03, -.012), (chosen, f"t = {RULE:.4f} (chosen)", .115, .048)):
    ax.plot(1 - m.specificity(*c), m.recall(*c), "o", ms=9, mfc=P["highlight"], mec="white", mew=1.4, zorder=6)
    ax.text(1 - m.specificity(*c) + dx, m.recall(*c) + dy, f"{t}: {c[0]} of {n1} found", fontsize=9, color=P["ink"], ha="left" if c is half else "right")
ax.set_xlabel("false positive rate: share of clear patients who are flagged")
ax.set_ylabel("recall: share of diagnosed patients who are flagged")
headline(fig, f"A diagnosed patient outscores a clear one {trap:.0%} of the time.\nThat is real but moderate ranking")
finish(fig, "partE_roc.png", "using the score to rank patients, with care.",
       f"{bal}. {len(fpr)} thresholds, straight lines between them.\nDashed: chance, AUC 0.5. {fit}")

fig, ax = plt.subplots(figsize=(6.9, 5.6))
fig.subplots_adjust(left=0.105, right=0.98, top=0.84, bottom=0.105)
reglib.pr_plot(ax, rec, prec, baseline=base_rate, ap=ap, label="honest model")
ax.plot(m.recall(*chosen), m.precision(*chosen), "o", ms=9, mfc=P["highlight"], mec="white", mew=1.4, zorder=6)
ax.annotate(f"chosen, t = {RULE:.4f}:\n1 in {1 / m.precision(*chosen):.0f} flagged is diagnosed", (m.recall(*chosen), m.precision(*chosen)),
            xytext=(.97, .27), fontsize=9, color=P["ink"], ha="right", arrowprops=dict(arrowstyle="-", color=P["ink_soft"], lw=1, shrinkB=6))
ax.set_xlabel("recall: share of diagnosed patients who are flagged")
ax.set_ylabel("precision: share of flagged patients who are diagnosed")
headline(fig, "Most flags are false alarms at every useful threshold,\nbecause only 1 patient in 13 is diagnosed")
finish(fig, "partE_pr.png", "treating a flag as a reason for a cheap test, never as a diagnosis.",
       f"{bal}. AP is the area as steps. The dashed baseline is the positive rate, not 0.5. The jumps at the left are\nthe first few patients in the ranking. {fit}")

fig, ax = plt.subplots(figsize=(6.9, 5.8))
fig.subplots_adjust(left=0.105, right=0.98, top=0.84, bottom=0.105)
cal = reglib.calibration_plot(ax, p, yt, bins=10)
top = cal.iloc[-1]
ax.set_xlim(-.008, .4), ax.set_ylim(-.008, .4)
ax.annotate(f"top tenth: says {top.mean_p:.0%},\n{top.observed:.0%} happened", (top.mean_p, top.observed), xytext=(.385, .115),
            fontsize=9, color=P["ink"], ha="right", arrowprops=dict(arrowstyle="-", color=P["ink_soft"], lw=1, shrinkB=6))
headline(fig, f"The riskiest tenth are told {top.mean_p:.0%}, and {top.observed:.0%} are diagnosed.\nThe model ranks better than it measures")
finish(fig, "partE_calibration.png", "not quoting a patient their probability from this model.",
       f"{bal}. Ten equal groups of {int(cal.n.min())}, by predicted probability; both axes stop at 0.4. Below the dashed line\n"
       f"the model overstates the risk. The probabilities add up to {p.sum():.1f} patients, and {n1} were diagnosed. {fit}")

fig, axes = plt.subplots(2, 1, figsize=(8.8, 7.4), sharex=True, gridspec_kw=dict(height_ratios=(1.25, 1)))
fig.subplots_adjust(left=0.10, right=0.975, top=0.87, bottom=0.075, hspace=0.20)
g = np.geomspace(.005, .9, 500)
conf = [m.confusion(yt, p >= t) for t in g]
ax = axes[0]
curves = {k: [METRICS[k](*c) for c in conf] for k in ("accuracy", "precision", "recall", "F1")}
reglib.threshold_plot(ax, g, curves, chosen=RULE)
ax.get_legend().remove()
for k, x, h in (("accuracy", .059, .605), ("recall", .077, .80), ("F1", .078, .275), ("precision", .30, .405)):
    ax.text(x, h, k, fontsize=9.5, fontweight="bold", color=P["ink"], va="center", ha="left" if k == "recall" else "right" if k == "accuracy" else "center")
for line, k in zip(ax.lines, curves):
    ax.plot(.5, METRICS[k](*half), "o", ms=5, color=line.get_color(), mec="white", mew=1, zorder=5)
ax.axhline(m.accuracy(*nobody), color=P["ink_soft"], lw=1, ls=":")
ax.text(.88, m.accuracy(*nobody) + .012, "accuracy of calling everyone clear", fontsize=8.5, color=P["ink_soft"], va="bottom", ha="right")
ax.text(RULE * 1.05, .74, f"chosen\nt = {RULE:.4f}", fontsize=9, fontweight="bold", color=P["ink"])
ax.set_ylabel("metric"), ax.set_xlabel("")
ax.set_title("What each threshold scores", fontsize=10.5, loc="left")
ax = axes[1]
ax.plot(g, [money(c) / 1e6 for c in conf], color=P["highlight"], lw=2.2)
ax.axvline(RULE, ls="--", lw=1.5, color="#222222")
ax.plot(RULE, money(chosen) / 1e6, "o", ms=8, color=P["highlight"], mec="white", mew=1.4, zorder=5)
ax.text(RULE * 1.07, money(chosen) / 1e6 - .55, f"{money(chosen) / 1e6:.2f} million", fontsize=9, color=P["ink"], va="top")
ax.plot(.5, money(half) / 1e6, "o", ms=8, color=P["highlight"], mec="white", mew=1.4, zorder=5)
ax.text(.47, money(half) / 1e6 + .25, f"t = 0.50: {money(half) / 1e6:.2f} million", fontsize=9, color=P["ink"], va="bottom", ha="right")
ax.set_ylim(0, 11.2)
ax.set_xscale("log")
ax.set_xticks([.005, .01, .02, .05, .1, .2, .5, .9], ["0.005", "0.01", "0.02", "0.05", "0.1", "0.2", "0.5", "0.9"])
ax.minorticks_off()
ax.set_xlim(.005, .9)
ax.set_ylabel("cost of mistakes,\nmillion PKR"), ax.set_xlabel("threshold t  (log scale)")
ax.set_title("What each threshold costs", fontsize=10.5, loc="left")
headline(fig, "Accuracy is highest where the model finds nobody, and that is almost\nthe most expensive place to stand")
finish(fig, "partE_threshold.png", f"flagging at t = {RULE:.4f}, the ratio of the two costs, instead of 0.50.",
       f"{bal}. False positive {COST_FP:,} PKR, false negative {COST_FN:,} PKR. t = 4,000 / 184,000 comes from the costs alone,\nnot from these rows. "
       f"Precision and F1 are drawn as 0 where nobody is flagged. {fit}")
assert cs.report()

# ================================================================== the note
rows_t = "\n".join(
    f"| {lab} | {c[0]} | {c[1]} | {c[2]} | {c[3]} | {m.precision(*c):.4f} | {m.recall(*c):.4f} | {m.f1(*c):.4f} | {m.accuracy(*c):.4f} | {money(c):,} |"
    for lab, c in [("flag everybody", everybody), (f"**{RULE:.4f}, chosen**", chosen)] + [(f"{t:.2f}", c) for t, c in grid.items()])
rows_c = "\n".join(f"| {i + 1} | {r.mean_p:.3f} | {r.observed:.3f} | {int(r.n)} |" for i, r in enumerate(cal.itertuples()))
flagged = chosen[0] + chosen[2]
write("partE_note.md", minus(f"""# Task E · The honest number

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · Written by `partE_honest.py`

Everything here is on the **{n} test patients, {n1} of them diagnosed ({base_rate:.2%})**. The model was fitted on the other 1,680.

## E1 · What "91.8% accurate" described

| | Accuracy | Precision | Recall | F1 | Specificity |
|---|---|---|---|---|---|
| The model at t = 0.50 | {s_half['accuracy']:.6f} | {s_half['precision']:.6f} | {s_half['recall']:.6f} | {s_half['F1']:.6f} | {s_half['specificity']:.6f} |
| Calling everyone clear | **{m.accuracy(*nobody):.6f}** | 0 (nobody flagged) | 0 | 0 | 1 |

For the Ministry:

1. The memo's "91.8% accurate" describes a model that found **{half[0]} of the {n1} diagnosed patients** and wrongly flagged {half[2]} others; the accuracy is nearly all from the {half[3]} clear patients it left alone.
2. A model that does nothing, and tells every patient they are clear, scores **{m.accuracy(*nobody):.1%}**, which is higher.

Figure: [partE_confusion.png](partE_confusion.png). Rows are the truth, with diagnosed on top. `sklearn.metrics.confusion_matrix` puts the negatives first, so its top-left cell is TN, not TP.

0.50 is a choice too. It is the right one only if a missed diagnosis and a false alarm cost the same.

## E2 · AUC

**Ten patients by hand.** For each diagnosed patient, how many of the five clear ones (0.600578, 0.114367, 0.061313, 0.032861, 0.004317) score lower?

| Diagnosed | p | Clear patients below | |
|---|---|---|---|
| Q01578 | 0.557679 | 4 | all but Q00005 |
| Q00204 | 0.212158 | 4 | all but Q00005 |
| Q00841 | 0.123537 | 4 | all but Q00005 |
| Q00678 | 0.074773 | 3 | also not Q00444 |
| Q00641 | 0.016037 | 1 | only Q01644 |

4 + 4 + 4 + 3 + 1 = **16** of 25 pairs, so AUC = **0.64**.

**All 720**, over {len(fpr)} thresholds:

| Method | AUC |
|---|---|
| Trapezoid under my ROC points | {trap:.8f} |
| Concordant pairs, {won:,.0f} of {total:,} | {pairs:.8f} |
| `sklearn.metrics.roc_auc_score`, the oracle | {oracle:.8f} |

**Why the area and the pair count are the same number.** Walk down the ranking from the highest score. A diagnosed patient moves the curve up by 1/{n1}. A clear patient moves it right by 1/{n - n1}, which adds a strip
as tall as the share of diagnosed patients already passed, and those are exactly the ones who outscore this clear patient. Each concordant pair is therefore one rectangle of 1/{n1} × 1/{n - n1}, and the area counts them.
When two patients tie, the curve goes up and right at once. The triangle under that diagonal is half a rectangle, which is why a tie counts as half a pair.

Figures: [partE_roc.png](partE_roc.png), and [partE_pr.png](partE_pr.png) with average precision {ap:.4f} against a baseline of {base_rate:.4f}.

**What calibration says that the ROC can't:** the ROC uses only the order of the scores, so it would be identical if every probability were halved, while [partE_calibration.png](partE_calibration.png) shows that the riskiest tenth
were given {top.mean_p:.1%} on average and {top.observed:.1%} were diagnosed.

| Tenth | Mean predicted | Observed | Patients |
|---|---|---|---|
{rows_c}

## E3 · A threshold from the costs

| t | TP | FN | FP | TN | Precision | Recall | F1 | Accuracy | Cost, PKR |
|---|---|---|---|---|---|---|---|---|---|
{rows_t}

**I choose t = {COST_FP:,} / ({COST_FP:,} + {COST_FN:,}) = {RULE:.4f}.** Flagging a patient is worth it as soon as p × 180,000 is more than (1 − p) × 4,000, so the threshold follows from the Ministry's two costs and needs no
test data. The training rows agree: their cheapest threshold is {t_train:.3f}.

- On the test rows, t = 0.05 costs exactly the same, with four more missed patients paid for by 180 fewer false alarms. t = {t_peek:.3f} is cheapest of all at {cost_test.min():,}. I don't switch. Picking the winner on the test set and then reporting its score there is how an honest number stops being one.
- F1 would choose 0.10, at {money(grid[.10]):,} PKR. F1 treats a missed patient and a false alarm as equally bad, and here one costs 45 times the other.
- At t = 0.70 the model calls all 720 clear and gets its **best accuracy of the whole sweep**, {m.accuracy(*grid[.70]):.4f}, at a cost of {money(grid[.70]):,} PKR.

**What this threshold really means.** It flags {flagged} of {n} patients, {flagged / n:.0%}. Testing everybody would cost {money(everybody):,}, so the model saves {money(everybody) - money(chosen):,} PKR, or {1 - money(chosen) / money(everybody):.0%}. That is about the price of
**one** missed diagnosis, and there are only {n1} diagnosed patients here, so it could easily disappear in another sample. Before buying this model I'd ask whether to test everyone. (I count only mistakes, as the brief does. The {chosen[0]} patients
correctly flagged need the {COST_FP:,} test as well.)

## E3 · The price of the leak

| | Honest | With `meds_dispensed` | Same model on the day, column still empty |
|---|---|---|---|
| Accuracy at t = 0.50 | {s_half['accuracy']:.6f} | **{m.accuracy(*leak):.6f}** | {m.accuracy(*live):.6f} |
| Diagnosed patients found, of {n1} | {half[0]} | {leak[0]} | **{live[0]}** |
| F1 | {s_half['F1']:.6f} | **{m.f1(*leak):.6f}** | {m.f1(*live):.6f} |
| AUC | {trap:.6f} | **{auc_l:.6f}** | {m.auc_pairs(yt, pd0)[0]:.6f} |
| β(`meds_dispensed`), odds ratio | not in the model | {bl[j]:+.5f}, {np.exp(bl[j]):.2f} | the same |

The clinic hands out the medicine **because** of the diagnosis. Of the {int(cross[1].sum())} diagnosed patients in the file, {cross.loc[1, 1]} got it; of the {int(cross[0].sum()):,} clear ones, {cross.loc[1, 0]} did.

**How I'd have found it without the data dictionary:**

- Score each column alone on the training rows. `{alone.index[0]}` reaches an AUC of {alone.iloc[0]:.3f}, and the next best, `{alone.index[1]}`, {alone.iloc[1]:.3f}. One yes/no column that beats seven clinical measurements together is not a lucky find.
- An odds ratio of {np.exp(bl[j]):.0f} beside a next largest of about 2.
- Ask the clinic at what moment in the visit each column is filled in. This is the only one that also catches a leak too weak to stand out.

**What deploying it would cost.** At screening time nothing has been dispensed, so the column is empty for everyone. The last column of the table is that day: the model finds **{live[0]} of {n1}**, and at the
cost threshold it finds {live_rule[0]}, for {money(live_rule):,} PKR of mistakes against {money(chosen):,} for the honest one. The 96.7% would have been in the contract, and nothing would have raised an error.

I quote no R² for either model. It isn't defined for a yes/no outcome in the way Task C uses it.
"""))
