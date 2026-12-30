# Task E · The honest number

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · Written by `partE_honest.py`

Everything here is on the **720 test patients, 55 of them diagnosed (7.64%)**. The model was fitted on the other 1,680.

## E1 · What "91.8% accurate" described

| | Accuracy | Precision | Recall | F1 | Specificity |
|---|---|---|---|---|---|
| The model at t = 0.50 | 0.918056 | 0.166667 | 0.018182 | 0.032787 | 0.992481 |
| Calling everyone clear | **0.923611** | 0 (nobody flagged) | 0 | 0 | 1 |

For the Ministry:

1. The memo's "91.8% accurate" describes a model that found **1 of the 55 diagnosed patients** and wrongly flagged 5 others; the accuracy is nearly all from the 660 clear patients it left alone.
2. A model that does nothing, and tells every patient they are clear, scores **92.4%**, which is higher.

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

**All 720**, over 721 thresholds:

| Method | AUC |
|---|---|
| Trapezoid under my ROC points | 0.73834586 |
| Concordant pairs, 27,005 of 36,575 | 0.73834586 |
| `sklearn.metrics.roc_auc_score`, the oracle | 0.73834586 |

**Why the area and the pair count are the same number.** Walk down the ranking from the highest score. A diagnosed patient moves the curve up by 1/55. A clear patient moves it right by 1/665, which adds a strip
as tall as the share of diagnosed patients already passed, and those are exactly the ones who outscore this clear patient. Each concordant pair is therefore one rectangle of 1/55 × 1/665, and the area counts them.
When two patients tie, the curve goes up and right at once. The triangle under that diagonal is half a rectangle, which is why a tie counts as half a pair.

Figures: [partE_roc.png](partE_roc.png), and [partE_pr.png](partE_pr.png) with average precision 0.1818 against a baseline of 0.0764.

**What calibration says that the ROC can't:** the ROC uses only the order of the scores, so it would be identical if every probability were halved, while [partE_calibration.png](partE_calibration.png) shows that the riskiest tenth
were given 31.9% on average and 19.4% were diagnosed.

| Tenth | Mean predicted | Observed | Patients |
|---|---|---|---|
| 1 | 0.012 | 0.014 | 72 |
| 2 | 0.024 | 0.014 | 72 |
| 3 | 0.035 | 0.000 | 72 |
| 4 | 0.046 | 0.056 | 72 |
| 5 | 0.059 | 0.042 | 72 |
| 6 | 0.074 | 0.083 | 72 |
| 7 | 0.093 | 0.069 | 72 |
| 8 | 0.123 | 0.167 | 72 |
| 9 | 0.173 | 0.125 | 72 |
| 10 | 0.319 | 0.194 | 72 |

## E3 · A threshold from the costs

| t | TP | FN | FP | TN | Precision | Recall | F1 | Accuracy | Cost, PKR |
|---|---|---|---|---|---|---|---|---|---|
| flag everybody | 55 | 0 | 665 | 0 | 0.0764 | 1.0000 | 0.1419 | 0.0764 | 2,660,000 |
| **0.0217, chosen** | 54 | 1 | 572 | 93 | 0.0863 | 0.9818 | 0.1586 | 0.2042 | 2,468,000 |
| 0.05 | 50 | 5 | 392 | 273 | 0.1131 | 0.9091 | 0.2012 | 0.4486 | 2,468,000 |
| 0.10 | 37 | 18 | 195 | 470 | 0.1595 | 0.6727 | 0.2578 | 0.7042 | 4,020,000 |
| 0.15 | 22 | 33 | 115 | 550 | 0.1606 | 0.4000 | 0.2292 | 0.7944 | 6,400,000 |
| 0.20 | 14 | 41 | 65 | 600 | 0.1772 | 0.2545 | 0.2090 | 0.8528 | 7,640,000 |
| 0.30 | 8 | 47 | 22 | 643 | 0.2667 | 0.1455 | 0.1882 | 0.9042 | 8,548,000 |
| 0.50 | 1 | 54 | 5 | 660 | 0.1667 | 0.0182 | 0.0328 | 0.9181 | 9,740,000 |
| 0.70 | 0 | 55 | 0 | 665 | 0.0000 | 0.0000 | 0.0000 | 0.9236 | 9,900,000 |
| 0.90 | 0 | 55 | 0 | 665 | 0.0000 | 0.0000 | 0.0000 | 0.9236 | 9,900,000 |

**I choose t = 4,000 / (4,000 + 180,000) = 0.0217.** Flagging a patient is worth it as soon as p × 180,000 is more than (1 − p) × 4,000, so the threshold follows from the Ministry's two costs and needs no
test data. The training rows agree: their cheapest threshold is 0.019.

- On the test rows, t = 0.05 costs exactly the same, with four more missed patients paid for by 180 fewer false alarms. t = 0.041 is cheapest of all at 2,144,000. I don't switch. Picking the winner on the test set and then reporting its score there is how an honest number stops being one.
- F1 would choose 0.10, at 4,020,000 PKR. F1 treats a missed patient and a false alarm as equally bad, and here one costs 45 times the other.
- At t = 0.70 the model calls all 720 clear and gets its **best accuracy of the whole sweep**, 0.9236, at a cost of 9,900,000 PKR.

**What this threshold really means.** It flags 626 of 720 patients, 87%. Testing everybody would cost 2,660,000, so the model saves 192,000 PKR, or 7%. That is about the price of
**one** missed diagnosis, and there are only 55 diagnosed patients here, so it could easily disappear in another sample. Before buying this model I'd ask whether to test everyone. (I count only mistakes, as the brief does. The 54 patients
correctly flagged need the 4,000 test as well.)

## E3 · The price of the leak

| | Honest | With `meds_dispensed` | Same model on the day, column still empty |
|---|---|---|---|
| Accuracy at t = 0.50 | 0.918056 | **0.966667** | 0.923611 |
| Diagnosed patients found, of 55 | 1 | 47 | **0** |
| F1 | 0.032787 | **0.796610** | 0.000000 |
| AUC | 0.738346 | **0.968530** | 0.716938 |
| β(`meds_dispensed`), odds ratio | not in the model | +6.42007, 614.05 | the same |

The clinic hands out the medicine **because** of the diagnosis. Of the 223 diagnosed patients in the file, 208 got it; of the 2,177 clear ones, 74 did.

**How I'd have found it without the data dictionary:**

- Score each column alone on the training rows. `meds_dispensed` reaches an AUC of 0.953, and the next best, `glucose_mgdl`, 0.668. One yes/no column that beats seven clinical measurements together is not a lucky find.
- An odds ratio of 614 beside a next largest of about 2.
- Ask the clinic at what moment in the visit each column is filled in. This is the only one that also catches a leak too weak to stand out.

**What deploying it would cost.** At screening time nothing has been dispensed, so the column is empty for everyone. The last column of the table is that day: the model finds **0 of 55**, and at the
cost threshold it finds 8, for 8,592,000 PKR of mistakes against 2,468,000 for the honest one. The 96.7% would have been in the contract, and nothing would have raised an error.

I quote no R² for either model. It isn't defined for a yes/no outcome in the way Task C uses it.
