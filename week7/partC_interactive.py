"""
Week 7 · Task C — Task B's trend chart, made interactive.

partB_1.png shows boardings per day by mode. Here a reader can hover a day,
filter to one mode and zoom to any window. Because they choose the window, the
page counts for them: a line under the title says how many mode-days in view
were never filed, and turns into a warning when the window isn't safe to total.

Reads only clean/, so run partA_process.py first.

    python partC_interactive.py
        -> partC_interactive.html   self-contained, opens offline
        -> partC_default.png        what a reader sees before touching anything

The PNG is a real screenshot, so it needs Edge or Chrome. Without one the HTML
is still written and the committed PNG is left alone.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile

import pandas as pd
import plotly.graph_objects as go

from plan import MODE_COLOURS, MODES, P, SOURCE

HERE = os.path.dirname(os.path.abspath(__file__))
CLEAN = os.path.join(HERE, "clean")
WINDOW, MIN_FILED = 28, 21                       # the same rule as partB_1
FIRST, LAST = "2025-04-01", "2026-09-30"
TAIL = "2026-09-22"                              # Bus and Ferry stop filing
WIDTH, HEIGHT = 1180, 760

cal = pd.read_csv(os.path.join(CLEAN, "ridership_daily.csv"), parse_dates=["date"])
wide = cal.pivot(index="date", columns="mode", values="boardings")[MODES]
smooth = wide[wide.index < TAIL].rolling(
    WINDOW, center=True, min_periods=MIN_FILED).mean().reindex(wide.index)

fig = go.Figure()
for m in MODES:
    fig.add_trace(go.Scatter(
        x=wide.index, y=wide[m], name=f"{m}, each day", legendgroup=m,
        showlegend=False, mode="lines", opacity=0.4, connectgaps=False,
        line=dict(color=MODE_COLOURS[m], width=1),
        hovertemplate="%{y:,.0f} boardings<extra>" + m + "</extra>"))
    fig.add_trace(go.Scatter(
        x=smooth.index, y=smooth[m], name=m, legendgroup=m, mode="lines",
        connectgaps=False, line=dict(color=MODE_COLOURS[m], width=3),
        hovertemplate="%{y:,.0f}<extra>" + f"{m}, {WINDOW}-day mean</extra>"))

# Each line is named at the right edge, so a mode is never identified by hue
# alone. These are the first four annotations: the page moves them on zoom.
for m in MODES:
    fig.add_annotation(name=m, x=1.005, xref="paper", y=smooth[m].dropna().iloc[-1],
                       yref="y", text=m, showarrow=False, xanchor="left",
                       font=dict(size=14, color=P["ink"]))

fig.add_vrect(x0=TAIL, x1=LAST, fillcolor=P["muted"], opacity=0.35, line_width=0)
fig.add_vrect(x0="2026-02-09", x1="2026-02-22", fillcolor=P["muted"],
              opacity=0.18, line_width=0)
for x, t, a in [("2026-02-15", "9–22 Feb:<br>no Metro return", "center"),
                ("2026-09-21", "from 22 Sep: Bus and<br>Ferry stopped filing", "right")]:
    fig.add_annotation(x=x, y=1.0, yref="paper", text=t, showarrow=False,
                       xanchor=a, yanchor="top", font=dict(size=11, color=P["ink_soft"]))

# The mode buttons leave the dates alone; only Reset changes both.
buttons = [dict(label="All modes", method="update",
                args=[{"visible": [True] * len(fig.data)}, {}])]
for m in MODES:
    buttons.append(dict(label=f"{m} only", method="update", args=[
        {"visible": [t.legendgroup == m for t in fig.data]}, {}]))

fig.update_layout(
    template="plotly_white", width=WIDTH, height=HEIGHT - 130,
    font=dict(family="DejaVu Sans, Segoe UI, Arial, sans-serif", size=13, color=P["ink"]),
    hovermode="x unified", dragmode="zoom", showlegend=False,
    margin=dict(l=80, r=80, t=60, b=30),
    yaxis=dict(title="Boardings per day", rangemode="tozero", gridcolor=P["grid"],
               tickformat=",", fixedrange=True),
    # The axis can't be dragged past the data in either direction.
    xaxis=dict(range=[FIRST, LAST], minallowed=FIRST, maxallowed=LAST,
               gridcolor=P["grid"], rangeslider=dict(visible=True, thickness=0.08)),
    updatemenus=[dict(type="buttons", direction="right", x=0, xanchor="left",
                      y=1.13, yanchor="top", buttons=buttons, showactive=True,
                      bgcolor="white", bordercolor=P["muted"])])

# ---- what the page knows about every window a reader can choose ------------
facts = {m: {"filed": [int(v) for v in wide[m].notna()],
             "mean": [None if pd.isna(v) else round(v) for v in smooth[m]]}
         for m in MODES}
script = """
const plot = document.getElementById('{plot_id}');
const DAYS = __DAYS__, FACTS = __FACTS__, TAIL = '__TAIL__';
const day = s => String(s).slice(0, 10);
let busy = false;                       // our own label moves mustn't re-trigger us
function describe() {
  const r = plot._fullLayout.xaxis.range.map(day);
  const lo = r[0] < DAYS[0] ? DAYS[0] : r[0];
  const hi = r[1] > DAYS[DAYS.length - 1] ? DAYS[DAYS.length - 1] : r[1];
  const modes = Object.keys(FACTS).filter(m =>
    plot.data.some(t => t.legendgroup === m && t.visible !== false && t.visible !== 'legendonly'));
  let slots = 0, holes = [];
  for (const m of modes) {
    let miss = 0;
    DAYS.forEach((d, i) => { if (d >= lo && d <= hi) { slots++; if (!FACTS[m].filed[i]) miss++; } });
    if (miss) holes.push([m, miss]);
  }
  const missing = holes.reduce((a, h) => a + h[1], 0);
  const share = slots ? missing / slots * 100 : 0;
  const span = DAYS.filter(d => d >= lo && d <= hi).length;
  const el = document.getElementById('window-note');
  const full = lo === DAYS[0] && hi === DAYS[DAYS.length - 1];
  let msg = `<b>In view:</b> ${lo} → ${hi} (${span} days), ${modes.join(', ')}. `
    + `${missing} of ${slots.toLocaleString('en')} mode-days were never filed`
    + (holes.length ? ` (${holes.map(h => h[0] + ' ' + h[1]).join(', ')})` : '') + '. ';
  const why = [];
  if (!full && share > 5) why.push(`${share.toFixed(0)}% of this window is missing`);
  if (!full && hi >= TAIL && modes.some(m => m === 'Bus' || m === 'Ferry'))
    why.push('it ends in days Bus and Ferry never filed');
  if (span < 28) why.push('it is shorter than the 28-day mean, so day-of-week swings look like trends');
  if (why.length) msg += '⚠ <b>Don\\'t total or compare this window:</b> ' + why.join('; ') + '.';
  if (modes.length === 1) msg += ` One mode is not the network, and the vertical scale now fits ${modes[0]} alone.`;
  el.innerHTML = msg;
  el.className = why.length ? 'warn' : '';
  // Keep each name beside its own line: at the last mean inside the window.
  const names = Object.keys(FACTS), move = {};
  names.forEach((m, k) => {
    let y = null;
    DAYS.forEach((d, i) => { if (d >= lo && d <= hi && FACTS[m].mean[i] !== null) y = FACTS[m].mean[i]; });
    move[`annotations[${k}].visible`] = modes.includes(m) && y !== null;
    if (y !== null) move[`annotations[${k}].y`] = y;
  });
  busy = true;
  Plotly.relayout(plot, move).then(() => { busy = false; });
}
for (const e of ['plotly_relayout', 'plotly_restyle', 'plotly_update'])
  plot.on(e, () => { if (!busy) describe(); });
