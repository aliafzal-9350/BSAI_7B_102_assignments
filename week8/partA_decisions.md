# Task A · Decisions table

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B

Written by `partA_process.py`. Every count comes from the run, not from typing. Counts are rows as filed (9,300) unless the row says otherwise.

| # | File | What | How I detected it | Rule applied | Affected |
|---|---|---|---|---|---|
| 1 | `district_health` | D00 'Qilabad Capital Territory' is not a district | No boundary in `regions.geojson`; its point lies inside D17's polygon | Drop the row. It isn't wrong, but it's a part of Qilabad (D17), so keeping it counts 2,890,000 people twice | 1 |
| 2 | `district_health` | `code` typed 'd13' and 'D 20' | Two codes missing from the boundary file | Repair: strip spaces, upper-case. The district name matches the boundary file for both | 2 |
| 3 | `lab_batches` | B008 registered twice | `duplicated()`: the rows are identical | Drop the copy. Left in, a join would double every B008 patient | 1 |
| 4 | `lab_batches` | `machine` typed three ways: 'Cobas-c501', 'COBAS-C501', 'cobas c501' | `value_counts()`: 6 labels for 4 analysers | Repair: one spelling per model | 2 |
| 5 | `screening_panel` | 240 rows are byte-for-byte copies | `duplicate_report()` | Drop the copy: a re-submission is one visit filed twice | 240 |
| 6 | `screening_panel` | 60 patients have two rows that disagree | `duplicate_report()`: only date, glucose and systolic differ, 3–32 days apart | Keep the latest visit. Cost: 60 earlier readings; the diagnosis changes in 0. All duplicates together move prevalence by 0.06 points, but Task E shows small samples where a row seen twice matters | 60 |
| 7 | `screening_panel` | `visit_date` is text in two formats | Regex. In the 533 slash dates field 1 reaches 31 and field 2 never passes 11 | Parse each format explicitly, day first. Month-first would fail on 339 and silently misdate 194 | 533 |
| 8 | `screening_panel` | `district_code` typed 'd13' and 'D 20' | The join: 8,600 of 9,300 rows match the register as filed | Repair: strip spaces, upper-case. All 9,300 match, and every district name agrees with its code | 656 |
| 9 | `screening_panel` | `district_name` typed 62 ways for 24 districts | `nunique()` against the register | Repair: take the name from the register by code | 1,127 |
| 10 | `screening_panel` | `sex` 8 spellings, `smoking` 12, `diet_quality` 6 | `value_counts()` | Repair to F/M, never/current/former, poor/fair/good. One judgement: 'non-smoker' is read as never, though it could hide a former smoker | 4,497 |
| 11 | `screening_panel` | `insurance` shows 338 blanks that aren't blank | Read once with `keep_default_na=False`: the file says 'N/A' 338 times | Label them 'not stated'. Not merged with 'none', which means the patient has no insurance | 338 |
| 12 | `screening_panel` | Codes: `hba1c_pct` −1, `vitd_ngml` 9999, `ferritin_ngml` −9, `age_years` 0 and 999, `sbp_mmhg` 0 | `code_scan()`, and the range of every column | Set to missing, never averaged. 100 codes alone move mean vitamin D from 20.9 to 128.2 | 508 |
| 13 | `screening_panel` | `bmi` outside 12–70 | Range check: 3.2 to 118.5 | Set to missing. I can't state the true value | 44 |
| 14 | `screening_panel` | Diastolic pressure at or above systolic | Compare the two columns | Set **both** to missing. They look swapped, but the file can't prove which box was wrong. Swapping them back would give r = 0.9231 instead of 0.9232 | 62 |
| 15 | `screening_panel` | `age_band` contradicts `age_years` | Recompute the band. To see which is right, recompute eGFR from `age_years`: it matches the filed eGFR in every one of these rows | Repair the band from the age. Where the age is a code, keep the filed band | 159 |
| 16 | `screening_panel` | Vitamin D or HDL at or below zero (not in the brief's list) | Range check: no living patient has a negative concentration | Set to missing, and the LDL computed from that HDL with it. Cost: complete rows 5,679 → 5,665, PC3 10.80% → 10.78%, nothing else moves | 17 |
| 17 | `screening_panel` | `assay_counts_raw` is text | `audit_frame()`: the one text column with no business being text | Repair: remove the thousands separators | 9,300 |
| 18 | `screening_panel` | 7 `batch_id` values aren't in the lab register | Anti-join on `batch_id` | Keep the rows, flag them `batch_known = False`. The blood results don't depend on the register | 135 |
| 19 | `screening_panel` | `panel_version` never varies | `nunique() == 1`: 'v3.2' in every row | Drop the column. It can't distinguish any patient from any other | 1 column |
| 20 | `screening_panel` | `consent_flag` barely varies: 6 patients said no | `constant_columns()`, which is scale-free | Keep the column and the rows, never model on it. These 6 agreed to screening, not to research, so the Ministry must leave them out of anything published as research | 1 column, 6 rows |
| 21 | `screening_panel` | `glucose_mmol`, `ldl_calc_mgdl`, `egfr` are arithmetic on other columns | Dictionary, and `twin_columns()`: 6 columns in 2 dependent sets. eGFR is non-linear, so only the dictionary shows it | Keep in the file, leave out of the heatmap, PCA and models: they would vote twice for one measurement | 3 columns |
| 22 | `screening_panel` | Analyser noise, drift, raw counts and household income sit among the lab results | Dictionary, and the raw variances | Keep in the file, leave out of PCA and models: none measures the patient's health | 4 columns |
| 23 | `screening_panel` | `meds_dispensed` was written after the diagnosis | Dictionary `kind` = after; r = +0.92 with the label | Keep in the file, never an input to a model (Task E1) | 1 column |
| 24 | `lab_batches` | B005 was calibrated in March 2027, after the drive ended | Compare with the last visit, 2026-09-23 | Set the date to missing. 2026 is a likely typo, but I can't prove it | 1 |
| 25 | `lab_batches` | 32% of visits happened before their own batch was calibrated | Join, then compare the dates | Report it, change nothing. This register can't show that a result came from a calibrated machine, and nobody should cite it for that | 2,850 |

**Repaired** (the true value can be stated): codes, names, spellings, dates, age bands, thousands separators.  
**Dropped rows** (counted twice if kept): 240 copies, 60 earlier visits, 1 batch, 1 register row.  
**Made missing, never zero**: every operator code, impossible BMI, contradictory pressure and negative concentration.  
**Dropped columns**: 1 (`panel_version`). Eight more stay in the file but out of the analysis, each with its reason above.
