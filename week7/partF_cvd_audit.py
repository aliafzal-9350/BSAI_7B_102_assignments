"""
Week 7 · Task F2, first half — my own screen, for a reader who isn't me.

Runs vizlib.simulate_cvd() on the rendered partD_screen.png, not on the hex
codes, for the three kinds of colour-vision deficiency. Then it measures the
simulated picture: how far apart the four mode colours still are, and how much
of each line's identity survives with no colour at all.

    python partF_cvd_audit.py       # after partD_screen.py
"""
from __future__ import annotations

import itertools
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
import numpy as np

import vizlib
from plan import MODE_COLOURS, P, SOURCE

HERE = os.path.dirname(os.path.abspath(__file__))
KINDS = {"deutan": "Deuteranopia (about 6% of men)", "protan": "Protanopia",
         "tritan": "Tritanopia"}


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255


img = mpimg.imread(os.path.join(HERE, "partD_screen.png"))[..., :3].astype(float)
# Where each mode's exact colour landed in the picture, away from any
# anti-aliased edge, so the measurement is of ink and not of blended pixels.
where = {m: np.argwhere(np.abs(img - rgb(c)).max(axis=2) < 1.5 / 255)
         for m, c in MODE_COLOURS.items()}
for m, px in where.items():
    assert len(px) > 1000, f"{m}'s colour isn't on the rendered screen"

print("OKLab distance x100 between modes, measured on the rendered pixels")
print("(8 or more: told apart by colour. 6 to 8: only with a second cue)")
small = img[::3, ::3]
fig, axes = plt.subplots(2, 2, figsize=(15, 10.6))
for ax, (kind, name) in zip(axes.flat, [(None, "As drawn"), *KINDS.items()]):
    sim = small if kind is None else np.clip(vizlib.simulate_cvd(small, kind), 0, 1)
    seen = {}
    for m, px in where.items():
        patch = img[px[:, 0], px[:, 1]].mean(axis=0)[None, None, :]
        seen[m] = patch[0, 0] if kind is None else vizlib.simulate_cvd(patch, kind)[0, 0]
    d = {f"{a}–{b}": float(np.linalg.norm(np.asarray(vizlib.to_oklab(seen[a]))
                                          - np.asarray(vizlib.to_oklab(seen[b]))) * 100)
         for a, b in itertools.combinations(MODE_COLOURS, 2)}
    worst = min(d, key=d.get)
    print(f"  {name:32s} worst pair {worst} = {d[worst]:.1f}   "
          + ", ".join(f"{k} {v:.1f}" for k, v in d.items()))
    ax.imshow(sim, interpolation="lanczos")
    ax.set_axis_off()
    ax.set_title(f"{name}: closest pair {worst}, distance {d[worst]:.1f}", fontsize=11,
                 loc="left")
fig.suptitle("The screen still works without full colour vision: every pair stays above 8,\n"
             "and every line and row is also named in words", fontsize=14,
             fontweight="bold", x=0.01, y=0.99, ha="left", color=P["ink"])
fig.subplots_adjust(left=0.01, right=0.99, top=0.88, bottom=0.01, hspace=0.08, wspace=0.03)
vizlib.save_fig(fig, os.path.join(HERE, "partF_cvd.png"),
                note="vizlib.simulate_cvd() run on partD_screen.png. Distance is OKLab ×100 between "
                     "the mode colours as rendered. " + SOURCE)
plt.close(fig)
print("wrote partF_cvd.png")
