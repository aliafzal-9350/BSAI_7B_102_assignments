"""
Week 8 · Task C — four figures, four kinds of question.

    C1  distribution   CRP, and what a histogram and a fence each hide
    C2  relationship   activity against cholesterol: the reversal
    C3  structure      the correlation triangle of the 24 measured columns
    C4  map            positive tests per person screened, by district

Reads only clean/ (un-imputed: a blank stays out of the pair it is missing
from), so run partA_process.py first.

    python partC_figures.py
"""
from __future__ import annotations

import contextlib
import io
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Rectangle

import edalib
import geolib
import vizlib
from columns import AREAS, CORE24, NICE, P, SOURCE

HERE = os.path.dirname(os.path.abspath(__file__))
vizlib.style_defaults()
df = pd.read_csv(os.path.join(HERE, "clean", "screening_panel.csv"))
reg = pd.read_csv(os.path.join(HERE, "clean", "district_health.csv")).set_index("code")


def finish(fig, name, decision, note):
    """The decision caption, then the source note, then 300 dpi."""
    fig.text(0.01, -0.005, f"Supports: {decision}", fontsize=8.5, style="italic", color=P["ink"], va="top")
    vizlib.save_fig(fig, os.path.join(HERE, name), note=f"{note}\n{SOURCE}")
    plt.close(fig)
    print(f"wrote {name}")


def headline(fig, text, y=0.985):
    fig.suptitle(text, fontsize=12, fontweight="bold", x=0.01, y=y, ha="left", va="top", color=P["ink"])


for kind in ("deutan", "protan", "tritan"):
    with contextlib.redirect_stdout(io.StringIO()):
        vizlib.cvd_report(list(AREAS.values()), kind)
    d = vizlib.worst_pair(list(AREAS.values()), kind)[-1]
    print(f"area colours, {kind}: closest pair {d:.1f} -> {vizlib.verdict(d)}")
    assert d >= 8

# ======================================================== C1 · distribution
x = df.crp_mgl
f = edalib.outlier_fences(x)
assert (f["iqr_flagged"], f["z_flagged"], f["both"], f["iqr_only"], f["z_only"]) == (520, 161, 161, 359, 0)
iqr_hi, z_hi = f["iqr_fence"][1], f["z_fence"][1]
FINE, COARSE = 0.5, 4.0

fig, (ax, bx) = plt.subplots(2, 1, figsize=(9.4, 5.4), sharex=True,
                             gridspec_kw={"height_ratios": [5, 1], "hspace": 0.10})
fig.subplots_adjust(left=0.08, right=0.98, top=0.84, bottom=0.10)
edges = np.arange(0, 44 + FINE, FINE)
n_fine, _, _ = ax.hist(x, bins=edges, color=P["series"][0], edgecolor="white", lw=0.4)
n_coarse, e_coarse = np.histogram(x, bins=np.arange(0, 44 + COARSE, COARSE))
ax.stairs(n_coarse * FINE / COARSE, e_coarse, color=P["ink"], lw=1.4)
peak = edges[n_fine.argmax()]
ax.annotate(f"Same data in {COARSE:.0f} mg/L bins: the peak at\n{peak:.1f}–{peak + FINE:.1f} mg/L vanishes",
            xy=(4.0, n_coarse[0] * FINE / COARSE), xytext=(13.5, n_fine.max() * 0.90), fontsize=8.5, va="center",
            color=P["ink"], arrowprops=dict(arrowstyle="-", color=P["ink"], lw=0.8))
for v, lab, y in ((iqr_hi, f"1.5 × IQR fence, {iqr_hi:.1f} mg/L\nflags {f['iqr_flagged']} patients", 0.62),
                  (z_hi, f"3 sd rule, {z_hi:.1f} mg/L\nflags {f['z_flagged']} of the same patients", 0.36)):
    for a in (ax, bx):
        a.axvline(v, color=P["ink_soft"], lw=1, ls="--")
    ax.annotate(lab, xy=(v, n_fine.max() * y), xytext=(13.5, n_fine.max() * y), fontsize=8.5, va="center",
                color=P["ink"], arrowprops=dict(arrowstyle="-", color=P["ink_soft"], lw=0.8))
ax.set_ylabel(f"Patients per {FINE} mg/L")
ax.set_ylim(0, n_fine.max() * 1.05)
ax.grid(axis="x", visible=False)
bx.boxplot(x, orientation="horizontal", widths=0.55, whis=1.5, patch_artist=True,
           boxprops=dict(facecolor=P["grid"], edgecolor=P["ink"]), medianprops=dict(color=P["ink"], lw=2),
           whiskerprops=dict(color=P["ink"]), capprops=dict(color=P["ink"]),
           flierprops=dict(marker="|", ms=5, markeredgecolor=P["ink_soft"], alpha=0.5))
