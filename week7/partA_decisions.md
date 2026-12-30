# Task A · Decisions table

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B

Written by `partA_process.py`. Every count comes from the run, not from typing.

| # | File | What | How I detected it | Rule applied | Rows affected |
|---|---|---|---|---|---|
| 1 | `district_transit` | `code` typed two ways: 'd13' and 'D 20' | 2 GeoJSON features have no register row, and 2 register codes have no feature | Repair: strip spaces, upper-case. The true value is certain, because each repaired code's district name matches the boundary file | 2 |
| 2 | `district_transit` | D00 'Qilabad Capital Territory' is not a district | No boundary in `regions.geojson`; its point lies inside D17's polygon | Drop. The row isn't wrong, but it's a part of Qilabad (D17), so keeping it counts 2,890,000 people twice | 1 |
| 3 | `district_transit` | `boardings_annual` filed in thousands for D05, D15 and D23 | Range check: 0.01–0.02 boardings per resident a year, against 4.7–30.7 in the other 21 | Repair ×1,000. All three land inside the others' range, and the national total then matches `routes.csv` to within 700 | 3 |
| 4 | `district_transit` | `fare_concession_pct` holds fractions (0.327) among percentages | Range check: 4 values below 1, the other 20 are 20.9–38.5 | Repair ×100. Nothing lies between 0.43 and 20.9, so the two units can't be confused | 4 |
| 5 | `district_transit` | `road_km` = -1 (not-surveyed code) | Range check: a length can't be negative; -1 is the only negative value | Set to missing, never zero. Not used by any figure | 2 |
| 6 | `routes` | `mode` typed three ways for one mode: 'BRT', 'brt', 'Bus Rapid Transit' | `value_counts()`: 6 labels for the 4 modes in the other two files | Repair: map all three to 'BRT' | 3 |
| 7 | `routes` | `punctuality_pct` = 999 (AVL feed's not-available code) | Range check: above 100% | Set to missing | 3 |
| 8 | `routes` | `cost_recovery_pct` = 0.0 on two routes that sell fares | A route with 5–10 million boardings can't recover exactly nothing: the zero is a code | Set to missing | 2 |
| 9 | `routes` | D04, D06, D07, D16 appear in no route's `districts_served`, but the register gives them stops and boardings | Set difference between the register's codes and every code listed in the route table | Report it, change neither: I can't tell which file is incomplete. It needs an answer from operations before a corridor is sited there | 4 |
| 10 | `routes` | `districts_served` is a list, not a category | `dashlib.overlap_factor()`: summing by district gives 3.096× the network | Never sum this file by district. District figures come only from the register, and no district filter is built on routes | 28 |
| 11 | `ridership_daily` | `date` is text in two formats: ISO and dd/mm/yyyy | Regex on the raw text. In the 385 non-ISO rows field 1 reaches 31 and field 2 never passes 12, so field 1 is the day | Parse each format explicitly. Never let pandas guess: month-first would accept 155 of these rows without an error | 385 |
| 12 | `ridership_daily` | Bus returns for May 2026 were submitted twice | `duplicated()` on every column, run **after** parsing dates (before, it finds only 23 of the 30) | Drop the copy, keep one. Left in, bus boardings for that month are exactly 2.00× too high | 30 |
| 13 | `ridership_daily` | More trips on time than were run | `trips_on_time > trips_operated` | Set `trips_on_time` to missing and keep the row. The day's boardings are ordinary, so they stay in ridership; punctuality leaves the day out of **both** the numerator and the denominator | 7 |
| 14 | `ridership_daily` | Days nobody filed, including 14 in a row for Metro (2026-02-09 → 02-22) | Build the full 548-day × 4-mode calendar and difference it against the file | Add the slot back as `filed = False` with every count missing, never zero. Lines break there and nothing is interpolated | 63 |
| 15 | `ridership_daily` | The last nine days are partial: Bus and Ferry stopped filing after 2026-09-21 | Last filing date per mode | Keep the rows, flag them `partial_tail`. No network figure uses a day past 2026-09-21, and any chart that shows the days greys them | 18 |
| 16 | `ridership_daily` | Two files disagree on 12 months of boardings: 873,564,130 in the register, 845,531,940 in the returns | Same period, summed both ways | Report it, change neither. Filling the unfiled days at their monthly mean closes the gap to 0.04%, so it's missing paperwork, not missing riders | 38 |
| 17 | `fare_revenue` | 'All tickets' rows sit among their own parts | `dashlib.drilldown_check()`: every row summed is exactly 200.0% of the parts | Drop from the parts table: accurate, but a total isn't a part. Used once, as a check, which all 72 pass exactly | 72 |
| 18 | `fare_revenue` | September 2026 can't be confirmed as a whole month | The returns for it are partial. Scaling the filed days to 30 gives August's boardings per journey to within 0.02, so it looks whole | Keep the rows. Every first-to-last comparison ends at 2026-08, and charts draw September lighter | 12 |

**Repaired** (the true value can be stated): 2 codes, 3 boardings totals (×1,000), 4 concession shares (×100), 3 mode labels, 385 dates.  
**Dropped** (counted twice if kept): 1 register row (D00), 30 re-submitted returns, 72 'All tickets' rows.  
**Made missing, never zero**: 2 road lengths, 3 punctuality and 2 cost-recovery codes, 7 impossible on-time counts, 63 days nobody filed.
