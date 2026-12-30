"""
Week 8 · Task A — raw -> audit -> clean/.

Reads the three raw CSVs and the GeoJSON in data/, prints an audit of each,
applies one rule per defect, and writes cleaned copies to clean/. The audit
also goes to partA_audit.txt and the decisions table to partA_decisions.md, so
every count in them comes from this run and not from my typing.

    python partA_process.py

The raw files are only ever read. Nothing in data/ is modified, and nothing is
imputed here: a blank leaves this script as a blank.
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

import edalib
import geolib
from columns import AFTER, CORE24, DERIVED, LAB, LABEL, NUISANCE, PANEL31, RANDOM

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "data")
CLEAN = os.path.join(HERE, "clean")
os.makedirs(CLEAN, exist_ok=True)

_audit = open(os.path.join(HERE, "partA_audit.txt"), "w", encoding="utf-8")


def say(*parts):
    """print() to the console and to partA_audit.txt at once."""
    line = " ".join(str(p) for p in parts)
    print(line)
    _audit.write(line + "\n")


def header(title):
    say("")
    say("=" * 74)
    say(title)
    say("=" * 74)


DECISIONS, CHECKS = [], []


def decide(file, what, detected, rule, n):
    DECISIONS.append((file, what, detected, rule, n if isinstance(n, str) else f"{n:,}"))


def check(label, got, expected):
    """One published checkpoint from TASKS.md. Collected, reported at the end."""
    if isinstance(got, tuple):
        got = tuple(getattr(v, "item", lambda v=v: v)() for v in got)
    CHECKS.append((label, got, expected, got == expected))


# =============================================================== 1. register
header("district_health.csv — the district register")
reg = pd.read_csv(os.path.join(RAW, "district_health.csv"))
feats = geolib.read_geojson(os.path.join(RAW, "regions.geojson"))
geo_name = {f["code"]: f["name"] for f in feats}
say(f"rows {len(reg)}, columns {reg.shape[1]}; exact duplicates {int(reg.duplicated().sum())}")
say("dtypes:", ", ".join(f"{c}={t}" for c, t in reg.dtypes.items()))
check("register rows", len(reg), 25)
reg_codes_as_filed = set(reg.code)

tidy = reg.code.str.replace(r"\s+", "", regex=True).str.upper()
n_reg_code = int((tidy != reg.code).sum())
say(f"codes typed another way: {[(a, b) for a, b in zip(reg.code, tidy) if a != b]}")
reg["code"] = tidy

extra = ~reg.code.isin(geo_name)
d00, host = reg[extra].iloc[0], reg[reg.code == "D17"].iloc[0]
ring = next(f["ring"] for f in feats if f["code"] == "D17")
inside = geolib._point_in_ring(d00.lon, d00.lat, ring)
say(f"row with no boundary: {d00.code} '{d00.district}', {d00.population:,} people; its point "
    f"falls inside D17 {host.district}: {inside}")
say(f"   population with it {reg.population.sum():,}, without it {reg.population[~extra].sum():,}")
check("population if the extra row is kept", int(reg.population.sum()), 60_747_000)
assert inside
reg = reg[~extra].sort_values("code").reset_index(drop=True)
assert dict(zip(reg.code, reg.district)) == geo_name
check("rows that describe a district", len(reg), 24)
check("population over the 24 districts", int(reg.population.sum()), 57_857_000)
check("screened / diagnosed", (int(reg.screened.sum()), int(reg.diagnosed.sum())),
      (2_953_788, 766_027))
rate = reg.diagnosed / reg.screened * 100
pooled = reg.diagnosed.sum() / reg.screened.sum() * 100
say("ranges of everything I divide by:")
for c in ("population", "households", "area_km2", "screened", "clinics"):
    say(f"   {c:<11} {reg[c].min():>12,.0f} – {reg[c].max():>12,.0f}")
say(f"positive rate, diagnosed ÷ screened: {rate.min():.2f}% – {rate.max():.2f}%; pooled "
    f"{pooled:.2f}%. The mean of the 24 rates is {rate.mean():.2f}%, which is not a rate")
check("pooled positive rate", round(pooled, 2), 25.93)
check("district range", (round(rate.min(), 2), round(rate.max(), 2)), (18.40, 35.16))
decide("district_health", "D00 'Qilabad Capital Territory' is not a district",
       "No boundary in `regions.geojson`; its point lies inside D17's polygon",
       "Drop the row. It isn't wrong, but it's a part of Qilabad (D17), so keeping it counts "
       "2,890,000 people twice", int(extra.sum()))
decide("district_health", "`code` typed 'd13' and 'D 20'",
       "Two codes missing from the boundary file", "Repair: strip spaces, upper-case. The "
       "district name matches the boundary file for both", n_reg_code)

# ================================================================ 2. batches
header("lab_batches.csv — the laboratory register")
bat = pd.read_csv(os.path.join(RAW, "lab_batches.csv"))
n_bat_dup = int(bat.duplicated().sum())
say(f"rows {len(bat)}, distinct batch_id {bat.batch_id.nunique()}, exact duplicates {n_bat_dup} "
    f"({bat.batch_id[bat.duplicated()].tolist()})")
check("batch rows / distinct ids", (len(bat), bat.batch_id.nunique()), (39, 38))
bat = bat.drop_duplicates()
decide("lab_batches", "B008 registered twice", "`duplicated()`: the rows are identical",
       "Drop the copy. Left in, a join would double every B008 patient", n_bat_dup)

say("machine labels as filed:", bat.machine.value_counts().to_dict())
check("machine labels as filed", bat.machine.nunique(), 6)
fixed = bat.machine.str.replace(" ", "-").str.capitalize()
n_machine = int((fixed != bat.machine).sum())
bat["machine"] = fixed
say("   after repair:", bat.machine.value_counts().to_dict())
check("machine labels after repair", bat.machine.nunique(), 4)
decide("lab_batches", "`machine` typed three ways: 'Cobas-c501', 'COBAS-C501', 'cobas c501'",
       "`value_counts()`: 6 labels for 4 analysers", "Repair: one spelling per model", n_machine)

# ================================================================== 3. panel
header("screening_panel.csv — as filed")
text = pd.read_csv(os.path.join(RAW, "screening_panel.csv"), dtype=str, keep_default_na=False)
df = pd.read_csv(os.path.join(RAW, "screening_panel.csv"))
n_text = df.select_dtypes(exclude="number").shape[1]
say(f"rows {len(df):,}, columns {df.shape[1]}: {n_text} read as text, {df.shape[1] - n_text} as numeric")
check("rows / columns", df.shape, (9300, 48))
check("columns read as text / numeric", (n_text, df.shape[1] - n_text), (14, 34))
au = edalib.audit_frame(df, key="patient_id")
say(au[["dtype", "missing", "distinct", "min", "max", "constant", "has_negative"]].to_string())

# ---- repeated keys, two findings ----------------------------------------
header("repeated patient_id: two findings, not one")
dr = edalib.duplicate_report(df, "patient_id")
for k, v in dr.items():
    say(f"   {k}: {v}")
check("distinct patient_id", dr["distinct_keys"], 9000)
check("byte-identical duplicates", dr["exact_duplicate_rows"], 240)
check("rows with a repeated key / surplus / conflicting",
      (dr["rows_with_repeated_key"], dr["surplus_rows"], dr["keys_whose_rows_conflict"]),
      (600, 300, 60))
check("prevalence as filed", round(df[LABEL].mean(), 4), 0.2584)

# ---- dates ----------------------------------------------------------------
header("visit_date: two formats in one column")
iso = df.visit_date.str.fullmatch(r"\d{4}-\d{2}-\d{2}")
dmy = df.visit_date.str.fullmatch(r"\d{2}/\d{2}/\d{4}")
assert (iso | dmy).all()
f1, f2 = (df.visit_date[dmy].str[:2].astype(int), df.visit_date[dmy].str[3:5].astype(int))
fail, silent = int((f1 > 12).sum()), int((f1 <= 12).sum())
say(f"yyyy-mm-dd {int(iso.sum()):,}, nn/nn/yyyy {int(dmy.sum())}; field 1 runs to {f1.max()}, "
    f"field 2 to {f2.max()}, so the day comes first")
say(f"   month-first would fail on {fail} and silently accept {silent}, of which "
    f"{int((f1 == f2).sum())} have day = month and land right by luck")
check("dates iso / dd-mm", (int(iso.sum()), int(dmy.sum())), (8767, 533))
check("month-first fails / silently wrong", (fail, silent), (339, 194))
df["visit_date"] = pd.to_datetime(df.visit_date.where(iso), format="%Y-%m-%d").fillna(
    pd.to_datetime(df.visit_date.where(dmy), format="%d/%m/%Y"))
last_visit = df.visit_date.max()
say(f"visits run {df.visit_date.min():%Y-%m-%d} → {last_visit:%Y-%m-%d}; "
    + ", ".join(f"{c} {g.min():%Y-%m-%d} → {g.max():%Y-%m-%d}"
                for c, g in df.groupby("cohort").visit_date))

# ---- the batch register, now that the visits have dates -------------------
bat["calibration_date"] = pd.to_datetime(bat.calibration_date)
future = bat.calibration_date > last_visit
say(f"calibration after the last visit: {bat[future][['batch_id', 'calibration_date']].values.tolist()}")
check("calibrations after the last visit", int(future.sum()), 1)
known = df.batch_id.isin(bat.batch_id)
orphan = df.batch_id[~known]
say(f"batch_id not in the register: {len(orphan)} rows, {orphan.nunique()} ids "
    f"({', '.join(sorted(orphan.unique()))})")
check("orphan batch rows / ids", (len(orphan), orphan.nunique()), (135, 7))
bat.loc[future, "calibration_date"] = pd.NaT
cal = df.batch_id.map(bat.set_index("batch_id").calibration_date)
before = float((df.visit_date < cal)[cal.notna()].mean())
say(f"   also: {before:.0%} of visits happened BEFORE their own batch's calibration date, and every "
    "batch spans months")

# ---- codes ----------------------------------------------------------------
header("operator codes, impossible values and blanks (rows as filed)")
say(edalib.code_scan(df).to_string(index=False))
say(f"   and by range: age_years = 0 in {int((df.age_years == 0).sum())}, sbp_mmhg = 0 in "
    f"{int((df.sbp_mmhg == 0).sum())}")
blank = df.isna().sum()
say("blanks:", blank[blank > 0].to_dict())
check("blanks", tuple(int(blank[c]) for c in ("hba1c_pct", "activity_score", "insurance", "bmi",
                                              "albumin_gdl")), (2381, 444, 338, 218, 154))
check("codes: hba1c -1 / vitd 9999 / ferritin -9",
      (int((df.hba1c_pct == -1).sum()), int((df.vitd_ngml == 9999).sum()),
       int((df.ferritin_ngml == -9).sum())), (265, 100, 74))
check("codes: age 999 / age 0 / sbp 0",
      (int((df.age_years == 999).sum()), int((df.age_years == 0).sum()),
       int((df.sbp_mmhg == 0).sum())), (42, 15, 12))
check("insurance: literal N/A / truly empty",
      (int((text.insurance == "N/A").sum()), int((text.insurance == "").sum())), (338, 0))
with_code = {c: df[c].mean() for c in ("hba1c_pct", "vitd_ngml", "age_years")}
CODES = {"hba1c_pct": [-1], "vitd_ngml": [9999], "ferritin_ngml": [-9], "age_years": [0, 999],
         "sbp_mmhg": [0]}
for c, codes in CODES.items():
    df[c] = df[c].astype(float).mask(df[c].isin(codes))
say("what the codes did to the mean:")
for c, m in with_code.items():
    say(f"   {c:<10} {m:8.3f} with the code in, {df[c].mean():8.3f} without")
check("means with the codes left in", tuple(round(with_code[c], 2) for c in with_code),
      (6.36, 128.23, 48.48))
check("means with the codes removed", tuple(round(df[c].mean(), 2) for c in with_code),
      (6.65, 20.94, 44.24))
check("hba1c unusable, blank or coded", int(df.hba1c_pct.isna().sum()), 2646)

say("")
say("the mechanism of the blanks, missingness_report():")
say(edalib.missingness_report(df, cols=["hba1c_pct", "activity_score", "bmi", "albumin_gdl",
                                        "vitd_ngml", "ferritin_ngml", "age_years", "insurance"]
                              ).to_string(index=False))
raw_h = pd.read_csv(os.path.join(RAW, "screening_panel.csv"), usecols=["hba1c_pct", "glucose_mgdl"])
g = raw_h.glucose_mgdl
say(f"   hba1c_pct has two kinds of hole. Mean glucose: {g[raw_h.hba1c_pct.isna()].mean():.1f} where "
    f"blank, {g[raw_h.hba1c_pct == -1].mean():.1f} where coded -1, {g[raw_h.hba1c_pct > 0].mean():.1f} "
    f"where measured, {g.mean():.1f} overall")
say("   so the blanks were chosen by the clinic and the -1s are the instrument failing at random. "
    "Priced in partB_imputation.md")
usable = raw_h.hba1c_pct > 0
check("mean glucose, hba1c usable / blank or coded",
      (round(g[usable].mean(), 1), round(g[~usable].mean(), 1)), (110.1, 90.2))

bmi_bad = (df.bmi < 12) | (df.bmi > 70)
bp_bad = (df.dbp_mmhg >= df.sbp_mmhg) | df.sbp_mmhg.isna()
real_bp = bp_bad & df.sbp_mmhg.notna()
say("")
say(f"bmi outside 12–70: {int(bmi_bad.sum())}, from {df.bmi[bmi_bad].min()} to {df.bmi[bmi_bad].max()}")
say(f"diastolic at or above systolic: {int(bp_bad.sum())} = {int(real_bp.sum())} real pairs + "
    f"{int(df.sbp_mmhg.isna().sum())} coded 0. In the {int(real_bp.sum())}, 'systolic' averages "
    f"{df.sbp_mmhg[real_bp].mean():.0f} and 'diastolic' {df.dbp_mmhg[real_bp].mean():.0f}: "
    "probably typed into each other's box")
check("bmi outside 12–70", int(bmi_bad.sum()), 44)
check("dbp >= sbp", int(bp_bad.sum()), 62)


def band_of(age):
    return pd.cut(age, [17, 29, 44, 59, 120], labels=["18-29", "30-44", "45-59", "60+"]).astype(object)


def ckd_epi(cr, age, sex):
    """The 2021 CKD-EPI equation, to see which age the clinic's eGFR used."""
    f = sex.str.strip().str.upper().str[0].eq("F").values
    k, a = np.where(f, 0.7, 0.9), np.where(f, -0.241, -0.302)
    return (142 * np.minimum(cr / k, 1) ** a * np.maximum(cr / k, 1) ** -1.2
            * 0.9938 ** age * np.where(f, 1.012, 1))


