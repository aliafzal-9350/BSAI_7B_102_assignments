# Task D1 · One logistic step by hand

**Ali Afzal** · SU92-BSAIM-F23-102 · BSAI · Section 7B · Data: `data/logit_four.csv`

Four students, hours x = 1, 2, 3, 4 and passed y = 0, 0, 1, 1. `partD_logistic.py` repeats every number in code.

**1. At w = b = 0**, every p = σ(0) = 1 / (1 + 1) = **0.5**.

**2. The loss.** Each student adds −ln 0.5, whichever class they are in: J = (4 × 0.6931471806) / 4 = **0.6931471806 = ln 2**.

**3. ∂J/∂b** is the mean of (p − y):

(0.5 + 0.5 − 0.5 − 0.5) / 4 = **0**

It is exactly 0 because half of them passed. Predicting 0.5 for everyone already gets the average right, so moving b alone can't help.

**4. ∂J/∂w** is the mean of (p − y)·x:

(0.5·1 + 0.5·2 − 0.5·3 − 0.5·4) / 4 = (0.5 + 1 − 1.5 − 2) / 4 = −2 / 4 = **−0.5**

**5. One step with η = 1:** w = 0 − 1 × (−0.5) = **0.5**, and b = 0 − 1 × 0 = **0**.

**6. The new probabilities**, p = σ(0.5x):

| Student | 0.5x | e^(−0.5x) | p | y | −ln(probability given to what happened) |
|---|---|---|---|---|---|
| A | 0.5 | 0.606531 | 1 / 1.606531 = **0.622459** | 0 | −ln(0.377541) = 0.974077 |
| B | 1.0 | 0.367879 | 1 / 1.367879 = **0.731059** | 0 | −ln(0.268941) = 1.313262 |
| C | 1.5 | 0.223130 | 1 / 1.223130 = **0.817574** | 1 | −ln(0.817574) = 0.201413 |
| D | 2.0 | 0.135335 | 1 / 1.135335 = **0.880797** | 1 | −ln(0.880797) = 0.126928 |

**7. The new loss:** (0.974077 + 1.313262 + 0.201413 + 0.126928) / 4 = 2.615680 / 4 = **0.653920** (0.6539199902 before rounding).

The loss fell from 0.6931 to 0.6539. C and D improved, and A and B got *worse*: with b still at 0 the curve can only tilt about zero hours, so it rises for everyone. The next step has a gradient in b and starts to fix that.

**What happens if you keep going** is in [partD_note.md](partD_note.md). A line at 2.5 hours splits the four perfectly, so the weights never settle.
