"""
Week 7 · Task A — raw -> audit -> clean/.

Reads the four raw CSVs and the GeoJSON in data/, prints an audit of each,
applies one rule per defect, and writes cleaned copies to clean/. The audit
also goes to partA_audit.txt and the decisions table to partA_decisions.md, so
every count in them comes from this run and not from my typing.

    python partA_process.py

The raw files are only ever read. Nothing in data/ is modified.
"""
from __future__ import annotations

import contextlib
import io
import os

import numpy as np
import pandas as pd

import dashlib
import geolib
import plan
import tslib
import vizlib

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


def decide(file, what, detected, rule, rows):
    DECISIONS.append((file, what, detected, rule, rows))


def check(label, got, expected):
    """One published checkpoint from TASKS.md. Collected, reported at the end."""
    CHECKS.append((label, got, expected, got == expected))


def dtypes(df):
    return ", ".join(f"{c}={t}" for c, t in df.dtypes.items())


# ============================================================ 1. the register
header("district_transit.csv — the register")
reg = pd.read_csv(os.path.join(RAW, "district_transit.csv"))
feats = geolib.read_geojson(os.path.join(RAW, "regions.geojson"))
geo_name = {f["code"]: f["name"] for f in feats}
say(f"rows {len(reg)}, columns {reg.shape[1]}")
say("dtypes:", dtypes(reg))
say(f"key: {reg.code.nunique()} distinct codes in {len(reg)} rows; "
    f"exact duplicate rows {int(reg.duplicated().sum())}")
check("register rows in", len(reg), 25)

# ---- the join, as filed --------------------------------------------------
filed = set(reg.code) & set(geo_name)
say(f"join to regions.geojson as filed: {len(filed)} of {len(geo_name)} "
    f"features matched; register-only {sorted(set(reg.code) - set(geo_name))}; "
    f"geometry-only {sorted(set(geo_name) - set(reg.code))}")
check("GeoJSON features matched, as filed", len(filed), 22)
tidy = reg.code.str.replace(r"\s+", "", regex=True).str.upper()
n_code = int((tidy != reg.code).sum())
reg["code"] = tidy
decide("district_transit", "`code` typed two ways: 'd13' and 'D 20'",
       "2 GeoJSON features have no register row, and 2 register codes have "
       "no feature",
       "Repair: strip spaces, upper-case. The true value is certain, because "
       "each repaired code's district name matches the boundary file", n_code)

# ---- the row that is not a district -------------------------------------
not_district = ~reg.code.isin(geo_name)
extra = reg[not_district].iloc[0]
host = reg[reg.code == "D17"].iloc[0]
say(f"row with no boundary: {extra.code} '{extra.district}', population "
    f"{extra.population:,}, {extra.area_km2:,.0f} km², at "
    f"({extra.lon}, {extra.lat})")
ring = next(f["ring"] for f in feats if f["code"] == "D17")
inside = geolib._point_in_ring(extra.lon, extra.lat, ring)
say(f"   its point falls inside D17 {host.district}: {inside}. So its people "
    f"and boardings are already in D17's row")
say(f"   population with it {reg.population.sum():,}, without it "
    f"{reg.population[~not_district].sum():,}")
check("population if D00 is kept", int(reg.population.sum()), 60_747_000)
assert inside
decide("district_transit", "D00 'Qilabad Capital Territory' is not a district",
       "No boundary in `regions.geojson`; its point lies inside D17's polygon",
       "Drop. The row isn't wrong, but it's a part of Qilabad (D17), so "
       "keeping it counts 2,890,000 people twice", int(not_district.sum()))
reg = reg[~not_district].copy()
matched = set(reg.code) & set(geo_name)
name_miss = [c for c, d in zip(reg.code, reg.district) if d != geo_name[c]]
say(f"after repair: {len(reg)} rows, {len(matched)} of 24 features matched, "
    f"name mismatches {name_miss or 'none'}")
assert reg.code.is_unique
check("register rows out", len(reg), 24)
check("GeoJSON features matched, after repair", len(matched), 24)
check("population", int(reg.population.sum()), 57_857_000)
check("households", int(reg.households.sum()), 8_908_512)

# ---- boardings_annual: three rows filed in thousands ---------------------
per_head = reg.boardings_annual / reg.population
low = per_head < 1
say(f"boardings per resident as filed: {per_head.min():.3f} – "
    f"{per_head.max():.1f}; under 1 a year in {int(low.sum())} districts: "
    f"{', '.join(reg.code[low])}")
