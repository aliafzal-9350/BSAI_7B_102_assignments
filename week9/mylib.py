"""
mylib — my solvers and my metrics for Week 9.

Everything here is written on numpy's linear algebra and nothing above it.
No scikit-learn, scipy or statsmodels. The part scripts import from this file,
and test_mylib.py checks it against the published numbers.

Conventions used throughout
    X      (n, p) float array. An intercept, if wanted, is a column of ones.
    y      (n,) float array. For the classifier, 0 or 1.
    beta   (p,) float array, in the units of the X it was fitted on.
No function drops a row or fills a blank. A NaN goes in and a NaN comes out,
which is why audit_design() counts them first.

Costs being minimised
    linear     J = (1 / 2n) * sum (y - X beta)^2
    logistic   J = -(1 / n) * sum [ y log p + (1 - y) log(1 - p) ],  p = sigmoid(X beta)
"""
from __future__ import annotations

import numpy as np

SEED = 9


# =====================================================================
# rows and columns
# =====================================================================
def split_rows(n, frac=0.70, seed=SEED):
    """The published train/test split: a seeded shuffle, first 70% to train.
    Returns (train, test) row positions. Assumes the rows are in file order."""
    perm = np.random.default_rng(seed).permutation(n)
    k = int(frac * n)
    return perm[:k], perm[k:]


def audit_design(X, names):
    """Describe a design matrix before anything is solved.

    Returns n, p, rank, deficiency, cond_X, cond_XtX, the decimal digits each
    of those costs out of a float64's 16, the constant columns, the columns
    with a NaN, and the dependent sets. Rank counts singular values above
    max(n, p) * eps * largest. A matrix with a NaN has no rank, so the
    numerical part is then left as NaN instead of raising."""
    X = np.asarray(X, float)
    n, p = X.shape
    blank = [c for c, bad in zip(names, np.isnan(X).any(axis=0)) if bad]
    constant = [c for c, lo, hi in zip(names, X.min(axis=0), X.max(axis=0)) if lo == hi]
    out = dict(n=n, p=p, rank=np.nan, deficiency=np.nan, cond_X=np.nan, cond_XtX=np.nan, digits_X=np.nan,
               digits_XtX=np.nan, constant=constant, has_nan=blank, dependent=[])
    if blank:
        return out
    _, s, Vt = np.linalg.svd(X, full_matrices=False)
    keep = s > max(n, p) * np.finfo(float).eps * s[0]
    out["rank"] = int(keep.sum())
    out["deficiency"] = p - out["rank"]
    out["cond_X"] = float(s[0] / s[-1]) if s[-1] > 0 else np.inf
    out["cond_XtX"] = out["cond_X"] ** 2
    out["digits_X"], out["digits_XtX"] = np.log10(out["cond_X"]), 2 * np.log10(out["cond_X"])
    for v in Vt[~keep]:                                  # each is a recipe that sums to zero
        v = v / v[np.abs(v).argmax()]
        terms = [(c, name) for c, name in zip(v, names) if abs(c) > 1e-6]
        text = " ".join(f"{'+' if c > 0 else '−'} {'' if abs(abs(c) - 1) < 1e-6 else f'{abs(c):.3f}·'}{name}"
                        for c, name in terms)
        out["dependent"].append(text.removeprefix("+ ") + " = 0")
    return out


def unscale(beta_s, mu, sd):
    """Turn coefficients fitted on standardised columns back into real units.

    Column 0 must be the intercept, with mu 0 and sd 1. From
    b0~ + sum bj~ (xj - muj) / sdj it follows that bj = bj~ / sdj and
    b0 = b0~ - sum bj~ muj / sdj."""
    beta = np.asarray(beta_s, float) / sd
    beta[0] = beta_s[0] - np.sum(beta_s[1:] * mu[1:] / sd[1:])
    return beta


# =====================================================================
# five routes to the least-squares answer
# =====================================================================
def forward_sub(L, b):
    """Solve L x = b for lower-triangular L, top row first. b may be a matrix.
    Assumes no zero on the diagonal; it doesn't check."""
    x = np.zeros_like(b, dtype=float)
    for i in range(len(L)):
        x[i] = (b[i] - L[i, :i] @ x[:i]) / L[i, i]
    return x


