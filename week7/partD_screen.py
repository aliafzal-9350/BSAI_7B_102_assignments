"""
Week 7 · Task D — the one screen.

Reading order, left to right and top to bottom, one board question at a time:

    kpi -> modes -> mix          is service getting better or worse?
    ridership -> fares           is the fare box recovering, and why?
    map                          where should the next corridor go?

The published headline is that punctuality rose. It did, and every mode got
less punctual, so the tile itself says so: the Secretary reads nothing else.

Panels and channels follow plan.PANELS, which partA_process.py audits.
Reads only clean/, so run partA_process.py first.

    python partD_screen.py
"""
from __future__ import annotations

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

import dashlib
import geolib
import vizlib
from plan import MODE_COLOURS, MODES, P, PANELS, SOURCE

HERE = os.path.dirname(os.path.abspath(__file__))
CLEAN = os.path.join(HERE, "clean")
TAIL = pd.Timestamp("2026-09-22")
WINDOW, MIN_FILED = 28, 21

vizlib.style_defaults()
cal = pd.read_csv(os.path.join(CLEAN, "ridership_daily.csv"), parse_dates=["date"])
fares = pd.read_csv(os.path.join(CLEAN, "fare_revenue.csv"))
reg = pd.read_csv(os.path.join(CLEAN, "district_transit.csv"))

# ----------------------------------------------- the headline, taken apart
ok = cal.dropna(subset=["trips_on_time", "trips_operated"])
q = ok.date.dt.to_period("Q").astype(str)
d = dashlib.rate_decomposition(ok[q == "2025Q2"], ok[q == "2026Q2"],
                               "mode", "trips_on_time", "trips_operated")
g = d["groups"]
print(g.round(2).to_string())
print(f"change {d['change']:+.2f} = within {d['within']:+.2f} + mix {d['mix']:+.2f}; "
      f"reversal={d['reversal']}")
assert d["reversal"] and abs(d["within"] + d["mix"] - d["change"]) < 1e-9

fig = plt.figure(figsize=(15, 10.2))
axd = dashlib.dashboard_grid(
    fig, [["kpi", "modes", "mix"], ["ridership", "fares", "map"]],
    headline=f"Punctuality rose {d['change']:.1f} points only because the network runs "
             f"more metro. Every mode got less punctual",
    standfirst="On-time % = departures on time ÷ departures run, 2025 Q2 vs 2026 Q2 "
               "(two complete quarters). Ridership is in boardings: one person entering "
               "one vehicle.\nFares are per journey, which averages 1.3 boardings, so the "
               "two are never on one axis. The map divides by resident population.",
    width_ratios=[1, 1.12, 1.12], height_ratios=[1, 1.35],
    hspace=0.36, wspace=0.34, top=0.83)
fig.subplots_adjust(left=0.05, right=0.985, bottom=0.05)
assert set(axd) == {p["panel"] for p in PANELS}


def signed(v):
    return f"{v:+.2f}".replace("-", "−")


def title(ax, text):
    ax.set_title(text, fontsize=11.5, loc="left", pad=10)


# --------------------------------------------------------------------- kpi
ax = axd["kpi"]
dashlib.kpi_tile(ax, "Departures on time, 2026 Q2", d["rate_after"], d["change"],
                 fmt="{:.1f}%", delta_fmt="{:+.2f} points on 2025 Q2", good="neutral")
ax.text(0, 0.26, "Not an improvement:\nall four modes got worse.", fontsize=11.5,
        fontweight="bold", color=P["ink"], va="top")   # not orange: that hue means Bus
ax.text(0, 0.08, signed(d["within"]) + "  the same services, less punctual\n"
        + signed(d["mix"]) + "  more metro, fewer buses", fontsize=10,
        color=P["ink"], va="top", linespacing=1.5)


# ----------------------------------------------- modes and mix: one design
def dumbbell(ax, before, after, labels, fmt, dx):
    """Open = 2025 Q2, filled = 2026 Q2. Rows are named; hue only repeats it."""
    for y, name in enumerate(labels):
        c = MODE_COLOURS.get(name, P["ink"])
        a, b = before[name], after[name]
        ax.plot([a, b], [y, y], color=c, lw=2.4, zorder=2, solid_capstyle="butt")
        ax.plot(a, y, "o", ms=9, mfc="white", mec=c, mew=2, zorder=3)
        ax.plot(b, y, "o", ms=9, mfc=c, mec="white", mew=1, zorder=4)
        ax.text(max(a, b) + dx, y, fmt(a, b), va="center", fontsize=9.5,
                fontweight="bold" if name == "Network" else "normal", color=P["ink"])
    ax.set_yticks(range(len(labels)), labels, fontsize=10.5)
    for t in ax.get_yticklabels():
        t.set_color(P["ink"])
    ax.set_ylim(len(labels) - 0.5, -0.6)
    ax.grid(axis="y", visible=False)


ax = axd["modes"]
rows = ["Network", "Metro", "BRT", "Ferry", "Bus"]
dumbbell(ax, {**g.rate_before, "Network": d["rate_before"]},
         {**g.rate_after, "Network": d["rate_after"]}, rows,
         lambda a, b: signed(b - a), 0.9)
ax.axhline(0.5, color=P["grid"], lw=1)
ax.set_xlim(70, 101)
ax.set_xlabel("Departures on time, %  (axis starts at 70: dots, not bars)", fontsize=9)
title(ax, "Is it real? No: the network rose,\nand every mode inside it fell")
ax.text(d["rate_before"], -0.36, "2025 Q2", ha="center", fontsize=8, color=P["ink_soft"])
ax.text(d["rate_after"] + 0.5, 0.36, "2026 Q2", ha="center", va="center", fontsize=8,
        color=P["ink_soft"])