has_age = df.age_years.notna()
wrong_band = has_age & (band_of(df.age_years) != df.age_band)
gap = (ckd_epi(df.creatinine_mgdl, df.age_years, df.sex) - df.egfr).abs()
say(f"age_band disagrees with age_years: {int(wrong_band.sum())} of {int(has_age.sum()):,} rows with "
    "a usable age")
say(f"   which one is right? eGFR was computed from age. Recomputed from age_years it matches the filed "
    f"eGFR to {gap[wrong_band].max():.1f} in all {int(wrong_band.sum())} rows, so age_years is right "
    "and the band is wrong")
check("age_band disagrees / usable ages", (int(wrong_band.sum()), int(has_age.sum())), (159, 9243))

# ---- text columns ---------------------------------------------------------
header("spellings, and the joins")
for c, n in (("sex", 8), ("smoking", 12), ("diet_quality", 6), ("district_code", 26),
             ("district_name", 62)):
    say(f"   {c}: {df[c].nunique()} spellings" + ("" if c.startswith("district")
                                                  else f" {df[c].value_counts().to_dict()}"))
    check(f"spellings of {c}", df[c].nunique(), n)
joined = int(df.district_code.isin(reg_codes_as_filed).sum())
say(f"district_code joins to district_health.csv as filed: {joined:,} of {len(df):,}")
check("district join, both as filed", joined, 8600)