def back_sub(U, b):
    """Solve U x = b for upper-triangular U, bottom row first. b may be a
    matrix. Assumes no zero on the diagonal; it doesn't check."""
    x = np.zeros_like(b, dtype=float)
    for i in range(len(U) - 1, -1, -1):
        x[i] = (b[i] - U[i, i + 1:] @ x[i + 1:]) / U[i, i]
    return x


def ols_inv(X, y):
    """Least squares by beta = (X'X)^-1 X'y, the memo's route. Assumes full
    rank and does NOT notice if that is false. Here for comparison only."""
    return np.linalg.inv(X.T @ X) @ X.T @ y


def ols_solve(X, y):
    """Least squares by solving (X'X) beta = X'y, with no inverse formed.
    Assumes full rank. Still pays for cond(X) squared."""
    return np.linalg.solve(X.T @ X, X.T @ y)


def ols_cholesky(X, y):
    """Least squares by X'X = LL', then L z = X'y and L' beta = z. Assumes X'X
    is positive definite. numpy raises if rounding makes that visibly false."""
    L = np.linalg.cholesky(X.T @ X)
    return back_sub(L.T, forward_sub(L, X.T @ y))


def ols_qr(X, y):
    """Least squares by X = QR, then R beta = Q'y. Never forms X'X, so it pays
    for cond(X) once. Assumes full rank. My default everywhere."""
    Q, R = np.linalg.qr(X)
    return back_sub(R, Q.T @ y)


def ols_svd(X, y):
    """Least squares by X = USV', beta = V S^-1 U'y, dropping singular values
    that are zero to rounding. The one route that needs no assumption about
    rank: if many answers fit equally well it returns the shortest one."""
    U, s, Vt = np.linalg.svd(X, full_matrices=False)
    keep = s > max(X.shape) * np.finfo(float).eps * s[0]
    return Vt[keep].T @ ((U[:, keep].T @ y) / s[keep])


SOLVERS = {"inv": ols_inv, "solve": ols_solve, "cholesky": ols_cholesky, "qr": ols_qr, "svd": ols_svd}


def cost_linear(X, y, beta):
    """J = (1 / 2n) * SSE, the quantity gd_linear() walks down."""
    e = y - X @ beta
    return float(e @ e) / (2 * len(y))


def gd_linear(X, y, eta, max_iter=20_000, tol=1e-12, blow_up=1e30, path=False):
    """Batch gradient descent on J = (1 / 2n)||y - X beta||^2, from beta = 0.

    Stops when no coefficient moved by more than `tol` ("converged"), when J
    passes `blow_up` or stops being finite ("diverged"), or after `max_iter`
    steps ("stalled"). Returns (beta, history, n_iter). history[0] is J at the
    start and history[k] is J after step k. With path=True a list of every beta
    is returned as well. Assumes nothing about scale, which is the trouble."""
    n, p = X.shape
    beta = np.zeros(p)
    history, walk = [cost_linear(X, y, beta)], [beta.copy()]
    k = 0
    for k in range(1, max_iter + 1):
        new = beta - eta * (X.T @ (X @ beta - y)) / n
        moved, beta = np.abs(new - beta).max(), new
        history.append(cost_linear(X, y, beta))
        if path:
            walk.append(beta.copy())
        if not np.isfinite(history[-1]) or history[-1] > blow_up or moved < tol:
            break
    return (beta, history, k, walk) if path else (beta, history, k)


def verdict(history, n_iter, max_iter, blow_up=1e30):
    """Name the way a descent ended: DIVERGED, stalled or converged."""
    if not np.isfinite(history[-1]) or history[-1] > blow_up:
        return "DIVERGED"
    return "stalled" if n_iter == max_iter else "converged"


# =====================================================================
# how good is a linear fit
# =====================================================================
def sse(y, yhat):
    """Sum of squared errors."""
    return float(np.sum((y - yhat) ** 2))


def r2(y, yhat):
    """1 - SSE / SST, against the mean of the y it is given. 0 is what the mean
    scores, and it goes below 0 for anything worse than that."""
    return 1 - sse(y, yhat) / float(np.sum((y - y.mean()) ** 2))


