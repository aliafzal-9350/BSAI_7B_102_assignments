# Task E · The note

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · Screen: [`partD_screen.png`](partD_screen.png), from `partD_screen.py`

**Message.** The network's punctuality rose 1.73 points, but every mode got less punctual: the rise comes
from running more metro and fewer buses, not from better service.

**Reader.** The Secretary first. That tile is top left and carries the reversal in its own words, because
nothing else will be read. The finance director's panels are bottom left and centre. The journalist gets
the period, unit and denominator in the line under the headline.

**Reading order in one sentence.** Is it better (tile), is that real (modes), why (mix), then the money
(ridership, fares), then the place (map).

## Parameters, and why

| Parameter | Choice | Reason |
|---|---|---|
| Window, punctuality | 2025 Q2 vs 2026 Q2 | Two complete quarters in the same season. First 3 vs last 3 complete months gives +2.02, first 6 vs last 6 gives +1.52, and all four modes fall in both |
| Aggregation | Departures on time ÷ departures run, totals first | A mean of daily percentages would count a ferry day the same as a bus day |
| Unit | Boardings for ridership, journeys for fares, never on one axis | 1,000 journeys make about 1,300 boardings |
| Smoothing | 28-day centred mean, blank below 21 filed days | Four whole weeks cancel the weekday pattern. The minimum keeps the 14-day metro gap a gap |
| Denominator, map | Resident population of the district | The corridor is for the people who live there |
| Breaks | Jenks, 5 classes: 4.7, 8.1, 11.9, 16.2, 20.4, 30.7 | GVF 0.966. The top class holds exactly the three districts that stand apart |
| Projection | Lambert equal-area | Shade fills area, so area has to be true |
| Suppression | None: 0 of 24 | The smallest district still has millions of boardings, so no rate here is small-number noise |

## The counterfactual

A count map would have pointed at **Qilabad (D17), Ilyaspur (D09) and Mehrabad (D13)**. That is a map of
where people live: r(boardings, population) = **+0.945**, against **+0.249** for the rate. Per resident, the
top three are **Lashkar (D12, 30.7), Ushkan (D21, 28.1) and Ilyaspur (D09, 25.5)**. The count version takes
the corridor away from **Lashkar and Ushkan**, 13th and 17th by population, and offers it to Qilabad and
Mehrabad, whose residents board 16.2 and 15.3 times a year, barely above the national 15.1.

**Ilyaspur** is on both lists because it is both: second largest, *and* served by 43 stops per 100,000 people
where Qilabad and Mehrabad have 24 and 23. On a map the five most populous districts are 12.6% of the land for
59.9% of the people, so shade alone also underplays them.

**Where the rate version misleads too.** Boardings per resident tracks stops per resident almost perfectly
(r = **+0.98**). So this map shows where service already is, not where it is missing, and "highest rate gets the
corridor" would reward the best-served districts again. The rate is the fairer way to compare use. It is not
evidence of unmet need, and the board should ask for that separately.

One thing to settle first: **D04, D06, D07 and D16** have stops and boardings in the register, but no route
lists them as served. Operations should say which file is right before any of the four is compared.