SMOKE = {"never": "never", "non-smoker": "never", "current": "current", "smoker": "current",
         "former": "former", "ex-smoker": "former"}
new = pd.DataFrame({
    "sex": df.sex.str.strip().str.upper().str[0],
    "smoking": df.smoking.str.strip().str.lower().map(SMOKE),
    "diet_quality": df.diet_quality.str.strip(),
    "district_code": df.district_code.str.replace(r"\s+", "", regex=True).str.upper(),
    "insurance": df.insurance.fillna("not stated"),
})
new["district_name"] = new.district_code.map(reg.set_index("code").district)
assert new.notna().all().all()
norm = df.district_name.str.lower().str.replace(r"[\s-]+", " ", regex=True).str.strip()
assert (norm == new.district_name.str.lower()).all(), "a typed name contradicts its code"
say("every typed district name matches its code once case, spaces and hyphens are ignored")
changed = {c: int((new[c] != df[c]).sum()) for c in new}
say("cells repaired:", changed)
df[new.columns] = new
check("district join after repair", int(df.district_code.isin(reg.code).sum()), 9300)

commas = int(df.assay_counts_raw.str.contains(",").sum())
df["assay_counts_raw"] = df.assay_counts_raw.str.replace(",", "").astype(int)
say(f"assay_counts_raw: text in all {commas:,} rows because of thousands separators ('25,817'); now "
    f"{df.assay_counts_raw.min():,} – {df.assay_counts_raw.max():,}")

