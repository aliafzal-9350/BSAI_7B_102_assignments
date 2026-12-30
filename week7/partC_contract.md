# Task C · The interaction contract

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · View: [`partC_interactive.html`](partC_interactive.html), default state [`partC_default.png`](partC_default.png), both from `partC_interactive.py`

## The default state

*All four modes over all 548 days: the metro passed the bus in July 2025 and now carries 2.7 times its
boardings.* That is the title, and it is true with no mouse. The two stretches nobody should read a trend
into (Metro, 9–22 Feb; Bus and Ferry, from 22 Sep) are greyed and named before anyone zooms.

## The controls

| Control | Changes | Doesn't change | Way back |
|---|---|---|---|
| **Mode buttons** (All, Metro, BRT, Bus, Ferry) | Which mode is drawn, and the vertical scale, which refits to it | The dates, the colours, the 28-day window | **All modes**, or **Reset** |
| **Drag, or the slider** | The dates in view | Which modes are drawn, the vertical scale, the means (never recomputed for the window) | Double-click, or **Reset** |
| **Hover** | Nothing. It reads out exact daily figures and the 28-day mean | Everything | Move away |
| **Reset to the default view** | Dates, mode and scale, all at once | – | It is the way back |

The dates can't be dragged past the data at either end.

## The thing the control must not invite

**"Ridership collapsed in September."** Zoom to September 2026 and add up what you see: Bus and Ferry
filed nothing for the last nine days, so the total falls when the riders didn't. A window over the
February gap does the same to the metro.

So the line under the title counts for the reader. It names the window, the modes and how many
mode-days in it were never filed. If more than 5% are missing, the window runs into the unfiled tail, or it is
shorter than 28 days, the line turns orange and says **don't total or compare this window**, and why. For
September it reads *18 of 120 mode-days were never filed (Bus 9, Ferry 9)*. The mean also stops at those
stretches instead of running through them.

**Adding filtered views up.** Here that is safe for boardings: one boarding is on one vehicle, so the four
modes sum to the network exactly. A **district** filter would not be. 28 of the 36 routes serve more than one
district, and `overlap_factor()` says the filtered views would add to **3.096×** the network. That control
doesn't exist, on purpose.

**What's still open.** Someone can screenshot one mode without the line above it. "Ferry only" also fills the
panel with a mode that carries 40,000 boardings a day. The line says the scale has changed, but a crop loses it.
