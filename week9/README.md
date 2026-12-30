# Week 9 · The model you wrote yourself: linear and logistic regression

**Name:** Ali Afzal
**Roll No.:** SU92-BSAIM-F23-102
**Section:** BSAI · Section 7B
**Subject:** Data Visualization

My solution to the class task in [TASKS.md](TASKS.md). A memo to the Ministry of Health makes five claims from two models.
I rebuilt both models from the arithmetic up, with no library fitting anything, and each claim falls.

← [Back to all weeks](../README.md)

## The memo's five claims

| The memo | What I found | Where |
|---|---|---|
| Each extra visit costs PKR 1,712, so cut visits | Sicker patients visit more. Among equally sick patients a visit goes with **PKR 573 less**, not more | [C3](partC_signflip.png), [F5](partF_note.md) |
| R² = 0.931, ready to use | One input is a *part of* the cost. Without it, **0.836** on new patients, off by about PKR 2,000 on average | [C2](partC_note.md) |
| The normal equations make it exact | They square the condition number. Given a redundant column, `inv()` returns nonsense and no error | [B](partB_note.md) |
| Gradient descent fails, so the data is unsuitable | The *units* were unsuitable. Standardised, it converges in **615** steps to the exact answer | [B4](partB_path.png) |
| The classifier is 91.8% accurate | It finds **1 of 55** diagnosed patients. Calling everyone clear scores 92.4% | [E](partE_note.md) |

## Run it, in this order

```bash
cd week9
pip install -r requirements.txt     # pandas, numpy, matplotlib, scikit-learn (versions inside)
python selfcheck.py                 # optional: toolkits and data load
python test_mylib.py                # 72 checks of mylib.py; exits with 1 if any fails
python partA_design.py              # data/ -> partA_audit.txt, partA_rules.md
python partB_linear.py              # data/ -> partB_solvers.csv, partB_convergence.png, partB_path.png, partB_note.md
python partC_evaluate.py            # data/ -> partC_metrics.csv, partC_residuals.png, partC_signflip.png, partC_note.md
python partD_logistic.py            # data/ -> partD_convergence.png, partD_coefficients.csv, partD_note.md
python partE_honest.py              # data/ -> five partE_*.png, partE_note.md
python partF_bootstrap.py           # data/ -> partF_bootstrap.csv, partF_bootstrap.png, partF_note.md
```

The scripts don't depend on each other's output. Every path is relative to the script, `data/` is exactly as the course
shipped it, all figures are 300 dpi with a source note, and every random step has a stated seed.

## What's here

| File | Task | What it is |
|---|---|---|
| [mylib.py](mylib.py) | all | My solvers and metrics: five ways to least squares, two gradient descents, Newton, ROC, AUC. No `sklearn` |
| [test_mylib.py](test_mylib.py) | all | Checks against the published numbers, plus ties, empty classes and missing values |
| [partA_design.py](partA_design.py) | A | [The audit](partA_audit.txt) of three design matrices, and [what may enter a model](partA_rules.md) |
| [partB_linear.py](partB_linear.py) | B | [By hand](partB_byhand.md), [five solvers](partB_solvers.csv), [descent](partB_convergence.png), [its path](partB_path.png), [answers](partB_note.md) |
| [partC_evaluate.py](partC_evaluate.py) | C | [Metrics](partC_metrics.csv), [sign flip](partC_signflip.png), [residuals](partC_residuals.png), [answers](partC_note.md) |
| [partD_logistic.py](partD_logistic.py) | D | [By hand](partD_byhand.md), [descent against Newton](partD_convergence.png), [odds ratios](partD_coefficients.csv), [answers](partD_note.md) |
| [partE_honest.py](partE_honest.py) | E | [Confusion](partE_confusion.png), [ROC](partE_roc.png), [PR](partE_pr.png), [calibration](partE_calibration.png), [threshold](partE_threshold.png), [answers](partE_note.md) |
| [partF_bootstrap.py](partF_bootstrap.py) | F5 bonus | [Could the sign flip be luck?](partF_bootstrap.png) 2,000 resamples, and [what that proves](partF_note.md) |
| [common.py](common.py) | all | Column lists, loaders and the figure footer |

`vizlib.py`, `edalib.py` and `reglib.py` are the course toolkits, unchanged.

## Every expected check, reproduced

| Check | Expected | Mine |
|---|---|---|
| Matrix 1: shape, rank, cond(X) | 1400 × 13, 13, 2.5180 × 10⁶ | ✓ |
| Six units by hand: β, R², σ, t | (50, 8, 3), 155/161, 2, 8 | ✓ |
| Exact J; descent standardised | 3,148,538.297439; 617 steps | ✓ J; 615 steps, see below |
| Honest model: train / test / adjusted R² | 0.827416 / 0.835934 / 0.825272 | ✓ |
| Visits: alone, with severity | +1,711.87, −572.65 | ✓ |
| Newton: steps, log-loss | 9, 0.28036271 | 8, ✓ |
| Logistic descent, standardised | 1,055 steps | 1,046, see below |
| t = 0.50: TP / FN / FP / TN | 1 / 54 / 5 / 660 | ✓ |
| AUC three ways | 0.73834586 | ✓ |
| With `meds_dispensed`: accuracy, AUC, odds ratio | 0.966667, 0.968530, 614.05 | ✓ |

## Judgement calls worth knowing

- **1,046 steps, not 1,055.** I get exactly 1,055 only if the means and standard deviations include the test rows, which the brief
  forbids. The answer is the same either way, so I report the honest count.
- **615 against 617, and 8 against 9.** The last few steps move β by about the rounding error, so where a run stops depends on how
  the sum is written.
- **The threshold is 0.0217**, from the two costs alone: 4,000 / (4,000 + 180,000). It flags 87% of patients, and beats testing everybody
  by about the cost of one missed diagnosis. The [note](partE_note.md) says why I'd ask whether the model is worth it.
- **The oracle was wrong first.** `LinearRegression` in scikit-learn 1.9.1, with its defaults, silently drops two directions of this
  matrix (R² 0.796 instead of 0.831). With `tol=1e-12` it agrees with mine to within 3 × 10⁻⁹. See [B6](partB_note.md).
- **The noise columns' seed isn't in the brief.** I searched for one that reproduces its table, and 1234 does.
- **Severity stops at 10.** 64 patients sit exactly on the ceiling, so "equally sick" is loosest among the sickest.