# ---- derived, dependent, near-constant -----------------------------------
header("derived, dependent and near-constant columns")
tw = edalib.twin_columns(df, PANEL31)
say("pairs above |r| = 0.95:", tw["pairs"])
say("exact linear combinations of the others:", [c for c, _ in tw["dependent"]])
say("   two sets: {glucose_mgdl, glucose_mmol} and {chol_total, hdl, trig, ldl_calc}")
cm = df[PANEL31].corr().abs().values[np.triu_indices(31, 1)]
fr = (df.ldl_calc_mgdl - (df.chol_total_mgdl - df.hdl_mgdl - df.trig_mgdl / 5)).abs().max()
say(f"pairs above 0.80: {int((cm > .8).sum())}; Friedewald residual at most {fr:.2f}; negative "
    f"calculated LDL in {int((df.ldl_calc_mgdl < 0).sum())} rows, where the equation breaks down")
check("pairs above 0.95 / dependent columns", (tw["n_pairs"], tw["n_dependent"]), (2, 6))
check("r(glucose_mgdl, glucose_mmol)", tw["pairs"][0][2], 0.999999)
check("Friedewald residual", round(fr, 2), 0.14)
cc = edalib.constant_columns(df)
flat = cc[cc.near_constant].column.tolist()
no_consent = int((df.consent_flag == 0).sum())
say(f"one distinct value: {[c for c in df if df[c].nunique() == 1]} ('{df.panel_version.iloc[0]}'); "
    f"near-constant: {flat}, {no_consent} rows of {len(df):,} carry 0")
