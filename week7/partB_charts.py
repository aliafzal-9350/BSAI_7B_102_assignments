"""
Week 7 · Task B — the static spine: four charts, four kinds of question.

    B1  trend          ridership_daily   boardings per day, by mode
    B2  composition    fare_revenue      monthly fare revenue, by mode
    B3  comparison     district_transit  a normalized map: boardings per resident
    B4  distribution   ridership_daily   every day's on-time rate, by mode

Reads only clean/, so run partA_process.py first.

    python partB_charts.py
"""
from __future__ import annotations

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import dashlib
import geolib
import tslib
import vizlib
from plan import MODE_COLOURS, MODES, P, SOURCE

HERE = os.path.dirname(os.path.abspath(__file__))
CLEAN = os.path.join(HERE, "clean")
TAIL = pd.Timestamp("2026-09-22")      # Bus and Ferry stop filing here
WINDOW, MIN_FILED = 28, 21             # days in the mean, and days it needs

vizlib.style_defaults()


def finish(fig, name, decision, note):
    """The decision caption, then the source note, then 300 dpi."""
    fig.text(0.01, -0.005, f"Supports: {decision}", fontsize=8.5,
             style="italic", color=P["ink"], va="top")
    vizlib.save_fig(fig, os.path.join(HERE, name), note=f"{note}\n{SOURCE}")
    plt.close(fig)
    print(f"wrote {name}")


cal = pd.read_csv(os.path.join(CLEAN, "ridership_daily.csv"),
                  parse_dates=["date"])

# ============================================================== B1 · trend
wide = cal.pivot(index="date", columns="mode", values="boardings")[MODES] / 1000
# The mean is blank wherever fewer than 21 of its 28 days were filed, so the
# 14-day Metro hole stays a hole instead of being averaged over.
smooth = wide[wide.index < TAIL].rolling(
    WINDOW, center=True, min_periods=MIN_FILED).mean()
print("B1 window report, Metro (thousand boardings/day)\n",
      tslib.window_report(wide.Metro.dropna(), (7, WINDOW, 91)).to_string(index=False))
ahead = (smooth.Metro > smooth.Bus)
cross = ahead[ahead].index[0]
assert ahead[(ahead.index >= cross) & smooth.Metro.notna()].all()   # and stays ahead
ends = {m: smooth[m].dropna() for m in MODES}
ratio = ends["Metro"].iloc[-1] / ends["Bus"].iloc[-1]
print(f"B1 Metro passes Bus on {cross.date()}; last means "
      + ", ".join(f"{m} {s.iloc[-1]:,.0f}k" for m, s in ends.items()))

fig, ax = plt.subplots(figsize=(9.8, 5.0))
for m in MODES:
    ax.plot(wide.index, wide[m], color=MODE_COLOURS[m], lw=0.6, alpha=0.35)
    ax.plot(smooth.index, smooth[m], color=MODE_COLOURS[m], lw=2.2)
    s = ends[m]
    ax.text(pd.Timestamp("2026-10-04"), s.iloc[-1], f"{m}\n{s.iloc[-1]:,.0f}k",
            va="center", fontsize=8.5, color=P["ink"])
ax.axvspan(TAIL, wide.index[-1], color=P["grid"], alpha=0.8, lw=0)
ax.text(pd.Timestamp("2026-09-19"), wide.max().max() * 1.12,
        "from 22 Sep: Bus and Ferry\nstopped filing", ha="right", va="top",
        fontsize=7.5, color=P["ink_soft"])
ax.annotate("9–22 Feb: no Metro\nreturn was filed", xy=(pd.Timestamp("2026-02-15"), 1190),
            xytext=(pd.Timestamp("2026-01-08"), 1440), ha="center", fontsize=7.5,
            color=P["ink_soft"],
            arrowprops=dict(arrowstyle="-", color=P["ink_soft"], lw=0.7))
dashlib.callout(ax, (cross, smooth.Metro[cross]),
                f"Metro passes Bus\n{cross:%d %b %Y}",
                xytext=(cross - pd.Timedelta(days=50), 1120), fontsize=8.5,
                ha="center")
ax.set_ylim(0, wide.max().max() * 1.15)
ax.set_xlim(wide.index[0], pd.Timestamp("2026-10-02"))
ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
ax.set_ylabel("Boardings per day, thousands")
ax.set_title(f"The metro passed the bus in {cross:%B %Y} and now carries "
             f"{ratio:.1f}× its boardings", fontsize=12)
finish(fig, "partB_1.png",
       "which mode the 2027 operating budget is planned around.",
       f"Unit: boardings (one person entering one vehicle), not journeys. "
       f"Thin line: each filed day. Thick line: {WINDOW}-day centred mean, blank "
       f"where fewer than {MIN_FILED} of its days were filed.\n"
       f"Period 2025-04-01 → 2026-09-30. 63 of 2,192 mode-days were never filed "
       "and are gaps, not zeros. 30 re-submitted Bus returns (May 2026) removed.")