bx.plot(x.mean(), 1, "D", ms=5, mfc="white", mec=P["ink"])
bx.set_yticks([])
bx.set_xlim(0, 44)
bx.grid(visible=False)
bx.set_xlabel("C-reactive protein (CRP), mg/L: a sign of inflammation")
headline(fig, f"Half the patients have CRP under {x.median():.1f} mg/L. Which “outlier” rule you use\n"
              f"decides whether {f['iqr_flagged']} people are flagged, or {f['z_flagged']}")
finish(fig, "partC_1.png",
       f"how many repeat CRP tests to budget for. Name the rule first: the two differ by {f['iqr_only']} patients.",
       f"n = {f['n']:,}, no blanks. Skew {x.skew():.2f}, so quote the median {x.median():.2f} (line in the box) and not the "
       f"mean {x.mean():.2f} (diamond).\nBox = middle half, whiskers to 1.5 × IQR. The box alone hides the shape; the bars "
       f"alone depend on the bin width. Neither rule says a patient is ill: both only say the value is far from the rest.")

# ====================================================== C2 · the reversal
pw = edalib.pooled_vs_within(df, "activity_score", "chol_total_mgdl", "urban_rural")
g = pw["groups"].set_index("urban_rural")
print(g.to_string(), "\npooled", pw["pooled_r"], "within", pw["within_r_weighted"], "reversal", pw["reversal"])
assert pw["reversal"] and pw["n"] == 8570 and pw["pooled_r"] == 0.2518 and pw["within_r_weighted"] == -0.7397
d = df.dropna(subset=["activity_score", "chol_total_mgdl"]).sample(frac=1, random_state=8)   # no area on top
fig, ax = plt.subplots(figsize=(9.4, 5.8))
fig.subplots_adjust(left=0.08, right=0.98, top=0.86, bottom=0.10)
ax.scatter(d.activity_score, d.chol_total_mgdl, s=5, lw=0, alpha=0.28, c=d.urban_rural.map(AREAS))
for area, colour in AREAS.items():
    s = d[d.urban_rural == area]
    lo, hi = s.activity_score.quantile([.01, .99])
    b, a = np.polyfit(s.activity_score, s.chol_total_mgdl, 1)
    ax.plot([lo, hi], [a + b * lo, a + b * hi], color="white", lw=5, solid_capstyle="round")
    ax.plot([lo, hi], [a + b * lo, a + b * hi], color=colour, lw=2.8, solid_capstyle="round")
    ax.text(lo - 1, a + b * lo + 6, f"{area}  r = −{abs(g.r[area]):.2f}", fontsize=9.5, fontweight="bold",
            ha="left", va="bottom", color=P["ink"],
            bbox=dict(facecolor="white", edgecolor=colour, lw=1.4, pad=2.5, alpha=0.95))
b, a = np.polyfit(d.activity_score, d.chol_total_mgdl, 1)
ax.plot([0, 100], [a, a + 100 * b], color="white", lw=5)
ax.plot([0, 100], [a, a + 100 * b], color=P["ink"], lw=2.4, ls=(0, (5, 2)))
ax.annotate(f"All patients pooled  r = +{pw['pooled_r']:.2f}", xy=(99, a + 99 * b), xytext=(99.5, 296), fontsize=9.5,
            fontweight="bold", ha="right", va="bottom", color="white", bbox=dict(facecolor=P["ink"], edgecolor="none", pad=3),
            arrowprops=dict(arrowstyle="-", color=P["ink"], lw=1))
ax.set_xlabel("Self-reported activity score, 0–100 (higher = more active)")
ax.set_ylabel("Total cholesterol, mg/dL")
ax.set_xlim(-2, 102)
headline(fig, "In every kind of area, more active patients have lower cholesterol.\n"
              "Pool the areas and the line tips the other way")
finish(fig, "partC_2.png",
       "leaving the exercise advice in the patient leaflet. The pooled number is about where people live.",
       f"n = {pw['n']:,}: {df.activity_score.isna().sum()} of 9,000 patients have no activity score and are left out. "
       f"Weighted within-area r = −{abs(pw['within_r_weighted']):.2f}. City patients are both more active (mean "
       f"{g.mean_activity_score['Urban']:.0f} against {g.mean_activity_score['Rural']:.0f} in rural areas)\nand higher in "
       f"cholesterol ({g.mean_chol_total_mgdl['Urban']:.0f} against {g.mean_chol_total_mgdl['Rural']:.0f}), which is what "
       "tilts the pooled line. Straight least-squares fits, drawn over the middle 98% of each area. A correlation doesn't "
       "show that exercise lowers cholesterol.")