check("constant / near-constant", ([c for c in df if df[c].nunique() == 1], flat, no_consent),
      (["panel_version"], ["consent_flag"], 6))
say("kept in the file, kept out of the analysis:")
for c, why in {**DERIVED, **NUISANCE}.items():
    say(f"   {c:<21} {why}")
say(f"   {AFTER:<21} recorded after the decision it would predict")
say(f"   {RANDOM:<21} a randomised assignment: Task E's test bench")

# ==================================================================== 4. clean
header("the clean pass")
n0 = len(df)
clean = df.drop_duplicates()
n_exact = n0 - len(clean)
clean = clean.sort_values(["patient_id", "visit_date"], kind="stable")
older = clean.duplicated("patient_id", keep="last")
pairs = clean[clean.duplicated("patient_id", keep=False)].groupby("patient_id")
days = (pairs.visit_date.max() - pairs.visit_date.min()).dt.days
dg = pairs.glucose_mgdl.last() - pairs.glucose_mgdl.first()
flips = int((pairs[LABEL].nunique() > 1).sum())
clean = clean[~older].reset_index(drop=True)
say(f"exact copies dropped {n_exact}, earlier of two disagreeing visits dropped {int(older.sum())}, "
    f"{len(clean):,} patients left")
say(f"   the disagreeing visits are {days.min()}–{days.max()} days apart: a second visit, not a typo. "
    f"Glucose changes by {dg.mean():+.1f} on average ({dg.abs().max():.1f} at most); the diagnosis "
    f"changes in {flips}")