def adj_r2(y, yhat, p):
    """R-squared with a charge for columns: 1 - (1 - R2)(n - 1) / (n - p).
    p counts every column, the intercept included. For the rows fitted on."""
    n = len(y)
    return 1 - (1 - r2(y, yhat)) * (n - 1) / (n - p)


def rmse(y, yhat):
    """Root mean squared error, in the units of y. Divides by n."""
    return float(np.sqrt(np.mean((y - yhat) ** 2)))


def mae(y, yhat):
    """Mean absolute error, in the units of y."""
    return float(np.mean(np.abs(y - yhat)))


def mape(y, yhat):
    """Mean absolute error as a share of y. Assumes no y is 0; raises if one is."""
    if np.any(y == 0):
        raise ValueError("MAPE is undefined when a true value is 0")
    return float(np.mean(np.abs((y - yhat) / y)))


def residual_se(y, yhat, p):
    """Residual standard error, sqrt(SSE / (n - p)). p counts the intercept."""
    return float(np.sqrt(sse(y, yhat) / (len(y) - p)))


def ols_se(X, y, beta):
    """Standard error of each coefficient, sqrt(diag(s2 (X'X)^-1)).

    With X = QR, (X'X)^-1 = R^-1 R^-T, so its diagonal is the row sums of
    squares of R^-1 and X'X is never formed. Assumes full rank, and errors that
    are independent with one common variance."""
    R = np.linalg.qr(X, mode="r")
    Rinv = back_sub(R, np.eye(len(R)))
    return residual_se(y, X @ beta, X.shape[1]) * np.sqrt(np.sum(Rinv ** 2, axis=1))


# =====================================================================
# logistic regression, twice
# =====================================================================
def sigmoid(t):
    """1 / (1 + e^-t), written so that a large |t| cannot overflow."""
    a = np.exp(-np.abs(t))
    return np.where(t >= 0, 1 / (1 + a), a / (1 + a))


def log_loss(X, y, beta, clip=None):
    """Mean logistic loss. Exact by default, from log(1 + e^t) - y t, so a
    confident mistake costs what it should. With clip=c, p is first held inside
    [c, 1 - c], which is what the brief's own numbers do with c = 1e-12."""
    t = X @ beta
    if clip is None:
        return float(np.mean(np.logaddexp(0, t) - y * t))
    p = np.clip(sigmoid(t), clip, 1 - clip)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def gd_logistic(X, y, eta, max_iter=30_000, tol=1e-10):
    """Batch gradient descent on the logistic loss, from beta = 0. The gradient
    is X'(p - y) / n. Stops when no coefficient moved by more than `tol`, or
    after `max_iter` steps. Returns (beta, history, n_iter), with history as in
    gd_linear(). Assumes a finite answer exists; see irls()."""
    n, p = X.shape
    beta = np.zeros(p)
    history = [log_loss(X, y, beta)]
    k = 0
    for k in range(1, max_iter + 1):
        new = beta - eta * (X.T @ (sigmoid(X @ beta) - y)) / n
        moved, beta = np.abs(new - beta).max(), new
        history.append(log_loss(X, y, beta))
        if moved < tol:
            break
    return beta, history, k


def irls(X, y, max_iter=50, tol=1e-12, w_floor=1e-10):
    """Logistic regression by Newton-Raphson, from beta = 0.

    Each step solves (X'WX) d = X'(y - p) with W = p(1 - p). No inverse is
    formed. W is held at or above `w_floor`, or X'WX turns singular once every
    p reaches 0 or 1. Stops when no coefficient moved by more than `tol`.
    Returns (beta, history, n_iter). If a line separates the classes there is no
    finite answer, and it returns wherever `max_iter` stopped it."""
    beta = np.zeros(X.shape[1])
    history = [log_loss(X, y, beta)]
    k = 0
    for k in range(1, max_iter + 1):
        p = sigmoid(X @ beta)
        W = np.maximum(p * (1 - p), w_floor)
        step = np.linalg.solve(X.T @ (W[:, None] * X), X.T @ (y - p))
        beta = beta + step
        history.append(log_loss(X, y, beta))
        if np.abs(step).max() < tol:
            break
    return beta, history, k