# ======================================================== B2 · composition
fare = pd.read_csv(os.path.join(CLEAN, "fare_revenue.csv"))
rev = fare.pivot_table(index="month", columns="mode", values="revenue_pkr",
                       aggfunc="sum")[MODES] / 1e6
jny = fare.pivot_table(index="month", columns="mode", values="trips",
                       aggfunc="sum")[MODES]
A, B = "2025-04", "2026-08"
g_rev = rev.loc[B].sum() / rev.loc[A].sum() - 1
g_jny = jny.loc[B].sum() / jny.loc[A].sum() - 1
dec = dashlib.rate_decomposition(fare[fare.month == A], fare[fare.month == B],
                                 "mode", "revenue_pkr", "trips", per=1)
f0, f1 = dec["groups"].rate_before, dec["groups"].rate_after
sh_r = rev.loc[B] / rev.loc[B].sum() * 100
sh_j = jny.loc[B] / jny.loc[B].sum() * 100
print(f"B2 {A} -> {B}: revenue {g_rev:+.1%}, journeys {g_jny:+.1%}, revenue per "
      f"journey {dec['rate_before']:.2f} -> {dec['rate_after']:.2f} PKR = fares "
      f"{dec['within']:+.2f}, mix {dec['mix']:+.2f}")
print("   share of revenue", sh_r.round(1).to_dict(), "| of journeys",
      sh_j.round(1).to_dict())
for v, got in [((12.1, 26.9), (round(g_jny * 100, 1), round(g_rev * 100, 1)))]:
    assert v == got, (v, got)

fig, ax = plt.subplots(figsize=(9.8, 5.2))
x = np.arange(len(rev))
base = np.zeros(len(rev))
for m in MODES:
    for i, v in enumerate(rev[m]):
        ax.bar(x[i], v, bottom=base[i], width=0.8, color=MODE_COLOURS[m],
               edgecolor="white", linewidth=0.9,
               alpha=0.35 if rev.index[i] > B else 1)
    base += rev[m].to_numpy()
last = rev.index.get_loc(B)
cum = 0
for m in MODES:
    v = rev[m].iloc[-1]
    ax.text(len(rev) - 0.45, cum + v / 2 + (12 if m == "Ferry" else 0),
            f"{m}: {sh_r[m]:.0f}% of revenue\nfare {f0[m]:.1f} → {f1[m]:.1f} PKR",
            va="center", fontsize=8, color=P["ink"])
    cum += v
for i, lab in [(0, A), (last, B)]:
    ax.text(x[i], rev.iloc[i].sum() + 40, f"{rev.iloc[i].sum():,.0f} M",
            ha="center", fontsize=8.5, fontweight="bold", color=P["ink"])
ax.set_xticks(x)
ax.set_xticklabels([pd.Period(p).strftime("%b\n%Y" if p[-2:] in ("04", "01")
                                          else "%b") for p in rev.index], fontsize=8)
ax.set_xlim(-0.9, len(rev) - 0.5)
ax.set_ylim(0, rev.sum(axis=1).max() * 1.1)
ax.set_ylabel("Fare revenue, million PKR per month")
ax.grid(axis="x", visible=False)
ax.set_title(f"Revenue rose {g_rev:.0%} because more people ride and more of them "
             "take the metro.\nEach mode's fare barely moved", fontsize=12)
finish(fig, "partB_2.png",
       "the finance director's question. The growth is ridership and mode "
       "shift, so it stops when the shift does.",
       f"{A} → {B}: journeys {g_jny:+.1%}, revenue {g_rev:+.1%}. Revenue per "
       f"journey {dec['rate_before']:.1f} → {dec['rate_after']:.1f} PKR: "
       f"{dec['within']:+.2f} from fares, {dec['mix']:+.2f} from riders changing "
       f"mode (rate_decomposition by mode).\nDrawn: revenue, because the question "
       f"is about money. By journeys the August 2026 shares are "
       + ", ".join(f"{m} {sh_j[m]:.0f}%" for m in MODES)
       + ". Fare = revenue ÷ journeys. No 'Other' bucket.\n72 published 'All "
       "tickets' rows excluded: they're the total of the other three. September "
       "2026 is lighter: the daily returns can't confirm it's a whole month.")

# ================================================= B3 · comparison, on a map
reg = pd.read_csv(os.path.join(CLEAN, "district_transit.csv"))
feats = geolib.read_geojson(os.path.join(HERE, "data", "regions.geojson"))
assert {f["code"] for f in feats} == set(reg.code)
reg["rate_k"] = reg.boardings_per_1000 / 1000
pooled = reg.boardings_annual.sum() / reg.population.sum()
top_rate = reg.nlargest(3, "rate_k").code.tolist()
top_count = reg.nlargest(3, "boardings_annual").code.tolist()
edges = geolib.breaks(reg.rate_k, "natural", 5)
print(f"B3 top by rate {top_rate}, by count {top_count}; Jenks GVF "
      f"{geolib.gvf(reg.rate_k, edges):.3f}")