check("rows after cleaning", len(clean), 9000)
check("prevalence after cleaning", (round(clean[LABEL].mean(), 4), int(clean[LABEL].sum())),
      (0.2590, 2331))
check("sex", clean.sex.value_counts().to_dict(), {"F": 4604, "M": 4396})
check("smoking", clean.smoking.value_counts().to_dict(),
      {"never": 5221, "current": 2062, "former": 1717})
check("districts", (clean.district_code.nunique(), clean.district_name.nunique()), (24, 24))

bmi_c = (clean.bmi < 12) | (clean.bmi > 70)
bp_c = clean.dbp_mmhg >= clean.sbp_mmhg
swapped = clean.sbp_mmhg.where(~bp_c, clean.dbp_mmhg).corr(clean.dbp_mmhg.where(~bp_c, clean.sbp_mmhg))
clean["bmi"] = clean.bmi.mask(bmi_c)
clean["dbp_mmhg"] = clean.dbp_mmhg.astype(float)
clean.loc[bp_c, ["sbp_mmhg", "dbp_mmhg"]] = np.nan
r_bp = clean.sbp_mmhg.corr(clean.dbp_mmhg)
say(f"r(systolic, diastolic): {r_bp:.4f} with the {int(bp_c.sum())} contradictory pairs blanked, "
    f"{swapped:.4f} if they were swapped back")
check("r(sbp, dbp)", round(r_bp, 4), 0.9232)

as_filed = clean.groupby("age_band")[LABEL].agg(["size", "mean"])
check("prevalence by age_band as filed", tuple(as_filed["mean"].round(4)),
      (0.1275, 0.1997, 0.3077, 0.4352))
known_age = clean.age_years.notna()
fix_band = known_age & (band_of(clean.age_years) != clean.age_band)
clean["age_band"] = band_of(clean.age_years).where(known_age, clean.age_band)
rebanded = clean.groupby("age_band")[LABEL].agg(["size", "mean"])
say("prevalence by age band, as filed → recomputed from age_years:")
for b in as_filed.index:
    say(f"   {b:<6} n {as_filed['size'][b]:,} → {rebanded['size'][b]:,}   "
        f"{as_filed['mean'][b]:.4f} → {rebanded['mean'][b]:.4f}")

# ---- the rule the brief doesn't list ------------------------------------
X = clean[PANEL31]
ref = edalib.pca_fit(X.fillna(X.median()).values)[2] * 100
full_ref = int(X.dropna().shape[0])
neg_v, neg_h = clean.vitd_ngml <= 0, clean.hdl_mgdl <= 0
say("")
say(f"concentrations at or below zero: vitd_ngml {int(neg_v.sum())}, hdl_mgdl {int(neg_h.sum())}")
clean["vitd_ngml"] = clean.vitd_ngml.mask(neg_v)
clean["hdl_mgdl"] = clean.hdl_mgdl.mask(neg_h)
clean["ldl_calc_mgdl"] = clean.ldl_calc_mgdl.mask(neg_h)         # its parent is gone
X = clean[PANEL31]
mine = edalib.pca_fit(X.fillna(X.median()).values)[2] * 100
say(f"   the brief's reference keeps them. Before this rule: {full_ref:,} complete rows, PC1–PC3 "
    f"{', '.join(f'{v:.2f}' for v in ref[:3])}%. After it: {len(X.dropna()):,} and "
    f"{', '.join(f'{v:.2f}' for v in mine[:3])}%")
check("complete rows before the last rule", full_ref, 5679)
check("standardised PC1/PC2/PC3 before the last rule", tuple(round(v, 2) for v in ref[:3]),
      (17.15, 11.43, 10.80))