say(f"   the other {int((~low).sum())}: {per_head[~low].min():.1f} – "
    f"{per_head[~low].max():.1f}; the low rows x1,000: "
    f"{', '.join(f'{v * 1000:.1f}' for v in per_head[low])}, inside that range")
check("districts under 1 boarding per resident", int(low.sum()), 3)
reg.loc[low, "boardings_annual"] *= 1000
decide("district_transit", "`boardings_annual` filed in thousands for D05, D15 "
       "and D23",
       "Range check: 0.01–0.02 boardings per resident a year, against 4.7–30.7 "
       "in the other 21",
       "Repair ×1,000. All three land inside the others' range, and the "
       "national total then matches `routes.csv` to within 700", int(low.sum()))
reg["rate"] = reg.boardings_annual / reg.population * 1000
check("boardings_annual, all 24", int(reg.boardings_annual.sum()), 873_564_130)
check("boardings per 1,000 residents, min", round(reg.rate.min()), 4683)
check("boardings per 1,000 residents, max", round(reg.rate.max()), 30655)
pooled = reg.boardings_annual.sum() / reg.population.sum() * 1000
check("boardings per 1,000 residents, national pooled", round(pooled), 15099)

# ---- fare_concession_pct: fractions among percentages -------------------
frac = reg.fare_concession_pct < 1
say(f"fare_concession_pct: {int(frac.sum())} rows below 1 "
    f"({', '.join(reg.code[frac])} = {reg.fare_concession_pct[frac].tolist()}); "
    f"the rest {reg.fare_concession_pct[~frac].min()} – "
    f"{reg.fare_concession_pct[~frac].max()}")
reg.loc[frac, "fare_concession_pct"] = (
    reg.fare_concession_pct[frac] * 100).round(1)
decide("district_transit", "`fare_concession_pct` holds fractions (0.327) "
       "among percentages",
       "Range check: 4 values below 1, the other 20 are 20.9–38.5",
       "Repair ×100. Nothing lies between 0.43 and 20.9, so the two units "
       "can't be confused", int(frac.sum()))
check("fare_concession_pct rows repaired", int(frac.sum()), 4)
check("fare_concession_pct range", (float(reg.fare_concession_pct.min()),
                                    float(reg.fare_concession_pct.max())),
      (20.9, 42.6))

# ---- road_km: the survey's code ------------------------------------------
code_road = reg.road_km < 0
say(f"road_km: {int(code_road.sum())} rows equal -1 "
    f"({', '.join(reg.code[code_road])})")
reg["road_km"] = reg.road_km.where(~code_road)
decide("district_transit", "`road_km` = -1 (not-surveyed code)",
       "Range check: a length can't be negative; -1 is the only negative value",
       "Set to missing, never zero. Not used by any figure",
       int(code_road.sum()))
check("road_km usable", int(reg.road_km.notna().sum()), 22)

say("ranges of everything I divide by:")
for c in ["population", "households", "area_km2", "stops"]:
    say(f"   {c:<12} {reg[c].min():>12,.1f} – {reg[c].max():>14,.1f}")
pph = reg.population / reg.households
say(f"   persons per household {pph.min():.2f} – {pph.max():.2f}")
reg["stops_per_100k"] = reg.stops / reg.population * 1e5
reg = reg.rename(columns={"rate": "boardings_per_1000"})
reg.to_csv(os.path.join(CLEAN, "district_transit.csv"), index=False)


# ========================================================= 2. the route table
header("routes.csv — the route table")
# keep_default_na=False first: does the file write any N/A-style text?
as_text = pd.read_csv(os.path.join(RAW, "routes.csv"), keep_default_na=False,
                      dtype=str)
say(f"rows {len(as_text)}; blank or N/A-style cells: "
    f"{int(as_text.isin(['', 'N/A', 'NA', 'nan']).sum().sum())}")
rt = pd.read_csv(os.path.join(RAW, "routes.csv"))
say("dtypes:", dtypes(rt))
say(f"key: route_id unique {rt.route_id.is_unique}; exact duplicates "
    f"{int(rt.duplicated().sum())}")
check("route rows", len(rt), 36)