# ================================================== C3 · the heatmap, halved
BLOCKS = {"Sugar and weight": ["glucose_mgdl", "hba1c_pct", "bmi", "trig_mgdl", "hdl_mgdl", "crp_mgl"],
          "Pressure and age": ["sbp_mmhg", "dbp_mmhg", "pulse_bpm", "age_years"],
          "Blood and nutrition": ["vitd_ngml", "hb_gdl", "platelets_k", "ferritin_ngml", "albumin_gdl", "tsh_miu"],
          "Liver and kidney": ["creatinine_mgdl", "ast_u", "alt_u", "wbc_k", "potassium_mmol", "sodium_mmol"],
          "": ["chol_total_mgdl", "activity_score"]}
order = [c for b in BLOCKS.values() for c in b]
assert sorted(order) == sorted(CORE24)
R = df[order].corr().to_numpy()
n = len(order)
block = np.repeat(np.arange(len(BLOCKS)), [len(b) for b in BLOCKS.values()])
low = np.tril_indices(n, -1)
across = block[low[0]] != block[low[1]]
quiet = float((np.abs(R[low][across]) < 0.2).mean())
FADE, WRITE = 0.10, 0.50
print(f"C3: {len(low[0])} cells; across blocks {quiet:.0%} have |r| < 0.2; {int((np.abs(R[low]) >= WRITE).sum())} written")
full = df[CORE24 + ["glucose_mmol", "ldl_calc_mgdl", "egfr"]].corr()
twins = (full.loc["glucose_mgdl", "glucose_mmol"], full.loc["chol_total_mgdl", "ldl_calc_mgdl"],
         full.loc["creatinine_mgdl", "egfr"])
assert (round(twins[0], 6), round(twins[1], 4)) == (0.999999, 0.9655) and round(twins[2], 3) == -0.768
assert round(full.loc["glucose_mgdl", "hba1c_pct"], 4) == 0.9085 and round(full.loc["sbp_mmhg", "dbp_mmhg"], 4) == 0.9232

show = np.where(np.tril(np.ones((n, n)), -1) > 0, R, np.nan)
show = np.where(np.abs(show) < FADE, 0, show)
fig, ax = plt.subplots(figsize=(9.6, 8.6))
fig.subplots_adjust(left=0.15, right=0.98, top=0.90, bottom=0.13)
im = ax.imshow(show, cmap=P["diverging"], vmin=-1, vmax=1)
for i, j in zip(*low):
    if abs(R[i, j]) >= WRITE:
        ax.text(j, i, f"{R[i, j]:.2f}".replace("-", "−").replace("0.", "."), ha="center", va="center", fontsize=7.5,
                color="white" if abs(R[i, j]) > 0.62 else P["ink"])
start = 0
for name, cols in BLOCKS.items():
    k = len(cols)
    if name:
        ax.plot([start - .5, start - .5, start + k - .5, start - .5],
                [start - .5, start + k - .5, start + k - .5, start - .5], color=P["ink"], lw=1.2)
        ax.text(start + k / 2 + 0.35, start + k / 2 - 0.9, name, fontsize=10, fontweight="bold", ha="left", va="center",
                color=P["ink"])
    start += k
i, j = order.index("activity_score"), order.index("chol_total_mgdl")
ax.add_patch(Rectangle((j - .5, i - .5), 1, 1, fill=False, ec=P["ink"], lw=1.6))
ax.annotate("+0.25, and misleading:\nit is −0.74 inside every\nkind of area (figure 2)", xy=(j + .5, i - .4), xytext=(j + 1.5, i - 2.6),
            ha="left", va="center", fontsize=8.5, color=P["ink"], arrowprops=dict(arrowstyle="-", color=P["ink"], lw=0.8))
ax.set_xticks(range(n), [NICE[c] for c in order], rotation=90, fontsize=8)
ax.set_yticks(range(n), [NICE[c] for c in order], fontsize=8)
ax.grid(visible=False)
ax.tick_params(length=0)
for sp in ax.spines.values():
    sp.set_visible(False)