clean["batch_known"] = clean.batch_id.isin(bat.batch_id)
clean = clean.drop(columns="panel_version")
nc = clean[clean.consent_flag == 0]
say(f"consent_flag = 0: {len(nc)} patients, {int(nc[LABEL].sum())} positive. Prevalence without them "
    f"{clean[clean.consent_flag == 1][LABEL].mean():.4f}")
say(f"the panel is a sample: {len(clean):,} of the {reg.screened.sum():,} people the register says were "
    f"screened ({len(clean) / reg.screened.sum():.2%}). Positive {clean[LABEL].mean():.2%} here, "
    f"{pooled:.2f}% there")

# ---- write ---------------------------------------------------------------
clean.to_csv(os.path.join(CLEAN, "screening_panel.csv"), index=False, date_format="%Y-%m-%d")
bat.to_csv(os.path.join(CLEAN, "lab_batches.csv"), index=False, date_format="%Y-%m-%d")
reg.to_csv(os.path.join(CLEAN, "district_health.csv"), index=False)
back = pd.read_csv(os.path.join(CLEAN, "screening_panel.csv"))
assert back.patient_id.is_unique and len(back) == 9000 and not back.insurance.isna().any()

# ============================================================== 5. decisions
F = "screening_panel"
decide(F, "240 rows are byte-for-byte copies", "`duplicate_report()`",
       "Drop the copy: a re-submission is one visit filed twice", n_exact)
decide(F, "60 patients have two rows that disagree",
       f"`duplicate_report()`: only date, glucose and systolic differ, {days.min()}–{days.max()} days apart",
       f"Keep the latest visit. Cost: 60 earlier readings; the diagnosis changes in {flips}. All "
       "duplicates together move prevalence by 0.06 points, but Task E shows small samples where a "
       "row seen twice matters", int(older.sum()))
decide(F, "`visit_date` is text in two formats",
       f"Regex. In the 533 slash dates field 1 reaches {f1.max()} and field 2 never passes {f2.max()}",
       f"Parse each format explicitly, day first. Month-first would fail on {fail} and silently misdate "
       f"{silent}", int(dmy.sum()))
decide(F, "`district_code` typed 'd13' and 'D 20'",
       f"The join: {joined:,} of 9,300 rows match the register as filed",
       "Repair: strip spaces, upper-case. All 9,300 match, and every district name agrees with its code",
       changed["district_code"])
decide(F, "`district_name` typed 62 ways for 24 districts", "`nunique()` against the register",
       "Repair: take the name from the register by code", changed["district_name"])
decide(F, "`sex` 8 spellings, `smoking` 12, `diet_quality` 6", "`value_counts()`",
       "Repair to F/M, never/current/former, poor/fair/good. One judgement: 'non-smoker' is read as "
       "never, though it could hide a former smoker",
       changed["sex"] + changed["smoking"] + changed["diet_quality"])
decide(F, "`insurance` shows 338 blanks that aren't blank", "Read once with `keep_default_na=False`: the "
       "file says 'N/A' 338 times", "Label them 'not stated'. Not merged with 'none', which means the "
       "patient has no insurance", changed["insurance"])
decide(F, "Codes: `hba1c_pct` −1, `vitd_ngml` 9999, `ferritin_ngml` −9, `age_years` 0 and 999, `sbp_mmhg` 0",
       "`code_scan()`, and the range of every column", "Set to missing, never averaged. 100 codes alone move "
       "mean vitamin D from 20.9 to 128.2", 265 + 100 + 74 + 57 + 12)
decide(F, "`bmi` outside 12–70", "Range check: 3.2 to 118.5", "Set to missing. I can't state the true value",
       int(bmi_bad.sum()))
decide(F, "Diastolic pressure at or above systolic", "Compare the two columns",
       "Set **both** to missing. They look swapped, but the file can't prove which box was wrong. Swapping "
       f"them back would give r = {swapped:.4f} instead of {r_bp:.4f}", int(bp_bad.sum()))
decide(F, "`age_band` contradicts `age_years`",
       "Recompute the band. To see which is right, recompute eGFR from `age_years`: it matches the filed eGFR "
       "in every one of these rows", "Repair the band from the age. Where the age is a code, keep the filed band",
       int(wrong_band.sum()))
