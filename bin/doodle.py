"""`doodle` scene type: self-drawing line-art icons (Tabler outline set, MIT, brand/icons/tabler) with hand-drawn
arrows, scribble circles and handwritten labels. Works in every theme; looks its best with theme "sketch".

viz = {"layout": "one" | "row" | "flow" | "versus" | "cycle",
       "items": [{"icon": "server", "label": "Data centre"}, ...],   # one:1 · row:2–4 · flow:2–4 · versus:2 · cycle:3–4
       "hi": 1,                 # optional: index of the item to circle in the accent colour
       "note": "uses 10× power"}  # optional (layout one): handwritten side note with an arrow
Icon names: any Tabler outline name — search with `vf.py icons <words>`. Unknown names are resolved to the
closest match (warning on stderr). Labels ≤ 22 chars; `onscreen` is the handwritten headline.
"""
import html
import json
import math
import re
import sys
from functools import lru_cache
from pathlib import Path

VF = Path(__file__).resolve().parent.parent
ICONS = VF / "brand/icons/tabler"
e = html.escape
LAYOUTS = {"one": (1, 1), "row": (2, 4), "flow": (2, 4), "versus": (2, 2), "cycle": (3, 4)}


@lru_cache(None)
def _meta():
    return json.loads((ICONS / "icons.json").read_text())


def search(query, n=12):
    """Rank icon names for a free-text query (name and tag matches)."""
    words = [w for w in re.split(r"[^a-z0-9]+", query.lower()) if w]
    scored = []
    for name, m in _meta().items():
        if "outline" not in m.get("styles", {}):
            continue
        parts, tags = name.split("-"), [str(t).lower() for t in m.get("tags", [])]
        sc, hit = 0, 0
        if "-".join(words) == name:
            sc += 20
        for w in words:
            g = 5 if w in parts else 3 if w in tags else 1 if (any(w in t for t in tags) or w in name) else 0
            sc, hit = sc + g, hit + (g > 0)
        if sc:
            scored.append((-hit, -sc, len(name), name))  # icons matching more of the words win
    return [x[-1] for x in sorted(scored)[:n]]


def resolve(name):
    name = str(name).strip().lower().replace(" ", "-").replace("_", "-")
    if (ICONS / "outline" / f"{name}.svg").exists():
        return name
    best = search(name, 1)
    pick = best[0] if best else "help-circle"
    print(f"doodle: icon {name!r} not found, using {pick!r} (find names with: vf.py icons <words>)", file=sys.stderr)
    return pick


@lru_cache(None)
def shapes(name):
    """Inner drawable elements of an icon, each given pathLength=1 so one dash animation draws any shape."""
    svg = (ICONS / "outline" / f"{name}.svg").read_text()
    els = re.findall(r"<(path|circle|rect|line|polyline|polygon|ellipse)\b([^>]*?)/?>", svg)
    out = []
    for tag, attrs in els:
        if 'stroke="none"' in attrs:
            continue
        out.append(f'<{tag}{attrs.rstrip()} pathLength="1" stroke-dasharray="1 2" stroke-dashoffset="1" class="ds"/>')
    return "".join(out)


def icon_svg(name, size, col, sw=1.55):
    return (f'<svg class="dicon" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{col}" '
            f'stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">{shapes(name)}</svg>')


def wobble_circle(cx, cy, rx, ry, seed, col, sw=7):
    """A hand-scribbled loop around a point: slightly more than one turn, wobbly radius."""
    pts = []
    for k in range(0, 49):
        a = -2.2 + k / 48 * (2 * math.pi + 0.55)
        j = 1 + 0.045 * math.sin(a * 3 + seed) + 0.03 * math.sin(a * 7 + seed * 2)
        pts.append(f"{cx + rx * j * math.cos(a):.1f},{cy + ry * j * math.sin(a):.1f}")
    return (f'<polyline class="scrib" points="{" ".join(pts)}" fill="none" stroke="{col}" stroke-width="{sw}" '
            f'stroke-linecap="round" stroke-linejoin="round" pathLength="1" stroke-dasharray="1 2" stroke-dashoffset="1"/>')