cax = fig.add_axes([0.62, 0.845, 0.30, 0.015])
cb = fig.colorbar(im, cax=cax, orientation="horizontal", ticks=[-1, -.5, 0, .5, 1])
cb.ax.tick_params(labelsize=8, length=0)
cb.outline.set_visible(False)
cb.ax.set_title("Correlation, r", fontsize=8.5, loc="left", color=P["ink"], fontweight="normal")
headline(fig, f"The tests move in four blocks. Between blocks, {quiet:.0%} of pairs are close to unrelated")
finish(fig, "partC_3.png",
       "choosing a shorter panel. Compare tests inside a block first: that is where one can stand in for another.",
       f"Pairwise Pearson r on cleaned data with blanks left blank (each pair uses the patients who have both). Half the grid "
       f"only: the other half repeats it. Numbers shown from |r| = {WRITE}; |r| under {FADE} is left pale. “Close to "
       "unrelated” = |r| under 0.2.\nLeft out because they are arithmetic on a column already here: glucose in mmol/L (r = "
       f"{twins[0]:.6f} with glucose), calculated LDL ({twins[1]:.3f} with total cholesterol), eGFR (−{abs(twins[2]):.3f} with "
       "creatinine).\nHad HbA1c been filled with its median, its r with glucose would read 0.76 and not 0.91.")

# =============================================================== C4 · the map
feats = geolib.read_geojson(os.path.join(HERE, "data", "regions.geojson"))
assert {q["code"] for q in feats} == set(reg.index)
reg["rate"] = reg.diagnosed / reg.screened * 100
pooled = reg.diagnosed.sum() / reg.screened.sum() * 100
top_rate, top_count = reg.rate.nlargest(3).index.tolist(), reg.diagnosed.nlargest(3).index.tolist()
r_count, r_rate = reg.diagnosed.corr(reg.population), reg.rate.corr(reg.population)
print(f"C4 rate {top_rate}, count {top_count}; r with population {r_count:+.4f} / {r_rate:+.4f}")
assert top_rate == ["D04", "D07", "D01"] and top_count == ["D17", "D09", "D24"]
assert (round(r_count, 4), round(r_rate, 4), round(pooled, 2)) == (0.9766, -0.0592, 25.93)
edges = geolib.breaks(reg.rate, "natural", 5)
cls = dict(zip(reg.index, geolib.class_of(reg.rate, edges)))
lat_ts = geolib._collection_lat_ts(feats)
load = reg.population / reg.clinics

fig, ax = plt.subplots(figsize=(8.8, 7.4))
fig.subplots_adjust(left=0.01, right=0.70, bottom=0.03, top=0.87)
geolib.choropleth(ax, feats, reg.rate.to_dict(), scheme="natural", k=5, fmt="{:.1f}",
                  legend_title="Positive tests per\n100 people screened")
for q in feats:
    c = q["code"]
    px, py = geolib.equal_area_xy(*geolib.representative_point(q["ring"]), lat_ts=lat_ts)
    t = f"{reg.rate[c]:.1f}"
    if c in top_rate or c in top_count:
        t = ("◆\n" if c in top_count else "") + c + "\n" + t
    ax.text(float(px), float(py), t, ha="center", va="center", fontsize=8,
            fontweight="bold" if c in top_rate else "normal", color="white" if cls[c] >= 3 else P["ink"])
headline(fig, "A screened person is most likely to test positive in Dirgah, Gulrez and Ashkan.\n"
              "The three districts with the most patients are none of these", y=0.965)
ax.set_anchor("W")
lines = ["Highest positive rate (recommended)"]
lines += [f"  {c} {reg.district[c]}: {reg.rate[c]:.1f} per 100" for c in top_rate]
lines += ["", "Most positive tests in total  ◆"]
lines += [f"  {c} {reg.district[c]}: {reg.diagnosed[c]:,} ({reg.population[c] / 1e6:.1f} M people)" for c in top_count]
ax.text(1.09, 0.56, "\n".join(lines), transform=ax.transAxes, va="top", fontsize=9, linespacing=1.6, color=P["ink"])
finish(fig, "partC_4.png",
       "where the next six clinics go. Start from the positive rate per person screened: D04, D07, D01.",
       f"Rate = people testing positive ÷ people screened. National {pooled:.2f}% is pooled, not a mean of 24 rates. Jenks "
       f"natural breaks, 5 classes: {', '.join(f'{e:.1f}' for e in edges)}. Lambert equal-area projection. 24 of 24 districts "
       f"joined.\nThe raw count follows population at r = {r_count:+.3f}, so a count map would send the clinics to D17, D09 and "
       f"D24, the biggest districts. The rate doesn't (r = −{abs(r_rate):.3f}).\nEven the smallest drive screened "
       f"{reg.screened.min():,} people, so no rate here is small-sample noise. One thing the rate can't show: "
       f"{load.idxmax()} has a clinic per {load.max():,.0f} residents, the most crowded; the median is {load.median():,.0f}.")
