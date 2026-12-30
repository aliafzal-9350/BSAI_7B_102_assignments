"""
Week 9 — my checks of mylib.py against every published checkpoint in TASKS.md,
plus a few cases the brief doesn't list (ties, empty classes, missing values).

    python test_mylib.py        exits with 1 if anything fails

A handful of published numbers depend on rounding or on scaling the test rows.
Those have a wider tolerance here, with the reason beside them.
"""
from __future__ import annotations

import inspect

import numpy as np
import pandas as pd

import mylib as m
import reglib
from common import AFTER, COST, MEASURED, cost_matrix, costs, path, screen_matrix, screening

groups = []


def section(title):
    groups.append(reglib.CheckSet(title))
    return groups[-1].check


# ======================================================================= A
check = section("mylib itself")
source = open(path("mylib.py"), encoding="utf-8").read()
check("no sklearn, statsmodels or scipy import", sum(line.lstrip().startswith(("import ", "from ")) and any(k in line for k in ("sklearn", "statsmodels", "scipy"))
                                                     for line in source.splitlines()), 0)
own = [f for _, f in inspect.getmembers(m, inspect.isfunction) if f.__module__ == "mylib"]
check("functions without a docstring", sum(not (f.__doc__ or "").strip() for f in own), 0)

check = section("Task A: the audit")
df = costs()
y = df[COST].to_numpy(float)
X, names = cost_matrix(df)
Xt, names_t = cost_matrix(df, drop_first=False)
a1, a2 = m.audit_design(X, names), m.audit_design(Xt, names_t)
check("matrix 1: n, p, rank", [a1["n"], a1["p"], a1["rank"]], [1400, 13, 13])
check("matrix 1: cond(X)", a1["cond_X"], 2.5180e6, tol=50)
check("matrix 2: p, rank, deficiency", [a2["p"], a2["rank"], a2["deficiency"]], [14, 13, 1])
check("matrix 2: cond(X) is as good as infinite", a2["cond_X"] > 1e15, True)
train, test = m.split_rows(len(df))
check("cost split 979 / 421, no row twice", [len(train), len(test), len(set(train) | set(test))], [979, 421, 1400])

# ======================================================================= B
check = section("Task B: least squares")
six, five = pd.read_csv(path("data/ols_six.csv")), pd.read_csv(path("data/ols_five.csv"))
num = six.select_dtypes("number")
X6, y6 = np.column_stack([np.ones(6), num.iloc[:, 0], num.iloc[:, 1]]).astype(float), num.iloc[:, 2].to_numpy(float)
check("ols_six: X'X", X6.T @ X6, np.diag([6, 4, 6]))
for k, solve in m.SOLVERS.items():
    check(f"ols_six: {k}", solve(X6, y6), [50, 8, 3], tol=1e-10)
b6 = m.ols_qr(X6, y6)
check("ols_six: SSE, R2, sigma", [m.sse(y6, X6 @ b6), m.r2(y6, X6 @ b6), m.residual_se(y6, X6 @ b6, 3)], [12, 155 / 161, 2])
check("ols_six: standard errors", m.ols_se(X6, y6, b6), [.816497, 1, .816497])
X5, y5 = np.column_stack([np.ones(5), five.hours_studied]), five.exam_score.to_numpy(float)
b5 = m.ols_qr(X5, y5)
check("ols_five: beta", b5, [20, 10])
check("ols_five: R2, RMSE, MAE", [m.r2(y5, X5 @ b5), m.rmse(y5, X5 @ b5), m.mae(y5, X5 @ b5)], [10 / 11, 4.472136, 4])
exact = m.ols_qr(X, y)
for k, solve in m.SOLVERS.items():
    check(f"clinic_costs: {k} against QR", np.abs(solve(X, y) - exact).max(), 0, tol=1e-5)
