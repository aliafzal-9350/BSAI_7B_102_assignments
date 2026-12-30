"""
Week 8 · Task F3 (bonus) — the leak, as a curve.

Runs edalib.honest_vs_leaked() at seven sample sizes, for a label with no
signal (questionnaire_arm, a coin toss) and one with plenty (diagnosis).
Below 9,000 each size is 12 separate random samples of patients, because one
sample of 100 is mostly luck. Writes partF_leak.csv and partF_leak.png.

    python partF_leak_curve.py        # about half a minute on 4 processes
"""
from __future__ import annotations

import os
os.environ.setdefault("OMP_NUM_THREADS", "1")          # one thread per process, set before numpy loads
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import edalib
import vizlib
from columns import LABEL, P, PANEL31, RANDOM, SOURCE

HERE = os.path.dirname(os.path.abspath(__file__))
SIZES = [100, 200, 400, 800, 1600, 3200, 9000]
DRAWS, CV_SEEDS = 12, 2


def one(job):
    """One sample of patients, scored both ways."""
    label, n, draw = job
    df = pd.read_csv(os.path.join(HERE, "clean", "screening_panel.csv"), usecols=PANEL31 + [label])
    X = df[PANEL31].fillna(df[PANEL31].median()).to_numpy()
    y = df[label].to_numpy()
    idx = np.random.default_rng([n, draw]).permutation(len(df))[:n]
    r = edalib.honest_vs_leaked(X[idx], y[idx], k=10, seeds=range(10) if n == len(df) else range(CV_SEEDS))
    return {"label": label, "n": n, "draw": draw, "honest": r["honest_mean"], "leaked": r["leaked_mean"],
            "chance": r["chance"]}


def main():
    jobs = [(lab, n, d) for lab in (RANDOM, LABEL) for n in SIZES[::-1] for d in range(1 if n == 9000 else DRAWS)]
    with ProcessPoolExecutor(4) as pool:
        runs = pd.DataFrame(pool.map(one, jobs))
    runs["gap"] = runs.leaked - runs.honest
    t = runs.groupby(["label", "n"]).agg(
        samples=("gap", "size"), honest=("honest", "mean"), honest_lo=("honest", lambda s: s.quantile(.1)),
        honest_hi=("honest", lambda s: s.quantile(.9)), leaked=("leaked", "mean"),
        leaked_lo=("leaked", lambda s: s.quantile(.1)), leaked_hi=("leaked", lambda s: s.quantile(.9)),
        gap=("gap", "mean"), chance=("chance", "mean")).round(4)
    t.to_csv(os.path.join(HERE, "partF_leak.csv"))
    print(t.to_string())
    draw(t)


def draw(t):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    vizlib.style_defaults()
    leak, honest = P["series"][1], P["series"][0]
    fig, axes = plt.subplots(1, 2, figsize=(10.6, 5.2), sharey=True)
    fig.subplots_adjust(left=0.07, right=0.985, top=0.80, bottom=0.12, wspace=0.08)
    for ax, lab, title in ((axes[0], RANDOM, "No signal: which questionnaire (a coin toss)"),
                           (axes[1], LABEL, "Real signal: the diagnosis")):
        s = t.loc[lab]
        x = np.arange(len(s))
        ax.fill_between(x, s.honest, s.leaked, color=leak, alpha=0.18, lw=0)
        ax.plot(x, s.chance, color=P["ink_soft"], lw=1.2, ls=":")
        for col, c, m in (("leaked", leak, "s"), ("honest", honest, "o")):
            ax.errorbar(x, s[col], yerr=[s[col] - s[f"{col}_lo"], s[f"{col}_hi"] - s[col]], color=c, lw=2, marker=m, ms=6,
                        elinewidth=0.9, capsize=2.5)
        for i in (0, 1, len(s) - 1):
            ax.text(x[i] + (0.10 if i < 6 else -0.02), s.leaked.iloc[i] + (0.012 if i < 6 else 0.022),
                    f"gap {s.gap.iloc[i] * 100:+.1f}".replace("-", "−"), fontsize=8.5, ha="left" if i < 6 else "center",
                    va="bottom", fontweight="bold", color=P["ink"])
        ax.set_title(title, fontsize=10.5, loc="left")
        ax.set_xticks(x, [f"{n:,}" for n in s.index])
        ax.set_xlabel("Patients in the study (each step doubles, then 9,000)")
        ax.set_ylim(0.38, 1.0)
        ax.grid(axis="x", visible=False)
    a, b = t.loc[RANDOM], t.loc[LABEL]
    axes[0].text(3.1, a.leaked.iloc[3] + 0.045, "leaked", fontsize=9.5, color=P["ink"])
    axes[0].text(2.0, a.honest.iloc[2] - 0.062, "honest", fontsize=9.5, color=P["ink"])
    axes[0].text(6.25, a.chance.iloc[-1] - 0.045, "chance", fontsize=8.5, color=P["ink_soft"], ha="right")
    axes[1].text(4.2, b.leaked.iloc[4] + 0.030, "leaked", fontsize=9.5, color=P["ink"])
    axes[1].text(4.2, b.honest.iloc[4] - 0.048, "honest", fontsize=9.5, color=P["ink"])
    axes[1].text(6.25, b.chance.iloc[-1] - 0.032, "chance: always “negative”", fontsize=8.5, color=P["ink_soft"], ha="right")
    axes[0].set_ylabel("Cross-validated accuracy  (axis starts at 0.38)")
    fig.suptitle(f"Choosing columns before the split adds {a.gap.iloc[0] * 100:.0f} points to a coin toss in a study of 100.\n"
                 "With real signal, or with thousands of patients, it adds almost nothing", fontsize=12, fontweight="bold",
                 x=0.01, y=0.985, ha="left", va="top", color=P["ink"])
    fig.text(0.01, -0.005, "Supports: refusing any accuracy from a small study that doesn't say where its columns were chosen.",
             fontsize=8.5, style="italic", color=P["ink"], va="top")
    vizlib.save_fig(fig, os.path.join(HERE, "partF_leak.png"),
                    note=f"31 columns → 496 products → best 10 → logistic regression, 5-fold. Points are the mean of {DRAWS} "
                         f"random samples of patients, bars span the 10th to 90th percentile; 9,000 is the whole file, once.\n{SOURCE}")
    plt.close(fig)
    print("wrote partF_leak.csv, partF_leak.png")


if __name__ == "__main__":
    main()