ax = axd["mix"]
dumbbell(ax, g.share_before, g.share_after, ["Metro", "BRT", "Ferry", "Bus"],
         lambda a, b: f"{a:.1f} → {b:.1f}%", 2.5)
ax.set_xlim(0, 95)
ax.set_xlabel("Share of all departures run, %", fontsize=9)
title(ax, "Why it rose: metro doubled its share\nof departures while the bus shrank")

# --------------------------------------------------------------- ridership
ax = axd["ridership"]
wide = cal.pivot(index="date", columns="mode", values="boardings")[MODES] / 1000
smooth = wide[wide.index < TAIL].rolling(WINDOW, center=True,
                                         min_periods=MIN_FILED).mean()
for m in MODES:
    ax.plot(smooth.index, smooth[m], color=MODE_COLOURS[m], lw=2.4)
    s = smooth[m].dropna()
    ax.text(s.index[-1] + pd.Timedelta(days=9), s.iloc[-1], m, va="center",
            fontsize=9.5, color=P["ink"])
ax.text(pd.Timestamp("2026-02-17"), 1325, "gap: no Metro\nreturns 9–22 Feb", ha="center",
        fontsize=8, color=P["ink_soft"])
ax.set_ylim(0, 1450)
ax.set_xlim(pd.Timestamp("2025-04-01"), pd.Timestamp("2026-11-25"))
ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(4, 10)))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
ax.set_ylabel("Boardings per day, thousands", fontsize=9)
title(ax, "Riders moved too: metro passed\nthe bus in July 2025")

# ------------------------------------------------------------------- fares
ax = axd["fares"]
fares["month"] = pd.PeriodIndex(fares.month, freq="M").to_timestamp()
done = fares[fares.month <= "2026-08-01"]
by = done.groupby(["month", "mode"])[["revenue_pkr", "trips"]].sum()
per = (by.revenue_pkr / by.trips).unstack()
tot = done.groupby("month")[["revenue_pkr", "trips"]].sum()
net = tot.revenue_pkr / tot.trips
end = pd.Timestamp("2026-08-12")
for m in MODES:
    ax.plot(per.index, per[m], color=MODE_COLOURS[m], lw=2.4)
    ax.text(end, per[m].iloc[-1] + (-1.2 if m == "BRT" else 0), f"{m} {per[m].iloc[-1]:.0f}",
            va="center", fontsize=9.5, color=P["ink"])
ax.plot(net.index, net, color=P["ink"], lw=2.4, ls=(0, (4, 2)))
ax.text(end, net.iloc[-1] + 1.4, f"All modes {net.iloc[-1]:.0f}", va="center", fontsize=9.5,
        fontweight="bold", color=P["ink"])
ax.set_ylim(0, 72)
ax.set_xlim(pd.Timestamp("2025-04-01"), pd.Timestamp("2027-01-10"))
ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(4, 10)))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
ax.set_ylabel("Revenue per journey, PKR", fontsize=9)
growth = tot.iloc[-1] / tot.iloc[0] * 100 - 100
title(ax, f"Revenue is up {growth.revenue_pkr:.0f}%: {growth.trips:.0f}% more journeys and a\n"
          "shift to dearer modes. Fares are flat")

# --------------------------------------------------------------------- map
ax = axd["map"]
feats = geolib.read_geojson(os.path.join(HERE, "data", "regions.geojson"))
reg["rate_k"] = reg.boardings_per_1000 / 1000
edges = geolib.breaks(reg.rate_k, "natural", 5)
geolib.choropleth(ax, feats, dict(zip(reg.code, reg.rate_k)), scheme="natural", k=5,
                  fmt="{:.0f}", legend_title="Boardings a year\nper resident")
lat_ts = geolib._collection_lat_ts(feats)
cls = dict(zip(reg.code, geolib.class_of(reg.rate_k, edges)))
rate = reg.set_index("code").rate_k
top = rate.nlargest(3)
for f in feats:
    if f["code"] in top.index:
        x, y = geolib.equal_area_xy(*geolib.representative_point(f["ring"]), lat_ts=lat_ts)
        ax.text(float(x), float(y), f"{f['code']}\n{rate[f['code']]:.0f}", ha="center",
                va="center", fontsize=8, fontweight="bold",
                color="white" if cls[f["code"]] >= 3 else P["ink"])
names = reg.set_index("code").district
title(ax, f"Corridor shortlist: {names[top.index[0]]}, {names[top.index[1]]} and\n"
          f"{names[top.index[2]]} board most per resident")

note = ("Punctuality: 7 mode-days reporting more trips on time than were run are left out of both "
        "counts; days nobody filed are gaps, not zeros. "
        "Shares of departures sum to 100%.\n"
        f"Ridership: {WINDOW}-day centred mean, blank below {MIN_FILED} filed days, stopped at "
        "21 Sep 2026 because Bus and Ferry stopped filing. "
        "Fares: complete months Apr 2025 – Aug 2026, revenue ÷ journeys.\n"
        "Map: 12 months to 31 Aug 2026; Jenks breaks "
        + ", ".join(f"{e:.1f}" for e in edges)
        + "; equal-area projection; none of 24 districts suppressed. " + SOURCE)
vizlib.save_fig(fig, os.path.join(HERE, "partD_screen.png"), note=note)
plt.close(fig)
print("wrote partD_screen.png")
