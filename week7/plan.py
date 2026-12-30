"""
Week 7 · The channel plan, in one place.

Every script that draws imports its colours from here, and partA_process.py
audits the same objects with channel_conflicts() and cvd_report(). So the plan
that is checked is the plan that is drawn, not a copy of it.
"""
from __future__ import annotations

import vizlib

P = vizlib.PALETTE

# Drawing order is by size of the service, and never changes with a filter.
MODES = ["Metro", "BRT", "Bus", "Ferry"]

# The course's three hues plus an Okabe–Ito orange. vizlib's own spare
# (#CC79A7) drops the worst deuteranopia pair to dE 7.5; this one keeps it at
# 11.0. It is pale on white, so every mode is also labelled by name wherever
# it appears: identity is never carried by colour alone.
MODE_COLOURS = {"Metro": P["series"][0], "BRT": P["series"][2],
                "Bus": P["series"][1], "Ferry": "#E69F00"}

# One entry per panel of partD_screen.png.
PANELS = [
    {"panel": "kpi"},                                   # text only
    {"panel": "modes", "x": "on-time %", "y": "mode", "hue": "mode",
     "shape": "quarter"},
    {"panel": "mix", "x": "share of departures", "y": "mode", "hue": "mode",
     "shape": "quarter"},
    {"panel": "map", "lightness": "boardings per 1,000 residents"},
    {"panel": "ridership", "x": "date", "y": "boardings per day",
     "hue": "mode"},
    {"panel": "fares", "x": "month", "y": "PKR per journey", "hue": "mode"},
]

SOURCE = ("Synthetic data generated for CDB601220 Week 7 (Federal Transit "
          "Authority case). Cleaned by partA_process.py.")