say("mode labels as filed:", rt["mode"].value_counts().to_dict())
check("distinct mode labels, as filed", rt["mode"].nunique(), 6)
relabel = {"brt": "BRT", "Bus Rapid Transit": "BRT"}
n_label = int(rt["mode"].isin(relabel).sum())
rt["mode"] = rt["mode"].replace(relabel)
decide("routes", "`mode` typed three ways for one mode: 'BRT', 'brt', "
       "'Bus Rapid Transit'",
       "`value_counts()`: 6 labels for the 4 modes in the other two files",
       "Repair: map all three to 'BRT'", n_label)
per_mode = rt["mode"].value_counts().to_dict()
say("routes per mode after repair:", per_mode)
check("routes per mode", per_mode, {"Bus": 22, "BRT": 6, "Metro": 4, "Ferry": 4})

bad_p = rt.punctuality_pct > 100
say(f"punctuality_pct: {int(bad_p.sum())} rows = 999 "
    f"({', '.join(rt.route_id[bad_p])}); a percentage can't pass 100")
rt["punctuality_pct"] = rt.punctuality_pct.where(~bad_p)
decide("routes", "`punctuality_pct` = 999 (AVL feed's not-available code)",
       "Range check: above 100%",
       "Set to missing", int(bad_p.sum()))
check("punctuality_pct usable", int(rt.punctuality_pct.notna().sum()), 33)
check("punctuality_pct range", (float(rt.punctuality_pct.min()),
                                float(rt.punctuality_pct.max())), (62.9, 98.8))

bad_c = rt.cost_recovery_pct == 0
say(f"cost_recovery_pct: {int(bad_c.sum())} rows = 0.0 "
    f"({', '.join(rt.route_id[bad_c])}), carrying "
    f"{rt.boardings_annual[bad_c].tolist()} boardings a year; the smallest "
    f"other value is {rt.cost_recovery_pct[~bad_c].min()}")
rt["cost_recovery_pct"] = rt.cost_recovery_pct.where(~bad_c)
decide("routes", "`cost_recovery_pct` = 0.0 on two routes that sell fares",
       "A route with 5–10 million boardings can't recover exactly nothing: "
       "the zero is a code",
       "Set to missing", int(bad_c.sum()))
check("cost_recovery_pct codes", int(bad_c.sum()), 2)

route_total = int(rt.boardings_annual.sum())
check("boardings_annual summed over routes", route_total, 873_564_820)
gap = route_total - int(reg.boardings_annual.sum())
say(f"register vs route table: {reg.boardings_annual.sum():,} vs "
    f"{route_total:,}, {gap} apart ({gap / route_total * 100:.5f}%): "
    "rounding when boardings were shared out to districts")

listed = {c for s in rt.districts_served for c in s.split(";")}
say(f"districts_served: every listed code is a real district: "
    f"{listed <= set(geo_name)}; districts no route lists: "
    f"{sorted(set(geo_name) - listed) or 'none'}")
unlisted = reg[~reg.code.isin(listed)]
say(f"   yet the register credits those {len(unlisted)} with "
    f"{unlisted.boardings_annual.sum():,} boardings "
    f"({unlisted.boardings_annual.sum() / reg.boardings_annual.sum() * 100:.1f}%"
    f" of the network) at {unlisted.stops.sum()} stops: the two files disagree "
    "about who is served")
decide("routes", f"{', '.join(unlisted.code)} appear in no route's "
       "`districts_served`, but the register gives them stops and boardings",
       "Set difference between the register's codes and every code listed in "
       "the route table",
       "Report it, change neither: I can't tell which file is incomplete. "
       "It needs an answer from operations before a corridor is sited there",
       len(unlisted))
ov = dashlib.overlap_factor(rt, "route_id", "districts_served",
                            "boardings_annual")
say(f"overlap_factor(): true {ov['true_total']:,.0f}, credited to every "
    f"district served {ov['attributed_total']:,.0f} = {ov['factor']:.3f}x; "
    f"{ov['units_multi']} of {ov['units']} routes serve more than one "
    f"district, mean {ov['mean_parts']:.2f}, max {ov['max_parts']}")
check("attributed to every district served", int(ov["attributed_total"]),
      2_704_739_571)
check("overlap factor", round(ov["factor"], 3), 3.096)
check("routes serving >1 district", ov["units_multi"], 28)
check("mean / max districts per route",
      (round(ov["mean_parts"], 2), ov["max_parts"]), (2.56, 4))