check("clinic_costs: R2", m.r2(y, X @ exact), .830681)
check("clinic_costs: J at the exact solution", m.cost_linear(X, y, exact), 3148538.297439, tol=1e-5)
Xs, mu, sd = reglib.standardise(X)
bs, h, k = m.gd_linear(Xs, y, .5)
check("descent, standardised: steps (published 617, rounding decides the last few)", k, 617, tol=5)
check("descent, standardised: distance from QR", np.abs(m.unscale(bs, mu, sd) - exact).max(), 0, tol=1e-8)
for eta, word, n_steps in ((1e-1, "DIVERGED", 2), (1e-6, "DIVERGED", 3), (1e-12, "stalled", 20_000)):
    _, h, k = m.gd_linear(X, y, eta)
    check(f"descent, raw, {eta:.0e}: {word}, and the step it stopped", [m.verdict(h, k, 20_000) == word, k], [True, n_steps])
_, h, k = m.gd_linear(Xs, y, .5)
check("descent, standardised: final J, and converged", [h[-1], m.verdict(h, k, 20_000) == "converged"], [3148538.29743937, True], tol=1e-6)

# ======================================================================= C
check = section("Task C: the cost model")


def held_out(A):
    b = m.ols_qr(A[train], y[train])
    f, g = A[train] @ b, A[test] @ b
    return b, [m.r2(y[train], f), m.r2(y[test], g), m.adj_r2(y[train], f, A.shape[1])], m.rmse(y[test], g), m.mae(y[test], g)


b, fit, err, off = held_out(X)
_, fit_m, err_m, _ = held_out(cost_matrix(df, extra=["cost_outpatient_pkr"])[0])
check("honest: train, test, adjusted R2", fit, [.827416, .835934, .825272])
check("honest: test RMSE, MAE", [err, off], [2535.87, 2018.15], tol=.006)
check("memo: train, test, adjusted R2", fit_m, [.930530, .938909, .929594])
check("memo: test RMSE", err_m, 1547.41, tol=.006)
check("standard deviation of cost", y.std(ddof=1), 6100.60, tol=.006)
se = m.ols_se(X[train], y[train], b)
check("visits: coefficient, se", [b[names.index("visits_year")], se[names.index("visits_year")]], [-564.3711, 62.2455], tol=6e-5)
v, s = df.visits_year.to_numpy(float), df.severity_index.to_numpy(float)
one = np.ones(len(y))
simple, both = m.ols_qr(np.column_stack([one, v]), y), m.ols_qr(np.column_stack([one, v, s]), y)
check("sign flip: simple, multiple, severity", [simple[1], both[1], both[2]], [1711.87, -572.65, 2837.24], tol=.006)

# ======================================================================= D
check = section("Task D: logistic regression")
four = pd.read_csv(path("data/logit_four.csv"))
X4, y4 = np.column_stack([np.ones(4), four.hours_studied]), four.passed.to_numpy(float)
check("sigmoid(0), sigmoid(-800), sigmoid(800)", m.sigmoid(np.array([0., -800., 800.])), [.5, 0, 1])
check("four: loss at zero", m.log_loss(X4, y4, np.zeros(2)), np.log(2), tol=1e-10)
b1, h1, _ = m.gd_logistic(X4, y4, 1.0, max_iter=1, tol=0)
check("four: one step, and its loss", [*b1, h1[-1]], [0, .5, .6539199902], tol=1e-9)
b40 = m.irls(X4, y4, max_iter=40, tol=0)[0]
check("four: Newton after 40 steps", b40, [-118.29, 47.32], tol=.006)
check("four: boundary", -b40[0] / b40[1], 2.5)
sc = screening()
d = sc.diagnosis.to_numpy(float)
Z, zn = screen_matrix(sc)
tr, te = m.split_rows(len(sc))
check("screening split 1,680 / 720", [len(tr), len(te)], [1680, 720])
beta, hist, steps = m.irls(Z[tr], d[tr])
check("Newton: steps (published 9; the ninth moves nothing)", steps, 9, tol=1)
check("Newton: log-loss", hist[-1], .28036271, tol=1e-8)
want = {"intercept": -10.861764, "age_years": .036499, "bmi": .069677, "glucose_mgdl": .031866, "sbp_mmhg": .014166, "family_history": .769996,
        "smoker": .451873, "activity_hrs_week": -.173354, "sex=M": .238005}
