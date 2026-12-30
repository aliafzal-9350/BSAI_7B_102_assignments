# Task F3 (bonus) · The leak, as a curve

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · Figure: [partF_leak.png](partF_leak.png), numbers: [partF_leak.csv](partF_leak.csv)

Each point is the mean of 12 random samples of patients, scored honestly (columns chosen inside each fold) and with the
leak (columns chosen from all rows first). At 9,000 the sample is the whole file, so there is only one.

| Patients | Questionnaire: honest | leaked | gap | Diagnosis: honest | leaked | gap |
|---|---|---|---|---|---|---|
| 100 | 0.497 | 0.693 | **+0.196** | 0.840 | 0.872 | +0.032 |
| 200 | 0.505 | 0.654 | +0.150 | 0.864 | 0.869 | +0.006 |
| 400 | 0.502 | 0.608 | +0.107 | 0.861 | 0.865 | +0.004 |
| 800 | 0.500 | 0.575 | +0.075 | 0.855 | 0.858 | +0.003 |
| 1,600 | 0.497 | 0.554 | +0.057 | 0.860 | 0.862 | +0.001 |
| 3,200 | 0.502 | 0.536 | +0.034 | 0.859 | 0.860 | +0.002 |
| 9,000 | 0.498 | 0.523 | +0.024 | 0.861 | 0.861 | +0.001 |

For the questionnaire nothing is real, so everything the selector finds is luck. In 100 patients the luckiest 10 of 496 columns
line up well with the label, and testing on the same patients rewards that luck with 20 points. Luck fades roughly with the
square root of the sample, so the gap closes, but it isn't zero even at 9,000. For the diagnosis the best columns are the best
for a real reason: glucose and HbA1c win whether or not the selector peeks. The leak has little to add, except at 100 patients,
where some lucky columns still get in. Read together, the two curves say that a leak does the most harm exactly where the
result is weakest and the study is smallest. **A 69% from 100 patients could be nothing at all**, and the leaked number alone
can't tell you which panel you are in. So before believing an accuracy from a small study, I'd ask two things: were the columns
chosen inside the folds, and what does the same pipeline score when the label is shuffled?