decide("routes", "`districts_served` is a list, not a category",
       "`dashlib.overlap_factor()`: summing by district gives 3.096× the "
       "network",
       "Never sum this file by district. District figures come only from the "
       "register, and no district filter is built on routes",
       ov["units_multi"])
rt.to_csv(os.path.join(CLEAN, "routes.csv"), index=False)


# ======================================================== 3. the daily returns
header("ridership_daily.csv — the control-room returns")
day_raw = pd.read_csv(os.path.join(RAW, "ridership_daily.csv"))
day = day_raw.copy()
say(f"rows {len(day):,}; dtypes:", dtypes(day))
say(f"modes {sorted(day['mode'].unique())}; file sorted by date? "
    f"{bool(day.date.is_monotonic_increasing)}")
check("daily rows as filed", len(day), 2159)

# ---- dates: two formats, one of them silent -----------------------------
iso = day.date.str.fullmatch(r"\d{4}-\d{2}-\d{2}")
other = day.date[~iso]
f1f2 = other.str.extract(r"^(\d{2})/(\d{2})/(\d{4})$").astype(int)
fails = int((f1f2[0] > 12).sum())
silent = int((f1f2[0] <= 12).sum())
say(f"date formats: {int(iso.sum()):,} yyyy-mm-dd, {len(other)} nn/nn/yyyy; "
    f"field 1 runs {f1f2[0].min()}–{f1f2[0].max()}, field 2 "
    f"{f1f2[1].min()}–{f1f2[1].max()} -> dd/mm/yyyy")
same = int((f1f2[0] == f1f2[1]).sum())
say(f"   a month-first parse raises on {fails}, and silently accepts "
    f"{silent} (of which {same} have day = month and land right by luck)")
check("rows not in the main date format", len(other), 385)
check("rows a month-first parse fails on", fails, 230)
check("rows a month-first parse accepts", silent, 155)
date = pd.to_datetime(day.date.where(iso), format="%Y-%m-%d")
date[~iso] = pd.to_datetime(other, format="%d/%m/%Y")
day["date"] = date
assert day.date.notna().all()
decide("ridership_daily", "`date` is text in two formats: ISO and dd/mm/yyyy",
       f"Regex on the raw text. In the {len(other)} non-ISO rows field 1 "
       "reaches 31 and field 2 never passes 12, so field 1 is the day",
       "Parse each format explicitly. Never let pandas guess: month-first "
       f"would accept {silent} of these rows without an error", len(other))

# ---- the re-submitted month ----------------------------------------------
dup = day.duplicated(keep="first")
where = day[dup].groupby(["mode", day.date.dt.to_period("M")]).size()
say(f"exact re-submissions after parsing: {int(dup.sum())} "
    f"({int(day_raw.duplicated().sum())} before parsing, because the copies "
    f"mix date formats); where: {where.to_dict()}")
say(f"   repeated (date, mode) keys that disagree: "
    f"{int(day[~dup].duplicated(['date', 'mode']).sum())}")
check("exact re-submissions", int(dup.sum()), 30)
twice = day[(day["mode"] == "Bus") & (day.date.dt.to_period("M") == "2026-05")]
ratio = twice.boardings.sum() / twice.drop_duplicates().boardings.sum()
check("Bus, May 2026, with / without the copies", round(ratio, 4), 2.0)
in_year = day.date.between("2025-09-01", "2026-08-31")
year_dup = int(day.boardings[in_year].sum())
check("12-month boardings with the copies", year_dup, 864_127_819)
day = day[~dup].copy()
decide("ridership_daily", "Bus returns for May 2026 were submitted twice",
       "`duplicated()` on every column, run **after** parsing dates (before, "
       f"it finds only {int(day_raw.duplicated().sum())} of the 30)",
       "Drop the copy, keep one. Left in, bus boardings for that month are "
       "exactly 2.00× too high", int(dup.sum()))
check("rows after de-duplication", len(day), 2129)

# ---- days that cannot have happened --------------------------------------
imposs = day.trips_on_time > day.trips_operated
say(f"impossible rows: on time > operated {int(imposs.sum())}, operated > "
    f"scheduled {int((day.trips_operated > day.trips_scheduled).sum())}, "
    f"boardings <= 0 {int((day.boardings <= 0).sum())}, negative delay "
    f"{int((day.delay_minutes < 0).sum())}")
