"""
Week 8 · What each column is for, in one place.

A CSV can't tell a measurement from arithmetic on measurements, or from
something written down afterwards. The data dictionary can, so its `kind` is
typed here once and every script imports it. The audit prints these lists with
the reason for each exclusion.
"""
from __future__ import annotations

import vizlib

P = vizlib.PALETTE

# One blood draw and one clinic visit: 25 columns.
LAB = ["bmi", "sbp_mmhg", "dbp_mmhg", "pulse_bpm", "glucose_mgdl", "glucose_mmol",
       "hba1c_pct", "chol_total_mgdl", "hdl_mgdl", "trig_mgdl", "ldl_calc_mgdl",
       "creatinine_mgdl", "egfr", "hb_gdl", "wbc_k", "platelets_k", "alt_u", "ast_u",
       "tsh_miu", "crp_mgl", "vitd_ngml", "ferritin_ngml", "albumin_gdl",
       "sodium_mmol", "potassium_mmol"]

# Arithmetic on other columns in the same row: no information of their own.
DERIVED = {"glucose_mmol": "glucose_mgdl ÷ 18.0182",
           "ldl_calc_mgdl": "chol_total − hdl − trig/5 (Friedewald)",
           "egfr": "computed from creatinine, age and sex"}

# Real numbers, but not about the patient's health.
NUISANCE = {"plate_well_noise": "measures the plate, not the patient",
            "machine_drift_units": "measures the analyser, not the patient",
            "assay_counts_raw": "raw photon counts, before conversion to a result",
            "income_household_pkr": "self-reported money, not a lab measurement"}

PANEL31 = LAB + ["activity_score", "age_years", *[c for c in NUISANCE]]
CORE24 = [c for c in PANEL31 if c not in DERIVED and c not in NUISANCE]

LABEL = "diagnosis"
AFTER = "meds_dispensed"            # written at the end of the visit
RANDOM = "questionnaire_arm"        # the registry's coin toss

SOURCE = ("Synthetic data generated for CDB601220 Week 8 (Ministry of Health "
          "screening drive). Cleaned by partA_process.py.")

assert len(LAB) == 25 and len(PANEL31) == 31 and len(CORE24) == 24

# Names for a reader who doesn't work in the lab.
NICE = {"bmi": "BMI", "sbp_mmhg": "Systolic pressure", "dbp_mmhg": "Diastolic pressure",
        "pulse_bpm": "Pulse", "glucose_mgdl": "Glucose", "hba1c_pct": "HbA1c",
        "chol_total_mgdl": "Total cholesterol", "hdl_mgdl": "HDL cholesterol",
        "trig_mgdl": "Triglycerides", "creatinine_mgdl": "Creatinine", "hb_gdl": "Haemoglobin",
        "wbc_k": "White cells", "platelets_k": "Platelets", "alt_u": "ALT", "ast_u": "AST",
        "tsh_miu": "TSH", "crp_mgl": "CRP", "vitd_ngml": "Vitamin D", "ferritin_ngml": "Ferritin",
        "albumin_gdl": "Albumin", "sodium_mmol": "Sodium", "potassium_mmol": "Potassium",
        "activity_score": "Activity score", "age_years": "Age"}
AREAS = {"Urban": P["series"][0], "Peri-urban": P["series"][1], "Rural": P["series"][2]}