document.getElementById('reset').onclick = () => Plotly.update(plot,
  {visible: true}, {'xaxis.range': ['__FIRST__', '__LAST__'], 'yaxis.autorange': true,
                    'updatemenus[0].active': 0});
describe();
"""
for k, v in {"__DAYS__": json.dumps([d.strftime("%Y-%m-%d") for d in wide.index]),
             "__FACTS__": json.dumps(facts), "__TAIL__": TAIL,
             "__FIRST__": FIRST, "__LAST__": LAST}.items():
    script = script.replace(k, v)

chart = fig.to_html(include_plotlyjs=True, full_html=False, div_id="transit-chart", post_script=script,
                    config={"displaylogo": False, "displayModeBar": False,
                            "doubleClick": "reset"})
page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Boardings per day by mode · Week 7 Task C</title>
<style>
 body {{ font-family: "DejaVu Sans", "Segoe UI", Arial, sans-serif; color: {P['ink']};
        background: #fff; margin: 0; padding: 18px 0 0 18px; width: {WIDTH}px; }}
 h1 {{ font-size: 20px; margin: 0 0 4px; }}
 p {{ margin: 0; font-size: 13px; color: {P['ink_soft']}; line-height: 1.45; }}
 #window-note {{ margin: 8px 0 0; padding: 7px 10px; font-size: 13px; line-height: 1.45;
        color: {P['ink']}; background: #F3F6F9; border-left: 4px solid {P['muted']}; }}
 #window-note.warn {{ background: #FDF1E7; border-left-color: {P['highlight']}; }}
 #reset {{ font: inherit; font-size: 13px; float: right; margin-right: 80px; padding: 6px 12px;
        border: 1px solid {P['ink_soft']}; border-radius: 4px; background: #fff; cursor: pointer; }}
 .src {{ font-size: 11px; margin: 4px 0 14px; }}
</style></head><body>
<button id="reset">Reset to the default view</button>
<h1>The metro passed the bus in July 2025 and now carries 2.7× its boardings</h1>
<p>Click a mode to see it alone (the dates stay as they are) · drag across the chart or move the slider to zoom ·
hover for exact figures</p>
<div id="window-note"></div>
{chart}
<p class="src">Unit: boardings (one person entering one vehicle), not journeys. Thin line: each
filed day. Thick line: {WINDOW}-day centred mean, blank where fewer than {MIN_FILED} of its days
were filed. Unfiled days are gaps, never zeros. Each boarding belongs to exactly one mode, so the
four modes do add up to the network. {SOURCE}</p>
</body></html>"""
out = os.path.join(HERE, "partC_interactive.html")
with open(out, "w", encoding="utf-8") as fh:
    fh.write(page)