for r in day[imposs].sort_values("date").itertuples():
    say(f"   {r.date.date()} {r.mode:<6} operated {r.trips_operated:>5}, on "
        f"time {r.trips_on_time:>5}, boardings {r.boardings:,} (ordinary)")
check("rows that cannot happen", int(imposs.sum()), 7)
day["trips_on_time"] = day.trips_on_time.where(~imposs).astype("Int64")
decide("ridership_daily", "More trips on time than were run",
       "`trips_on_time > trips_operated`",
       "Set `trips_on_time` to missing and keep the row. The day's boardings "
       "are ordinary, so they stay in ridership; punctuality leaves the day "
       "out of **both** the numerator and the denominator",
       int(imposs.sum()))

# ---- the calendar ---------------------------------------------------------
day = day.sort_values(["mode", "date"]).reset_index(drop=True)
span = pd.date_range(day.date.min(), day.date.max(), freq="D")
slots = len(span) * day["mode"].nunique()
say(f"span {span[0].date()} -> {span[-1].date()} = {len(span)} days x 4 modes "
    f"= {slots:,} slots; filed {len(day):,}")
check("span in days / slots", (len(span), slots), (548, 2192))
missing, longest = {}, (0, None, None, None)
for m, g in day.groupby("mode"):
    a = tslib.audit_index(g.set_index("date"), "D")
    miss = span.difference(g.date)
    missing[m] = len(miss)
    run = pd.Series(miss).groupby((pd.Series(miss).diff().dt.days != 1).cumsum())
    for _, block in run:
        # the block that runs to the end of the file is a tail, not a gap
        if len(block) > longest[0] and block.iloc[-1] != span[-1]:
            longest = (len(block), m, block.iloc[0].date(), block.iloc[-1].date())
    say(f"   {m:<6} never filed {len(miss):>2}; last return "
        f"{g.date.max().date()}; dup={a['n_duplicated']} "
        f"monotonic={a['monotonic']}")
say(f"   longest gap: {longest[0]} days, {longest[1]}, {longest[2]} -> "
    f"{longest[3]}")
check("slots never filed", sum(missing.values()), 63)
check("never filed, by mode", missing,
      {"BRT": 4, "Bus": 19, "Ferry": 22, "Metro": 18})
check("longest gap", tuple(str(v) for v in longest),
      ("14", "Metro", "2026-02-09", "2026-02-22"))
decide("ridership_daily", "Days nobody filed, including 14 in a row for Metro "
       "(2026-02-09 → 02-22)",
       "Build the full 548-day × 4-mode calendar and difference it against "
       "the file",
       "Add the slot back as `filed = False` with every count missing, never "
       "zero. Lines break there and nothing is interpolated",
       sum(missing.values()))
tail = day.date >= "2026-09-22"
say(f"from 2026-09-22: {int(tail.sum())} of 36 slots filed, by "
    f"{sorted(day['mode'][tail].unique())} only")
check("slots filed from 2026-09-22", int(tail.sum()), 18)
decide("ridership_daily", "The last nine days are partial: Bus and Ferry "
       "stopped filing after 2026-09-21",
       "Last filing date per mode",
       "Keep the rows, flag them `partial_tail`. No network figure uses a day "
       "past 2026-09-21, and any chart that shows the days greys them",
       int(tail.sum()))

cal = (day.set_index(["date", "mode"])
          .reindex(pd.MultiIndex.from_product([span, plan.MODES],
                                              names=["date", "mode"]))
          .reset_index())
cal["filed"] = cal.trips_operated.notna()
cal["partial_tail"] = cal.date >= "2026-09-22"
counts = ["trips_scheduled", "trips_operated", "trips_on_time", "boardings",
          "delay_minutes"]
cal[counts] = cal[counts].astype("Int64")

year = int(day.boardings[day.date.between("2025-09-01", "2026-08-31")].sum())
check("boardings, 12 months to 2026-08-31", year, 845_531_940)
say(f"boardings, 12 months to 2026-08-31: {year:,} "
    f"({(year_dup / year - 1) * 100:+.2f}% with the copies left in)")
