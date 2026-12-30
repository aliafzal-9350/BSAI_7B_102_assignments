# Bonus F5 · Could the sign flip be luck?

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · Written by `partF_bootstrap.py` · Table: [partF_bootstrap.csv](partF_bootstrap.csv)

I drew 1,400 patients with replacement 2,000 times and refitted both models on each draw.

| Coefficient of `visits_year` | Estimate | Bootstrap se | Formula se | 95% interval | Range of all 2,000 |
|---|---|---|---|---|---|
| cost ~ visits | +1,711.87 | 45.7 | 47.2 | +1,625 to +1,800 | +1,560 to +1,883 |
| cost ~ visits + severity | −572.65 | 55.4 | 56.1 | −680 to −467 | −796 to −378 |

The intervals don't overlap, and neither do the full ranges: the largest multiple-model slope is −378 and the smallest simple slope +1,560. Because each pair of models saw the same rows, I can also look at the change itself:
adding severity moves the coefficient by −2,285 PKR, 95% −2,401 to −2,174. The bootstrap standard errors agree with the formula from Task C, which is a check on both.

**What this establishes.** The reversal isn't an accident of which 1,400 patients happened to be sampled. Another sample drawn the same way would show it too.

**What it doesn't.**

- **That one of the two is wrong.** They answer different questions, and both are estimated well.
- **That a visit lowers cost.** A resample repeats whatever bias the file has. If something unmeasured goes with both visits and cost, it is in all 2,000 resamples. The bootstrap measures sampling error and nothing else.
- **That −573 is final.** Severity changed the sign when it came in, so another missing variable could move it again. In the full 13-column fit of Task C it is −564 on the training rows, which is reassuring only about the columns we have.