check("Newton: coefficients", beta[[zn.index(c) for c in want]], list(want.values()))
Zs, mu, sd = reglib.standardise(Z[tr])
bz, hz, kz = m.gd_logistic(Zs, d[tr], .5)
check("descent, standardised: steps (published 1,055 needs the test rows; 1,046 without)", kz, 1055, tol=10)
check("descent, standardised: distance from Newton", np.abs(m.unscale(bz, mu, sd) - beta).max(), 0, tol=1e-7)
p1 = m.apply_odds_ratio(.05, 2.0)
check("odds ratio 2 at p = 0.05 and 0.5", [p1, m.apply_odds_ratio(.5, 2.0)], [2 / 21, 2 / 3])
Rb = np.linalg.inv((Z[tr] * (m.sigmoid(Z[tr] @ beta) * (1 - m.sigmoid(Z[tr] @ beta)))[:, None]).T @ Z[tr])
check("logit_se against the textbook inverse", m.logit_se(Z[tr], beta) / np.sqrt(np.diag(Rb)), np.ones(9), tol=1e-7)

# ======================================================================= E
check = section("Task E: the classifier on 720 test patients")
p, yt = m.sigmoid(Z[te] @ beta), d[te].astype(int)
c = m.confusion(yt, p >= .5)
check("t = 0.50: TP, FN, FP, TN", c, [1, 54, 5, 660])
check("accuracy, precision, recall, F1, specificity", [f(*c) for f in (m.accuracy, m.precision, m.recall, m.f1, m.specificity)],
      [.918056, .166667, .018182, .032787, .992481])
check("prevalence, accuracy of doing nothing", [yt.mean(), m.accuracy(*m.confusion(yt, np.zeros(720, bool)))], [.076389, .923611])
for t, w in {.05: (50, 5, 392, 273), .10: (37, 18, 195, 470), .15: (22, 33, 115, 550), .20: (14, 41, 65, 600), .30: (8, 47, 22, 643), .70: (0, 55, 0, 665), .90: (0, 55, 0, 665)}.items():
    check(f"t = {t:.2f}: TP, FN, FP, TN", m.confusion(yt, p >= t), w)
check("thresholds in the sweep", len(m.sweep(yt, p)[0]), 721)
check("AUC by area, by pairs", [m.auc_trapezoid(*m.roc_points(yt, p)), m.auc_pairs(yt, p)[0]], [.73834586] * 2, tol=5e-9)
ZL, ln = screen_matrix(sc, extra=[AFTER])
bl = m.irls(ZL[tr], d[tr])[0]
pl = m.sigmoid(ZL[te] @ bl)
cl = m.confusion(yt, pl >= .5)
check("leak: accuracy, F1, AUC", [m.accuracy(*cl), m.f1(*cl), m.auc_pairs(yt, pl)[0]], [.966667, .796610, .968530])
check("leak: coefficient", bl[ln.index(AFTER)], 6.42007, tol=6e-6)

# ================================================== cases the brief doesn't list
check = section("Awkward inputs")
ty, tp = np.array([1, 0, 1, 0, 1, 0]), np.array([.9, .9, .5, .5, .5, .1])
check("ties: area equals pairs", m.auc_trapezoid(*m.roc_points(ty, tp)), m.auc_pairs(ty, tp)[0], tol=1e-12)
check("ties: tied scores share one threshold", len(m.sweep(ty, tp)[0]), 4)
check("a constant score has AUC 0.5", m.auc_trapezoid(*m.roc_points(ty, np.full(6, .3))), .5)
check("nobody flagged: precision and F1 are 0", [m.precision(0, 3, 0, 3), m.f1(0, 3, 0, 3)], [0, 0])
check("expected cost", m.expected_cost(2, 3, 5, 7, 4_000, 180_000), 560_000)
hole = X.copy()
hole[0, 1] = np.nan
try:
    caught = m.audit_design(hole, names)["deficiency"] != 0
except ValueError:
    caught = True
check("a missing value doesn't pass the audit", caught, True)
check("unscale undoes standardise", m.unscale(m.ols_qr(Xs, y), *reglib.standardise(X)[1:]) - exact, np.zeros(13), tol=1e-6)
check("the nine measured columns are all in X", sum(k in names for k in MEASURED), 9)

passed = sum(ok for g in groups for _, ok in g.results)
total = sum(len(g.results) for g in groups)
print(f"\n{passed}/{total} checks passed")
raise SystemExit(0 if passed == total else 1)