reg_total = int(reg.boardings_annual.sum())
y = cal[cal.date.between("2025-09-01", "2026-08-31")].copy()
month_mean = y.groupby(["mode", y.date.dt.to_period("M")]).boardings.transform("mean")
est = float(month_mean[~y.filed].sum())
say(f"register {reg_total:,} vs returns {year:,}: returns cover "
    f"{year / reg_total * 100:.1f}%. The {int((~y.filed).sum())} unfiled slots "
    f"in those 12 months, at their mode's mean for that month, would add "
    f"about {est:,.0f}, giving {(year + est) / reg_total * 100:.2f}% of the "
    "register. The gap is the days nobody filed")
check("returns as % of the register", round(year / reg_total * 100, 1), 96.8)
decide("ridership_daily", "Two files disagree on 12 months of boardings: "
       "873,564,130 in the register, 845,531,940 in the returns",
       "Same period, summed both ways",
       "Report it, change neither. Filling the unfiled days at their monthly "
       f"mean closes the gap to {abs(1 - (year + est) / reg_total) * 100:.2f}%, "
       "so it's missing paperwork, not missing riders",
       int((~y.filed).sum()))
cal.to_csv(os.path.join(CLEAN, "ridership_daily.csv"), index=False,
           date_format="%Y-%m-%d")


# ============================================================ 4. the fare table
header("fare_revenue.csv — the published fare table")
fare = pd.read_csv(os.path.join(RAW, "fare_revenue.csv"))
say(f"rows {len(fare)}; dtypes:", dtypes(fare))
say("ticket_type:", fare.ticket_type.value_counts().to_dict())
say(f"duplicate (month, mode, ticket_type): "
    f"{int(fare.duplicated(['month', 'mode', 'ticket_type']).sum())}; months "
    f"{fare.month.min()} -> {fare.month.max()} ({fare.month.nunique()})")
total_row = fare.ticket_type == "All tickets"
for v in ["trips", "revenue_pkr"]:
    dd = dashlib.drilldown_check(fare, "ticket_type", v,
                                 within=("month", "mode"),
                                 total_label="All tickets")
    say(f"drilldown_check({v}): {dd['parts_rows']} parts, {dd['total_rows']} "
        f"total rows; every row summed = {dd['sum_all_pct']:.1f}%; "
        f"reconciles {dd['reconciles']}, worst gap {dd['worst_abs']:.0f}")
    check(f"fare table, every row summed ({v})", round(dd["sum_all_pct"], 6), 200.0)
    check(f"parts match the published total ({v})", dd["reconciles"], True)
check("fare rows / parts / not parts",
      (len(fare), int((~total_row).sum()), int(total_row.sum())), (288, 216, 72))
decide("fare_revenue", "'All tickets' rows sit among their own parts",
       "`dashlib.drilldown_check()`: every row summed is exactly 200.0% of "
       "the parts",
       "Drop from the parts table: accurate, but a total isn't a part. Used "
       "once, as a check, which all 72 pass exactly", int(total_row.sum()))
fare = fare[~total_row].copy()
journeys, revenue = int(fare.trips.sum()), int(fare.revenue_pkr.sum())
check("journeys, 18 months", journeys, 934_051_014)
check("revenue, 18 months (PKR)", revenue, 36_669_953_119)
check("mean fare per journey (PKR)", round(revenue / journeys, 1), 39.3)
bpj = int(day.boardings.sum()) / journeys
say(f"boardings per journey, whole file: {bpj:.4f}. Boardings and journeys "
    "are different units and never share an axis")
check("boardings per journey", round(bpj, 2), 1.3)

# Is September 2026 a whole month in this table? The returns say how many
# boardings one journey makes per mode, so scale the filed days to 30 and see.
sep = day[day.date.dt.to_period("M") == "2026-09"].groupby("mode").boardings.mean() * 30
sep_j = fare[fare.month == "2026-09"].groupby("mode").trips.sum()
aug = day[day.date.dt.to_period("M") == "2026-08"].groupby("mode").boardings.mean() * 31
aug_j = fare[fare.month == "2026-08"].groupby("mode").trips.sum()
say("September 2026, boardings per journey if the month is whole:",
    (sep / sep_j).round(2).to_dict(), "vs August:", (aug / aug_j).round(2).to_dict())