decide(F, "Vitamin D or HDL at or below zero (not in the brief's list)",
       "Range check: no living patient has a negative concentration", "Set to missing, and the LDL computed from "
       f"that HDL with it. Cost: complete rows {full_ref:,} → {len(X.dropna()):,}, PC3 {ref[2]:.2f}% → "
       f"{mine[2]:.2f}%, nothing else moves", int(neg_v.sum() + neg_h.sum()))
decide(F, "`assay_counts_raw` is text", "`audit_frame()`: the one text column with no business being text",
       "Repair: remove the thousands separators", commas)
decide(F, "7 `batch_id` values aren't in the lab register", "Anti-join on `batch_id`",
       "Keep the rows, flag them `batch_known = False`. The blood results don't depend on the register",
       len(orphan))
decide(F, "`panel_version` never varies", "`nunique() == 1`: 'v3.2' in every row",
       "Drop the column. It can't distinguish any patient from any other", "1 column")
decide(F, "`consent_flag` barely varies: 6 patients said no", "`constant_columns()`, which is scale-free",
       "Keep the column and the rows, never model on it. These 6 agreed to screening, not to research, so the "
       "Ministry must leave them out of anything published as research", "1 column, 6 rows")
decide(F, "`glucose_mmol`, `ldl_calc_mgdl`, `egfr` are arithmetic on other columns",
       "Dictionary, and `twin_columns()`: 6 columns in 2 dependent sets. eGFR is non-linear, so only the "
       "dictionary shows it", "Keep in the file, leave out of the heatmap, PCA and models: they would vote "
       "twice for one measurement", "3 columns")
decide(F, "Analyser noise, drift, raw counts and household income sit among the lab results",
       "Dictionary, and the raw variances", "Keep in the file, leave out of PCA and models: none measures the "
       "patient's health", "4 columns")
decide(F, "`meds_dispensed` was written after the diagnosis", "Dictionary `kind` = after; r = +0.92 with the label",
       "Keep in the file, never an input to a model (Task E1)", "1 column")
decide("lab_batches", "B005 was calibrated in March 2027, after the drive ended",
       "Compare with the last visit, " + f"{last_visit:%Y-%m-%d}", "Set the date to missing. 2026 is a likely "
       "typo, but I can't prove it", int(future.sum()))
decide("lab_batches", f"{before:.0%} of visits happened before their own batch was calibrated",
       "Join, then compare the dates", "Report it, change nothing. This register can't show that a result came "
       "from a calibrated machine, and nobody should cite it for that", int((df.visit_date < cal).sum()))

header(f"published checkpoints: {sum(c[3] for c in CHECKS)} of {len(CHECKS)} match")
for label, got, exp, ok in CHECKS:
    say(f"   {'PASS' if ok else 'FAIL'}  {label}: {got}" + ("" if ok else f"  (expected {exp})"))

lines = ["# Task A · Decisions table", "",
         "**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B", "",
         "Written by `partA_process.py`. Every count comes from the run, not from typing. Counts are rows as filed "
         "(9,300) unless the row says otherwise.", "",
         "| # | File | What | How I detected it | Rule applied | Affected |", "|---|---|---|---|---|---|"]
lines += [f"| {i} | `{f}` | {w} | {h} | {r} | {n} |" for i, (f, w, h, r, n) in enumerate(DECISIONS, 1)]
lines += ["", "**Repaired** (the true value can be stated): codes, names, spellings, dates, age bands, thousands "
          "separators.  ",
          f"**Dropped rows** (counted twice if kept): {n_exact} copies, {int(older.sum())} earlier visits, 1 batch, "
          "1 register row.  ",
          "**Made missing, never zero**: every operator code, impossible BMI, contradictory pressure and negative "
          "concentration.  ",
          "**Dropped columns**: 1 (`panel_version`). Eight more stay in the file but out of the analysis, each "
          "with its reason above."]
with open(os.path.join(HERE, "partA_decisions.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
say("")
say(f"wrote clean/ ({', '.join(sorted(os.listdir(CLEAN)))}), partA_audit.txt, partA_decisions.md")
_audit.close()
assert all(c[3] for c in CHECKS), "a published checkpoint does not match"