fig, ax = plt.subplots(figsize=(8.4, 7.4))
fig.subplots_adjust(left=0.01, right=0.70, bottom=0.03, top=0.87)
geolib.choropleth(ax, feats, dict(zip(reg.code, reg.rate_k)), scheme="natural",
                  k=5, fmt="{:.1f}",
                  legend_title="Thousand boardings a year\nper 1,000 residents\n"
                               "(= boardings per resident)")
lat_ts = geolib._collection_lat_ts(feats)
cls = dict(zip(reg.code, geolib.class_of(reg.rate_k, edges)))
for f in feats:
    c = f["code"]
    r = reg.set_index("code").loc[c]
    px, py = geolib.equal_area_xy(*geolib.representative_point(f["ring"]), lat_ts=lat_ts)
    t = f"{r.rate_k:.1f}"
    if c in top_rate or c in top_count:
        t = ("◆\n" if c in top_count else "") + c + "\n" + t
    ax.text(float(px), float(py), t, ha="center", va="center", fontsize=8,
            fontweight="bold" if c in top_rate else "normal",
            color="white" if cls[c] >= 3 else P["ink"])
n = reg.set_index("code")
fig.suptitle(f"Residents of {n.district['D12']} (D12), {n.district['D21']} (D21) and "
             f"{n.district['D09']} (D09) board most:\n25–31 times a year each, "
             f"against {pooled:.0f} nationally", fontsize=12, fontweight="bold",
             x=0.01, y=0.96, ha="left", color=P["ink"])
ax.set_anchor("W")
# What a count map would have said instead, in the space beside the map.
lines = ["Most boardings per resident"]
lines += [f"  {c} {n.district[c]}: {n.rate_k[c]:.1f}" for c in top_rate]
lines += ["", "Most boardings in total  ◆"]
lines += [f"  {c} {n.district[c]}: {n.boardings_annual[c] / 1e6:.0f} M "
          f"({n.population[c] / 1e6:.1f} M people)" for c in top_count]
ax.text(1.09, 0.52, "\n".join(lines), transform=ax.transAxes, va="top",
        fontsize=9, linespacing=1.6, color=P["ink"])
finish(fig, "partB_3.png",
       "the corridor shortlist. Pick by use per resident, not by which "
       "district is biggest.",
       "Boardings attributed to the district, 12 months to 2026-08-31 ÷ resident "
       "population. National = pooled (all boardings ÷ all residents), not a mean "
       f"of 24 rates.\nJenks natural breaks, 5 classes: "
       f"{', '.join(f'{e:.1f}' for e in edges)}. Lambert equal-area projection. "
       "24 of 24 districts joined, none suppressed.\n◆ = top 3 by raw count "
       "(D17, D09, D13). D05, D15 and D23 were filed in thousands and repaired; "
       "D00 is part of D17 and was dropped.")

# ======================================================== B4 · distribution
ok = cal[cal.trips_on_time.notna()].copy()
ok["pct"] = ok.trips_on_time / ok.trips_operated * 100
stats = ok.groupby("mode").pct.agg(["min", "median", "max", "count"])
print("B4 daily on-time %\n", stats.round(1).to_string())
assert stats["min"].Metro > stats["max"].BRT > stats["min"].BRT > stats["max"].Bus
rng = np.random.default_rng(7)
fig, ax = plt.subplots(figsize=(9.2, 4.8))
fig.subplots_adjust(bottom=0.15)
order = ["Metro", "BRT", "Ferry", "Bus"]
for i, m in enumerate(order[::-1]):
    v = ok.pct[ok["mode"] == m]
    ax.scatter(v, i + rng.uniform(-0.27, 0.27, len(v)), s=9, alpha=0.45,
               color=MODE_COLOURS[m], linewidth=0)
    s = stats.loc[m]
    ax.plot([s["median"]] * 2, [i - 0.36, i + 0.36], color=P["ink"], lw=2)
    ax.text(s["median"], i + 0.41, f"median {s['median']:.1f}%", ha="center",
            va="bottom", fontsize=8, color=P["ink"])
ax.set_yticks(range(4))
ax.set_yticklabels([f"{m}\n{int(stats['count'][m])} days" for m in order[::-1]],
                   color=P["ink"])
ax.set_ylim(-0.5, 3.75)
ax.set_xlabel("Departures on time that day, % of departures run")
ax.grid(axis="y", visible=False)
ax.set_title(f"The bus's best day ({stats['max'].Bus:.0f}% on time) is worse than "
             f"the metro's worst ({stats['min'].Metro:.0f}%).\nRunning more metro "
             "lifts the average with nobody improving", fontsize=12)
finish(fig, "partB_4.png",
       "how the board reads its headline. A network on-time figure means "
       "nothing until the mode mix is held fixed.",
       f"One dot is one mode on one filed day, 2025-04-01 → 2026-09-30 (n = "
       f"{len(ok):,}); vertical position inside a row is random jitter (seed 7). "
       "Dots, not bars, so the axis doesn't start at zero.\nExcluded: 7 days "
       "reporting more trips on time than were run, and 63 days nobody filed. "
       "A median of days isn't a period's punctuality: that is total on time ÷ "
       "total run.")
