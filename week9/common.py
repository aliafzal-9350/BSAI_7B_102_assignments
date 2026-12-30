"""
common — the column lists, the loaders and the figure footer that every part
of Week 9 shares. No solver and no metric lives here; those are in mylib.py.
"""
from __future__ import annotations

import os

import pandas as pd

import reglib
import vizlib

HERE = os.path.dirname(os.path.abspath(__file__))
P = vizlib.PALETTE
SOURCE = "Synthetic data generated for CDB601220 Week 9 (Federal Ministry of Health)."

# what may enter a model, by the rule in partA_rules.md
COST = "annual_cost_pkr"
MEASURED = ["age_years", "bmi", "severity_index", "chronic_conditions", "visits_year", "days_inpatient",
            "distance_km", "insured", "income_household_pkr"]
COMPONENTS = ["cost_outpatient_pkr", "cost_inpatient_pkr", "cost_pharmacy_pkr"]     # parts of the target
CLINICAL = ["age_years", "bmi", "glucose_mgdl", "sbp_mmhg", "family_history", "smoker", "activity_hrs_week"]
AFTER = "meds_dispensed"                                                            # recorded after the target


def path(name):
    """A file next to the scripts, wherever the checkout is."""
    return os.path.join(HERE, name)


def costs():
    return pd.read_csv(path("data/clinic_costs.csv"))


def screening():
    return pd.read_csv(path("data/screening_outcomes.csv"))


def cost_matrix(df, extra=(), drop_first=True):
    """The nine measured columns, an intercept and region. East is the baseline."""
    return reglib.design_matrix(df, MEASURED + list(extra), ["region"], drop_first=drop_first)


def screen_matrix(df, extra=()):
    """The seven clinical columns, an intercept and sex. F is the baseline."""
    return reglib.design_matrix(df, CLINICAL + list(extra), ["sex"], drop_first=True)


def headline(fig, text, y=0.985):
    fig.suptitle(text, fontsize=12, fontweight="bold", x=0.01, y=y, ha="left", va="top", color=P["ink"])


def finish(fig, name, decision, note):
    """The decision the figure supports, the parameters used, the source; 300 dpi."""
    fig.text(0.01, -0.005, f"Supports: {decision}", fontsize=8.5, style="italic", color=P["ink"], va="top")
    vizlib.save_fig(fig, path(name), note=f"{note}\n{SOURCE}")
    import matplotlib.pyplot as plt
    plt.close(fig)
    print(f"wrote {name}")


def write(name, text):
    with open(path(name), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print(f"wrote {name}")


def minus(text):
    """Typographic minus signs in front of numbers, hyphens left alone."""
    import re
    return re.sub(r"(?<![\w.])-(?=[\d.])", "−", text)
