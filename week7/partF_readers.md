# Task F2 · My screen, read by someone who isn't me

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · Screen: [`partD_screen.png`](partD_screen.png)

**Status: half done.** The colour-vision audit below is complete. The five readers have **not been asked yet**,
so the table is empty and this bonus isn't claimed until it is filled in.

## 1 · Colour vision, on the rendered image

`partF_cvd_audit.py` runs `vizlib.simulate_cvd()` over the exported PNG and measures the mode colours as they
landed on the page ([`partF_cvd.png`](partF_cvd.png)). Distance is OKLab × 100; 8 or more can be told apart by colour.

| Reader | Closest pair | Distance |
|---|---|---|
| Full colour vision | Bus – Ferry | 15.6 |
| Deuteranopia | BRT – Bus | 11.0 |
| Protanopia | BRT – Ferry | 11.4 |
| Tritanopia | Metro – BRT | 8.6 |

The tightest case is tritanopia, where metro and BRT move together. Nobody has to rely on it: each line is named
at its end, each row is named on its axis, and before/after is open against filled, not a second colour.

**What the audit changed.** The words "Not an improvement" were first set in the course's highlight orange. That
is the exact hue that means *Bus* on this screen, so one channel was carrying two meanings. They are bold ink now.

## 2 · Five readers, twenty seconds each

Protocol: hand over `partD_screen.png` with no introduction, count twenty seconds, take it away, and ask *"What was
the one thing it told you?"* Write the answer word for word, right or wrong. The answer the screen is built for:
*punctuality went up only because there is more metro; every mode got worse.*

| # | Who (no names) | Their sentence, word for word | Got the reversal? |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |
| 4 | | | |
| 5 | | | |

**What I would change:** *to be written from the answers.*