def logit_se(X, beta):
    """Standard error of each logistic coefficient, sqrt(diag((X'WX)^-1)), read
    off the QR of sqrt(W) X. A large-sample approximation. Assumes the fit
    converged and the rows are independent."""
    p = sigmoid(X @ beta)
    R = np.linalg.qr(np.sqrt(p * (1 - p))[:, None] * X, mode="r")
    return np.sqrt(np.sum(back_sub(R, np.eye(len(R))) ** 2, axis=1))


def apply_odds_ratio(p, ratio):
    """The probability after multiplying the odds p / (1 - p) by `ratio`."""
    odds = p / (1 - p) * ratio
    return odds / (1 + odds)


# =====================================================================
# how good is a classifier
# =====================================================================
def confusion(y, flagged):
    """Counts (tp, fn, fp, tn). `flagged` is True where the model says 1."""
    y, flagged = np.asarray(y) == 1, np.asarray(flagged, bool)
    return (int(np.sum(y & flagged)), int(np.sum(y & ~flagged)),
            int(np.sum(~y & flagged)), int(np.sum(~y & ~flagged)))


def _ratio(a, b):
    """a / b, or 0.0 when b is 0: the brief's convention for an empty class."""
    return a / b if b else 0.0


def accuracy(tp, fn, fp, tn):
    """Share of all rows called correctly. Denominator: everyone."""
    return (tp + tn) / (tp + fn + fp + tn)


def precision(tp, fn, fp, tn):
    """Of those flagged, the share who have it. 0.0 if nobody is flagged."""
    return _ratio(tp, tp + fp)


def recall(tp, fn, fp, tn):
    """Of those who have it, the share flagged. Also the true positive rate."""
    return _ratio(tp, tp + fn)


def specificity(tp, fn, fp, tn):
    """Of those who don't have it, the share left alone. 1 - false positive rate."""
    return _ratio(tn, tn + fp)


def f1(tp, fn, fp, tn):
    """Harmonic mean of precision and recall, 2tp / (2tp + fp + fn). Ignores tn."""
    return _ratio(2 * tp, 2 * tp + fp + fn)


def sweep(y, p):
    """Every threshold that changes a decision, from "flag nobody" downwards.

    Returns (thresholds, tp, fp), where row i counts what p >= thresholds[i]
    flags. The first threshold is infinity. Tied scores move together, so they
    share one row."""
    y, p = np.asarray(y), np.asarray(p, float)
    order = np.argsort(-p, kind="stable")
    ps, hits = p[order], np.cumsum(y[order] == 1)
    last = np.append(np.flatnonzero(np.diff(ps)), len(ps) - 1)      # last row of each tie
    tp = np.concatenate([[0], hits[last]])
    fp = np.concatenate([[0], last + 1 - hits[last]])
    return np.concatenate([[np.inf], ps[last]]), tp, fp


def roc_points(y, p):
    """(fpr, tpr) at every threshold of sweep(), from (0, 0) to (1, 1).
    Assumes both classes are present."""
    _, tp, fp = sweep(y, p)
    return fp / fp[-1], tp / tp[-1]


def auc_trapezoid(fpr, tpr):
    """Area under the ROC points, joined by straight lines."""
    return float(np.sum(np.diff(fpr) * (tpr[1:] + tpr[:-1]) / 2))


def auc_pairs(y, p):
    """The chance that a random positive outscores a random negative, counted
    over every such pair, with a tie worth half. Returns (auc, wins, pairs).
    Holds an (n1, n0) table in memory, which is fine at this size."""
    y, p = np.asarray(y), np.asarray(p, float)
    gap = p[y == 1][:, None] - p[y == 0][None, :]
    wins = float(np.sum(gap > 0) + 0.5 * np.sum(gap == 0))
    return wins / gap.size, wins, gap.size


def pr_points(y, p):
    """(recall, precision) at every threshold that flags at least one row."""
    _, tp, fp = sweep(y, p)
    return tp[1:] / tp[-1], tp[1:] / (tp[1:] + fp[1:])


def average_precision(rec, prec):
    """Area under the PR points as steps: precision times the recall gained."""
    return float(np.sum(np.diff(np.concatenate([[0.0], rec])) * prec))


def expected_cost(tp, fn, fp, tn, cost_fp, cost_fn):
    """Total cost of the mistakes: fp * cost_fp + fn * cost_fn."""
    return fp * cost_fp + fn * cost_fn