def arrow(x1, y1, x2, y2, bend, col, sw=6):
    """Curved hand-drawn arrow from (x1,y1) to (x2,y2); `bend` pushes the curve sideways."""
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy) or 1
    cx, cy = mx - dy / L * bend, my + dx / L * bend
    ang = math.atan2(y2 - cy, x2 - cx)
    h = 26
    hx1, hy1 = x2 - h * math.cos(ang - 0.45), y2 - h * math.sin(ang - 0.45)
    hx2, hy2 = x2 - h * math.cos(ang + 0.45), y2 - h * math.sin(ang + 0.45)
    a = (f'stroke="{col}" stroke-width="{sw}" fill="none" stroke-linecap="round" stroke-linejoin="round" '
         f'pathLength="1" stroke-dasharray="1 2" stroke-dashoffset="1"')
    return (f'<path class="arr" d="M{x1:.0f},{y1:.0f} Q{cx:.0f},{cy:.0f} {x2:.0f},{y2:.0f}" {a}/>'
            f'<path class="arrh" d="M{hx1:.0f},{hy1:.0f} L{x2:.0f},{y2:.0f} L{hx2:.0f},{hy2:.0f}" {a}/>')


def scene_html(i, s, C, headline_px):
    """(inner_html, gsap_js, beat_times) for a doodle shot. Canvas: 760×640 box under the headline."""
    v, p, on = s.get("viz") or {}, f"s{i}", s.get("onscreen", "")
    layout = v.get("layout", "row")
    if layout not in LAYOUTS:
        raise SystemExit(f"shot {s.get('id')}: doodle layout {layout!r} (use {'|'.join(LAYOUTS)})")
    lo, hi_n = LAYOUTS[layout]
    items = (v.get("items") or [])[:hi_n]
    if len(items) < lo:
        raise SystemExit(f"shot {s.get('id')}: doodle layout {layout!r} needs {lo}–{hi_n} items")
    for it in items:
        it["icon"] = resolve(it.get("icon", "help-circle"))
    hi = v.get("hi")
    ink, acc, red = C["t"], C["g"], C["r"]
    BW, BH = 760, 640
    svg, lab, js, beats = [], [], [], []
    dur = s["duration"]
    # drawing schedule: headline first, then items, spread over the first ~55% of the shot (min 0.45 s each)
    t0 = 0.35
    step = max(0.4, min(0.7, (dur * 0.45) / max(len(items), 1)))

    def place(k, x, y, size, col):
        """Icon k centred at (x,y) in box coordinates + its label under it."""
        svg.append(f'<g id="{p}-i{k}" transform="translate({x - size / 2:.0f},{y - size / 2:.0f}) scale({size / 24:.3f})" '
                   f'fill="none" stroke="{col}" stroke-width="{1.55 if size < 300 else 1.25}" stroke-linecap="round" stroke-linejoin="round">'
                   f'{shapes(items[k]["icon"])}</g>')

    def label(k, x, y, w, fs, col=None):
        txt = items[k].get("label", "")
        if txt:
            lab.append(f'<div class="dlab" id="{p}-l{k}" style="left:{x - w / 2:.0f}px;top:{y:.0f}px;width:{w:.0f}px;font-size:{fs}px;color:{col or ink}">{e(txt)}</div>')

    if layout == "one":
        place(0, BW / 2, 300, 400, acc if hi == 0 else ink)
        label(0, BW / 2, 530, 700, 66)
        if hi == 0:
            svg.append(wobble_circle(BW / 2, 300, 250, 235, 1.3, acc))
        if v.get("note"):
            lab.append(f'<div class="dnote" id="{p}-note" style="color:{red}">{e(v["note"])}</div>')
            svg.append(arrow(640, 60, 560, 160, -40, red, 5))
    elif layout in ("row", "versus"):
        n = len(items)
        size = {2: 300, 3: 225, 4: 172}[n]
        xs = [BW * (k + 0.5) / n for k in range(n)]
        if layout == "versus":
            xs = [190, BW - 190]
        for k, x in enumerate(xs):
            place(k, x, 270, size, acc if hi == k else ink)
            label(k, x, 270 + size / 2 + 30, BW / n - 10, 54 if n < 4 else 44)
            if hi == k:
                svg.append(wobble_circle(x, 270, size * .68, size * .64, k + .7, acc))
        if layout == "versus":
            lab.append(f'<div class="dvs" id="{p}-vs" style="color:{red}">vs</div>')
    elif layout == "flow":
        n = len(items)
        size = {2: 240, 3: 190, 4: 140}[n]
        gap = BH / n
        for k in range(n):
            y = gap * (k + 0.5)
            x = 150 if k % 2 == 0 else 330
            place(k, x, y, size, acc if hi == k else ink)
            lab.append(f'<div class="dlab dl-side" id="{p}-l{k}" style="left:{x + (size * .72 + 18 if hi == k else size / 2 + 26):.0f}px;top:{y - 36:.0f}px;font-size:{58 if n < 4 else 48}px;color:{acc if hi == k else ink}">{e(items[k].get("label", ""))}</div>')
            if k:
                py = gap * (k - 0.5)
                px = 150 if (k - 1) % 2 == 0 else 330
                svg.append(f'<g id="{p}-a{k}">{arrow(px + (20 if px < x else -20), py + size / 2 + 6, x + (-30 if px < x else 30), y - size / 2 - 6, 28 if px < x else -28, C["m"])}</g>')
            if hi == k:
                svg.append(wobble_circle(x, y, size * .7, size * .66, k + .3, acc, 6))
    elif layout == "cycle":
        n = len(items)
        R, cx, cy, size = 235, BW / 2, 310, 170
        pos = [(cx + R * math.sin(2 * math.pi * k / n), cy - R * math.cos(2 * math.pi * k / n)) for k in range(n)]
        for k, (x, y) in enumerate(pos):
            place(k, x, y, size, acc if hi == k else ink)
            label(k, x, y + (size * .62 + 6 if hi == k else size / 2 + 4), 320, 46, acc if hi == k else None)
            if hi == k:
                svg.append(wobble_circle(x, y, size * .62, size * .6, k + .5, acc, 6))
        for k in range(n):
            a1, a2 = 2 * math.pi * (k + 0.27) / n, 2 * math.pi * (k + 0.73) / n
            x1, y1 = cx + R * math.sin(a1), cy - R * math.cos(a1)
            x2, y2 = cx + R * math.sin(a2), cy - R * math.cos(a2)
            svg.append(f'<g id="{p}-a{k + 1}">{arrow(x1, y1, x2, y2, -34, C["m"])}</g>')

    head = f'<div class="vh dhead" id="{p}-h" style="font-size:{headline_px}px">{e(on)}</div>' if on else ""
    body = (f'<div class="dbox"><svg class="dsvg" width="{BW}" height="{BH}" viewBox="0 0 {BW} {BH}">{"".join(svg)}</svg>'
            f'{"".join(lab)}</div>')

    # ---- timeline (all relative to S = shot start) ----
    if on:
        js.append(f'tl.fromTo("#{p}-h",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:{min(1.0, 0.04 * len(on) + .25):.2f},ease:"none"}},S);')
    for k in range(len(items)):
        tk = t0 + k * step
        if f'id="{p}-a{k}"' in body:  # arrow into item k draws just before it
            js.append(f'tl.to("#{p}-a{k} path",{{strokeDashoffset:0,duration:.35,stagger:.25,ease:"power1.inOut"}},S+{tk - .1:.2f});')
            tk += 0.25
        js.append(f'tl.to("#{p}-i{k} .ds",{{strokeDashoffset:0,duration:{step * .9:.2f},stagger:{step * .9 / 6:.3f},ease:"power1.inOut"}},S+{tk:.2f});')
        js.append(f'tl.fromTo("#{p}-l{k}",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:.45,ease:"none"}},S+{tk + step * .55:.2f});')
        beats.append(tk)
    if layout == "cycle":  # closing arrow back to the start
        n = len(items)
        js.append(f'tl.to("#{p}-a{n} path",{{strokeDashoffset:0,duration:.35,stagger:.25}},S+{t0 + n * step:.2f});')
    tend = t0 + len(items) * step
    if hi is not None:
        js.append(f'tl.to("#{p} .scrib",{{strokeDashoffset:0,duration:.55,ease:"power2.inOut"}},S+{tend + .1:.2f});')
        beats.append(tend + .1)
    if layout == "versus":
        js.append(f'tl.from("#{p}-vs",{{scale:0,rotation:-20,duration:.35,ease:"back.out(2.5)"}},S+{t0 + step:.2f});')
    if layout == "one" and v.get("note"):
        js.append(f'tl.to("#{p} .arr,#{p} .arrh",{{strokeDashoffset:0,duration:.3,stagger:.2}},S+{tend + .5:.2f});')
        js.append(f'tl.fromTo("#{p}-note",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:.6,ease:"none"}},S+{tend + .8:.2f});')
        beats.append(tend + .5)
    return f'<div class="doodle">{head}{body}</div>', js, beats


def css(C):
    return f""".doodle{{position:absolute;left:120px;right:200px;top:430px;bottom:120px;display:flex;flex-direction:column;justify-content:flex-start}}
.dhead{{margin-bottom:10px;line-height:1.08}}
.dbox{{position:relative;width:760px;height:640px}} .dsvg{{position:absolute;left:0;top:0;overflow:visible}}
.dlab{{position:absolute;text-align:center;font-family:{C["body"]};line-height:1.05}}
.dl-side{{text-align:left;white-space:nowrap}}
.dnote{{position:absolute;left:470px;top:-4px;width:300px;font:700 46px {C["head"]};transform:rotate(-6deg);line-height:1.05}}
.dvs{{position:absolute;left:330px;top:215px;width:100px;text-align:center;font:700 84px {C["head"]}}}"""