print(f"wrote partC_interactive.html ({os.path.getsize(out) / 1e6:.1f} MB, opens offline)")


# ---- the default state, for a reader with no mouse ------------------------
def find_browser():
    names = ["msedge", "chrome", "google-chrome", "chromium", "chromium-browser"]
    paths = [shutil.which(n) for n in names]
    for root in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles")):
        if root:
            paths += [os.path.join(root, "Microsoft", "Edge", "Application", "msedge.exe"),
                      os.path.join(root, "Google", "Chrome", "Application", "chrome.exe")]
    paths.append("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    return next((p for p in paths if p and os.path.exists(p)), None)


browser = find_browser()
if browser is None:
    print("no Edge or Chrome found: partC_default.png left as committed")
else:
    from PIL import Image                        # installed with matplotlib
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        shot = os.path.join(tmp, "shot.png")
        subprocess.run([browser, "--headless", "--disable-gpu", "--hide-scrollbars",
                        "--no-first-run", f"--user-data-dir={os.path.join(tmp, 'p')}",
                        "--force-device-scale-factor=3",
                        f"--window-size={WIDTH + 30},{HEIGHT + 60}",
                        "--virtual-time-budget=4000", f"--screenshot={shot}",
                        "file:///" + out.replace(os.sep, "/").lstrip("/")],
                       check=True, capture_output=True, timeout=90)
        with Image.open(shot) as im:
            im.convert("RGB").save(os.path.join(HERE, "partC_default.png"),
                                   dpi=(300, 300), optimize=True)
            print(f"wrote partC_default.png ({im.width}×{im.height} px, 300 dpi)")