decide("fare_revenue", "September 2026 can't be confirmed as a whole month",
       "The returns for it are partial. Scaling the filed days to 30 gives "
       "August's boardings per journey to within 0.02, so it looks whole",
       "Keep the rows. Every first-to-last comparison ends at 2026-08, and "
       "charts draw September lighter", int((fare.month == "2026-09").sum()))
fare.to_csv(os.path.join(CLEAN, "fare_revenue.csv"), index=False)


# ================================================== 5. what the screen rests on
header("the anchors the later tasks use")
q2 = lambda yr: day[day.trips_on_time.notna()
                    & day.date.between(f"{yr}-04-01", f"{yr}-06-30")]
dec = dashlib.rate_decomposition(q2(2025), q2(2026), "mode", "trips_on_time",
                                 "trips_operated")
say(f"on-time rate 2025 Q2 -> 2026 Q2: {dec['rate_before']:.2f}% -> "
    f"{dec['rate_after']:.2f}% ({dec['change']:+.2f} pts) = within "
    f"{dec['within']:+.2f}, mix {dec['mix']:+.2f}; reversal={dec['reversal']}")
say(dec["groups"].round(2).to_string())
check("network on-time, both quarters",
      (round(dec["rate_before"], 2), round(dec["rate_after"], 2)), (78.87, 80.60))
check("within / mix (pts)", (round(dec["within"], 2), round(dec["mix"], 2)),
      (-1.10, 2.82))
check("reversal", dec["reversal"], True)

header("the channel plan: channel_conflicts() on the Task D screen")
cc = dashlib.channel_conflicts(plan.PANELS)
say(f"ok={cc['ok']}  conflicts={cc['conflicts'] or 'none'}")
for ch, v in cc["channels_used"].items():
    say(f"   {ch:<10} {', '.join(v)}")
say(f"   redundant on purpose: {cc['redundant']}")
assert cc["ok"]

header("cvd_report() on the four mode colours actually used")
hexes = list(plan.MODE_COLOURS.values())
say("   " + ", ".join(f"{m} {h}" for m, h in plan.MODE_COLOURS.items()))
for kind in ("deutan", "protan", "tritan"):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        vizlib.cvd_report(hexes, kind)
    say(buf.getvalue().rstrip())
    *_, d = vizlib.worst_pair(hexes, kind)
    say(f"   worst pair dE {d:.1f} -> {vizlib.verdict(d)}")
say(f"normal vision: worst pair dE {vizlib.worst_pair(hexes)[-1]:.1f}")
say("Ferry's orange is pale on white, so every mode is also named in words "
    "wherever it's drawn.")

# ================================================================= the wrap-up
header(f"published checkpoints: {sum(c[3] for c in CHECKS)} of {len(CHECKS)} match")
for label, got, exp, ok in CHECKS:
    say(f"   {'PASS' if ok else 'FAIL'}  {label}: {got}"
        + ("" if ok else f"  (expected {exp})"))

lines = ["# Task A · Decisions table", "",
         "**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B", "",
         "Written by `partA_process.py`. Every count comes from the run, not "
         "from typing.", "",
         "| # | File | What | How I detected it | Rule applied | Rows affected |",
         "|---|---|---|---|---|---|"]
lines += [f"| {i} | `{f}` | {w} | {h} | {r} | {n:,} |"
          for i, (f, w, h, r, n) in enumerate(DECISIONS, 1)]
lines += ["",
          f"**Repaired** (the true value can be stated): {n_code} codes, "
          f"{int(low.sum())} boardings totals (×1,000), {int(frac.sum())} "
          f"concession shares (×100), {n_label} mode labels, {len(other)} "
          "dates.  ",
          "**Dropped** (counted twice if kept): 1 register row (D00), "
          f"{int(dup.sum())} re-submitted returns, {int(total_row.sum())} "
          "'All tickets' rows.  ",
          "**Made missing, never zero**: "
          f"{int(code_road.sum())} road lengths, {int(bad_p.sum())} "
          f"punctuality and {int(bad_c.sum())} cost-recovery codes, "
          f"{int(imposs.sum())} impossible on-time counts, "
          f"{sum(missing.values())} days nobody filed."]
with open(os.path.join(HERE, "partA_decisions.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
say("")
say(f"wrote clean/ ({', '.join(sorted(os.listdir(CLEAN)))}), partA_audit.txt, "
    "partA_decisions.md")
_audit.close()
assert all(c[3] for c in CHECKS), "a published checkpoint does not match"
