# Week 7 · The Dashboard: one screen, six weeks

**Name:** Ali Afzal
**Roll No.:** SU92-BSAIM-F23-102
**Section:** BSAI · Section 7B
**Subject:** Data Visualization

My solution to the class task in [TASKS.md](TASKS.md). Four unchecked files from the Federal Transit Authority,
cleaned and turned into one screen for three readers. The published headline says punctuality is improving. It
rose 1.73 points, and all four modes got worse.

← [Back to all weeks](../README.md)

## Run it, in this order

```bash
cd week7
pip install -r requirements.txt     # pandas, numpy, matplotlib, plotly (versions inside)
python selfcheck.py                 # optional: toolkits and data load
python partA_process.py             # data/ -> audit -> clean/, partA_audit.txt, partA_decisions.md
python partB_charts.py              # clean/ -> partB_1.png .. partB_4.png
python partC_interactive.py         # clean/ -> partC_interactive.html, partC_default.png
python partD_screen.py              # clean/ -> partD_screen.png
python partF_cvd_audit.py           # partD_screen.png -> partF_cvd.png
```

Every path is relative to the script, so it runs from any checkout. `data/` holds the raw files exactly as the
course shipped them, and no script writes to it. `clean/` is written only by `partA_process.py`. All figures are
300 dpi with a source note.

## What's here

| File | Task | What it is |
|---|---|---|
| [partA_process.py](partA_process.py) | A | One script: raw → printed audit → one rule per defect → `clean/` |
| [partA_audit.txt](partA_audit.txt) | A, D | The printed audit, with `channel_conflicts()` and `cvd_report()` on the real channel plan |
| [partA_decisions.md](partA_decisions.md) | A | 18 decisions: what, how detected, rule, rows affected. Written by the script |
| [partB_charts.py](partB_charts.py) | B | [Trend](partB_1.png), [composition](partB_2.png), [map](partB_3.png), [distribution](partB_4.png) |
| [partC_interactive.py](partC_interactive.py) | C | The trend in Plotly: [interactive](partC_interactive.html) (works offline), [default state](partC_default.png) |
| [partC_contract.md](partC_contract.md) | C | What each control changes, what it doesn't, the way back, and what it must not invite |
| [partD_screen.py](partD_screen.py) | D | [The one screen](partD_screen.png), six panels |
| [partE_note.md](partE_note.md) | E | Message, reader, parameters with reasons, counterfactual |
| [partF_cvd_audit.py](partF_cvd_audit.py), [partF_readers.md](partF_readers.md) | F2 bonus | Colour-vision audit of the rendered screen: done. Five readers: **not asked yet** |
| [plan.py](plan.py) | A, D | The channel plan and palette. The audit checks the same object the charts import |

`vizlib.py`, `tslib.py`, `geolib.py` and `dashlib.py` are the course toolkits, unchanged.

## Every expected check, reproduced

The script asserts all 54 published numbers and stops if one is off. The main ones:

| Check | Expected | Mine |
|---|---|---|
| Register rows / population | 24 / 57,857,000 | ✓ |
| Boardings per 1,000 residents, pooled | 15,099 | ✓ |
| Routes attributed to every district served | 3.096× the network | ✓ |
| Rows in the other date format; read as the wrong day | 385; 155 | ✓ |
| Re-submitted rows; rows that can't happen; slots never filed | 30; 7; 63 | ✓ |
| Boardings, 12 months to 2026-08-31 | 845,531,940 | ✓ |
| Journeys / revenue, 18 months | 934,051,014 / 36,669,953,119 PKR | ✓ |
| Network on-time, 2025 Q2 → 2026 Q2 | 78.87% → 80.60% | ✓ |
| Within / mix | −1.10 / +2.82 points | ✓ |
| r(boardings, population) / r(rate, population) | +0.945 / +0.249 | ✓ |

## Three judgement calls worth knowing

- **The seven impossible rows.** They report more trips on time than were run. I blanked the on-time count and kept
  the row, because the day's boardings are ordinary. Dropping the rows would miss the published 845,531,940.
- **The map shows use, not need.** Boardings per resident follows stops per resident at r = +0.98, so the note
  tells the board not to read a high rate as unmet demand.
- **Four districts are in the register but on no route's list** (D04, D06, D07, D16). I reported it and changed neither
  file, because I can't tell which one is wrong.
