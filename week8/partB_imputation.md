# Task B · Why the blanks are blank, and what each fill costs

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · Written by `partB_stats.py`

## 1 · HbA1c is missing because of what it would have said

| Fasting glucose, mg/dL | Rows as filed | HbA1c blank | Blank % |
|---|---|---|---|
| 100 or less | 4,108 | 1,897 | 46.2% |
| over 100, to 126 | 3,375 | 427 | 12.7% |
| over 126 | 1,817 | 57 | 3.1% |

The clinic ordered the test when glucose gave it a reason to. So the patients without one are the healthy ones, and
the mean over the rest, **6.65%**, is too high for the whole drive.

The 265 rows coded −1 are different. Their mean glucose (104.1) is the same as everyone's (104.4), so those are
tests that failed at random.

## 2 · The other columns: no evidence against chance

| Column | Blank rows | Largest gap | `d` | Luck alone reaches | p |
|---|---|---|---|---|---|
| `hba1c_pct` | 2,555 | `glucose_mgdl` | -0.88 | ±0.07 | < 0.01 |
| `activity_score` | 430 | `crp_mgl` | +0.12 | ±0.15 | 0.29 |
| `bmi` | 253 | `hdl_mgdl` | +0.24 | ±0.21 | 0.01 |
| `albumin_gdl` | 150 | `creatinine_mgdl` | -0.22 | ±0.26 | 0.17 |
| `vitd_ngml` | 111 | `hb_gdl` | -0.24 | ±0.29 | 0.31 |
| `ferritin_ngml` | 70 | `chol_total_mgdl` | +0.26 | ±0.37 | 0.57 |
| `sbp_mmhg` | 60 | `hb_gdl` | -0.33 | ±0.41 | 0.27 |
| `age_years` | 57 | `crp_mgl` | +0.31 | ±0.41 | 0.41 |

`d` is the gap between blank and filled rows, in standard deviations. "Luck alone" is the 95th percentile of the
largest gap when the same number of blanks is scattered at random, 500 times.

`missingness_report()` calls anything above 0.20 "not MCAR", and on this file that flags `albumin_gdl`, `vitd_ngml`,
`ferritin_ngml` and `age_years` as well. I overrule it for those: the report takes the largest of 30 comparisons, and
with so few blanks luck alone gets past 0.20. `bmi` is the closest call. One result at that level in eight tests is
not surprising, and only 2.8% of its rows are blank. This doesn't prove the blanks are random.
It means the file shows no pattern in them.

## 3 · Four fills, and the one I chose

| Strategy | mean | sd | r with glucose |
|---|---|---|---|
| leave blank, 6,445 rows | 6.650 | 0.796 | +0.9085 |
| fill with the mean | 6.650 | 0.674 | +0.7576 |
| fill with the median | 6.653 | 0.674 | +0.7552 |
| regress on glucose | 6.485 | 0.786 | +0.9337 |
| **regress on glucose, plus scatter (chosen)** | 6.487 | 0.804 | +0.9112 |
| **the Ministry's audit** | **6.48** | **0.81** | not reported |

- **Filling with the mean fixes nothing.** It puts the biased number into 2,555 rows, so the mean can't move. The sd
  drops 15% and the link with glucose loses a sixth.
- **Plain regression gets the mean right**, but puts every filled patient exactly on the line. Real patients aren't,
  so the sd is a little low and the correlation too high.
- **I chose regression plus scatter.** Each blank gets the line's value plus the error of a randomly chosen measured
  patient (seed 8). It's the closest to the audit on both figures, and it keeps the correlation where the
  measured patients had it. Changing the seed moves the mean by about 0.001.

**What I assumed:** an untested patient follows the same line as a tested one with the same glucose. The file can't
prove that. Two things support it: 2,025 patients at 100 mg/dL or less *were* tested, so the line isn't stretched into
empty space, and the audit went back to untested patients and found 6.48.

**What the fill may be used for:** describing the whole drive. A filled value is a guess about one person, so it must
never be shown to that person or their doctor.

**The cost of ignoring this.** 6.5% is the usual cut-off for diabetes. The file's own mean is above it and the
corrected mean is below it. 58% of the *tested* patients are at or over 6.5%; for the whole
drive the estimate is 49%.

`clean/` keeps the blanks. Nothing here is written back to it.
