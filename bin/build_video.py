#!/usr/bin/env python3
"""Template builder: jobs/<slug>/script.json (+timings.json, mouth.json) -> jobs/<slug>/project/index.html

Each shot in script.json needs: id, type, vo, onscreen, and (for data scenes) `viz`. Optional: `source`, `face`.
Scene types and their `viz`:
  kinetic  — no viz. Big statement from `onscreen` (". " or " / " splits lines). viz.highlight: ["WORD", ...] optional
  counter  — {"value": 485, "decimals": 0, "unit": "TWh", "label": "DATA CENTRES · 2025", "delta": "+17%"}
  bars     — {"unit": "GW", "items": [{"label": "Texas queue", "value": 230, "hi": true}, {"label": "Texas peak", "value": 85}]}  (2–5 items)
  compare  — same as bars but exactly 2 items, shown as two big numbers + proportional bars + "vs"
  line     — {"unit": "TWh", "points": [[2024, 415], [2025, 485], [2030, 950]], "label": "DATA-CENTRE ELECTRICITY"}
  cards    — {"items": [{"big": "0.3 Wh", "small": "one text query"}, ...]}  (1–3 items)
  outro    — no viz. Takeaway from `onscreen` + "FOLLOW FOR MORE".
  doodle   — self-drawing line-art icons: {"layout": "one|row|flow|versus|cycle", "items": [{"icon": "server", "label": "Data centre"}], "hi": 0, "note": "..."}
             (spec in bin/doodle.py; icon names via `vf.py icons <words>`). Best with "theme": "sketch".
`source`: human-readable chip, e.g. "IEA Energy & AI · 2025" (never a bare domain). Falls back to script.json "source".
`face`: neutral|raised|wow|skeptic|happy — the presenter's expression for that shot (sensible default per type).
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import story_scenes  # noqa: E402  (title/scene types for story videos)
import sound  # noqa: E402  (procedural SFX + music bed)
import doodle  # noqa: E402  (self-drawing line-art scenes)
import themes  # noqa: E402

VF = Path(__file__).resolve().parent.parent
PRES = VF / "brand/character/presenter"
W, H = 1080, 1920
C = themes.get("ledger")  # replaced per video in build() from script.json "theme"
TAIL = 2.0  # seconds of end card after the last word
DEFAULT_FACE = {"doodle": "raised", "title": "raised", "scene": "neutral", "kinetic": "raised", "counter": "wow", "bars": "raised", "compare": "raised", "line": "raised", "cards": "neutral", "outro": "happy"}

e = html.escape


def fmt(v, d=0):
    return f"{v:,.{d}f}"


def headline_size(text, width=760):
    n = max(len(text), 1)
    return int(max(56, min(120, width * 1.8 / n)))


def scene_html(i, s):
    """Return (inner_html, gsap_js) for shot i. Element ids are prefixed s{i}-."""
    t, v, p = s["type"], s.get("viz") or {}, f"s{i}"
    on = s.get("onscreen", "")
    if t in ("title", "scene"):
        return story_scenes.scene_html(i, s, C)
    if t == "doodle":
        h, js_, s["_beats"] = doodle.scene_html(i, s, C, int(min(72, headline_size(on)) * C.get("hscale", 1)))
        return h, js_
    js = []
    if t in ("kinetic", "outro"):
        lines = [x.strip() for x in re.split(r"\s*/\s*|(?<=[.!?])\s+", on) if x.strip()]
        hi = {w.upper() for w in v.get("highlight", [])}
        out = []
        for li, line in enumerate(lines):
            words = "".join(
                f'<span class="w" style="color:{C["g"] if (w.upper().strip(".,!?") in hi or re.search(r"[0-9%×]", w)) else C["t"]}">{e(w)}</span> '
                for w in line.split())
            k, mn = (2.7, 84) if t == "outro" else (2.1, 64)
            out.append(f'<div class="kl" style="font-size:{int(max(mn, min(150, 760 * k / max(len(line), 1))) * C.get("hscale", 1))}px">{words}</div>')
        extra = ""
        js.append(f'tl.from("#{p} .w",{{y:60,opacity:0,duration:.35,stagger:.07,ease:"back.out(2)"}},S);')
        if t == "outro":  # end card: wordmark + pulsing follow, during the silent tail
            ec = max(0.9, s["duration"] - TAIL - 0.2)
            extra = f'<div class="endcard" id="{p}-ec"><div class="ecw">THE AI LEDGER</div><div class="ect">AI, explained in numbers</div><div class="follow" id="{p}-f">FOLLOW FOR MORE →</div></div>'
            js.append(f'tl.from("#{p}-ec",{{y:40,opacity:0,duration:.45,ease:"expo.out"}},S+{ec:.2f});')
            js.append(f'tl.to("#{p}-f",{{scale:1.08,duration:.35,yoyo:true,repeat:3,ease:"sine.inOut"}},S+{ec + 0.5:.2f});')
        return f'<div class="kin">{"".join(out)}{extra}</div>', js
    if t == "counter":
        d = int(v.get("decimals", 0))
        val = float(v["value"])
        delta = f'<div class="delta" id="{p}-d">{e(v["delta"])}</div>' if v.get("delta") else ""
        h = (f'<div class="ctr"><div class="num"><b id="{p}-n">0</b><small>{e(v.get("unit", ""))}</small></div>'
             f'<div class="clab">{e(v.get("label", on))}</div>{delta}</div>')
        js.append(f'(()=>{{const o={{v:0}};tl.to(o,{{v:{val},duration:1.4,ease:"power3.out",onUpdate:()=>{{document.getElementById("{p}-n").textContent=o.v.toLocaleString("en-US",{{minimumFractionDigits:{d},maximumFractionDigits:{d}}})}}}},S+.1);}})();')
        js.append(f'tl.from("#{p} .clab",{{y:40,opacity:0,duration:.4,ease:"expo.out"}},S+.3);')
        if delta:
            js.append(f'tl.from("#{p}-d",{{scale:0,rotation:-15,duration:.4,ease:"back.out(2.5)"}},S+1.3);')
        return h, js
    if t in ("bars", "compare"):
        items = v["items"][:5]
        mx = max(float(x["value"]) for x in items) or 1
        unit = e(v.get("unit", ""))
        rows = []
        for k, it in enumerate(items):
            frac = float(it["value"]) / mx
            col = C["r"] if it.get("hi") and t == "bars" and k else (C["g"] if (it.get("hi") or (t == "compare" and k == 0)) else C["b"])
            dec = 1 if float(it["value"]) % 1 else 0
            if t == "compare":
                rows.append(f'<div class="cmp"><div class="cnum" style="color:{col}">{fmt(float(it["value"]), dec)}<small>{unit}</small></div>'
                            f'<div class="clabel">{e(it["label"])}</div><div class="track"><div class="fill" style="width:{frac*100:.1f}%;background:{col}"></div></div></div>')
                if k == 0:
                    rows.append('<div class="vs">vs</div>')
            else:
                rows.append(f'<div class="row"><div class="rl">{e(it["label"])}</div><div class="track"><div class="fill" style="width:{frac*100:.1f}%;background:{col}"></div></div>'
                            f'<div class="rv" style="color:{col}">{fmt(float(it["value"]), dec)}<small> {unit}</small></div></div>')
        head = f'<div class="vh" style="font-size:{int(min(64, headline_size(on)) * C.get("hscale", 1))}px">{e(on)}</div>'
        js.append(f'tl.from("#{p} .vh",{{y:-30,opacity:0,duration:.4,ease:"expo.out"}},S);')
        js.append(f'tl.from("#{p} .fill",{{width:0,duration:.9,stagger:.25,ease:"power3.out"}},S+.25);')
        js.append(f'tl.from("#{p} .cnum,#{p} .rv,#{p} .vs",{{opacity:0,y:20,duration:.35,stagger:.2}},S+.35);')
        return f'<div class="bars {t}">{head}{"".join(rows)}</div>', js
    if t == "line":
        pts = [(a, float(b)) for a, b in v["points"]]  # x may be a year or a text label
        xl = [str(int(a)) if isinstance(a, (int, float)) and float(a).is_integer() else str(a) for a, _ in pts]
        y1 = max(b for _, b in pts) * 1.15
        GW, GH, PL, PT = 760, 380, 50, 50
        xy = [(130 + k / ((len(pts) - 1) or 1) * (GW - 260), PT + GH - b / y1 * GH) for k, (a, b) in enumerate(pts)]  # equal spacing keeps labels readable
        poly = " ".join(f"{x:.0f},{y:.0f}" for x, y in xy)
        dots = "".join(
            f'<circle class="dot" cx="{x:.0f}" cy="{y:.0f}" r="13" fill="{C["g"] if k == len(xy)-1 else C["b"]}"/>'
            f'<text class="dl" x="{x:.0f}" y="{y-28:.0f}" text-anchor="middle" fill="{C["t"]}" font-size="40" font-weight="700" font-family="{C["numfam"]},monospace">{fmt(pts[k][1], 1 if pts[k][1] % 1 else 0)}</text>'
            f'<text x="{x:.0f}" y="{PT+GH+56}" text-anchor="middle" fill="{C["m"]}" font-size="{32 if len(xl[k]) <= 8 else 28}" font-family="{C["numfam"]},monospace">{e(xl[k])}</text>'
            for k, (x, y) in enumerate(xy))
        L = sum(((xy[k+1][0]-xy[k][0])**2 + (xy[k+1][1]-xy[k][1])**2) ** .5 for k in range(len(xy)-1)) + 10
        head = f'<div class="vh" style="font-size:{int(min(64, headline_size(on)) * C.get("hscale", 1))}px">{e(on)}</div>'
        svg = (f'<svg width="{GW}" height="{GH+PT+80}" viewBox="0 0 {GW} {GH+PT+80}"><line x1="{PL}" y1="{PT+GH}" x2="{GW-PL}" y2="{PT+GH}" stroke="{C["line"]}" stroke-width="4"/>'
               f'<polyline id="{p}-pl" points="{poly}" fill="none" stroke="{C["g"]}" stroke-width="10" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="{L:.0f}" stroke-dashoffset="0"/>{dots}</svg>')
        sub = f'<div class="unit">{e(v.get("label", ""))} · {e(v.get("unit", ""))}</div>'
        js.append(f'tl.from("#{p} .vh",{{y:-30,opacity:0,duration:.4,ease:"expo.out"}},S);')
        js.append(f'tl.from("#{p}-pl",{{attr:{{"stroke-dashoffset":{L:.0f}}},duration:1.3,ease:"power2.inOut"}},S+.2);')
        js.append(f'tl.from("#{p} .dot,#{p} .dl",{{opacity:0,scale:0,transformOrigin:"50% 50%",duration:.3,stagger:.15}},S+.4);')
        return f'<div class="linec">{head}{svg}{sub}</div>', js
    if t == "cards":
        items = v.get("items") or [{"big": on, "small": ""}]
        n = len(items[:3])
        cw = (760 - 24 * (n - 1)) // n
        cards = "".join(
            f'<div class="card" style="width:{cw}px"><div class="cb" style="font-size:{max(44, min(92, int(cw*1.6/max(len(it["big"]),1))))}px">{e(it["big"])}</div><div class="cs">{e(it.get("small", ""))}</div></div>'
            for it in items[:3])
        head = f'<div class="vh" style="font-size:{int(min(64, headline_size(on)) * C.get("hscale", 1))}px">{e(on)}</div>'
        js.append(f'tl.from("#{p} .vh",{{y:-30,opacity:0,duration:.4,ease:"expo.out"}},S);')
        js.append(f'tl.from("#{p} .card",{{y:80,opacity:0,rotation:-4,duration:.5,stagger:.2,ease:"back.out(1.6)"}},S+.25);')
        return f'<div class="cardsw">{head}<div class="cards">{cards}</div></div>', js
    raise SystemExit(f"shot {s.get('id')}: unknown type {t!r} (use kinetic|counter|bars|compare|line|cards|doodle|outro|title|scene)")


def caption_chunks(shots):
    out = []
    for s in shots:
        words = s["vo"].split()
        if not words:
            continue
        groups, cur = [], []
        for w in words:
            cur.append(w)
            if len(cur) >= 4 or w[-1] in ".,?!;:" or len(" ".join(cur)) >= 17:
                groups.append(cur)
                cur = []
        if cur:
            groups.append(cur)
        merged = []
        for g in groups:
            if merged and (len(g) == 1 or len(merged[-1]) == 1) and len(" ".join(merged[-1] + g)) <= 24:
                merged[-1] = merged[-1] + g
            else:
                merged.append(g)
        groups = merged
        speak = s["duration"] - 0.35 if s["duration"] > 0.6 else s["duration"]
        total = sum(sum(len(w) + 2 for w in g) for g in groups)
        t = s["start"]
        for g in groups:
            d = speak * sum(len(w) + 2 for w in g) / total
            out.append((round(t, 3), round(max(d, 0.25), 3), " ".join(g)))
            t += d
    return out


def legacy_captions(shots):
    caps = caption_chunks(shots)
    html_ = "".join(
        f'<div class="clip cap" id="c{k}" data-start="{st:.3f}" data-duration="{d:.3f}" data-track-index="5">'
        + " ".join(f'<span style="color:{C["g"] if re.search(r"[0-9]", w) else C["t"]}">{e(w)}</span>' for w in txt.split())
        + "</div>" for k, (st, d, txt) in enumerate(caps))
    js_ = "".join(f'tl.from("#c{k}",{{scale:.85,opacity:0,duration:.12}},{st:.3f});' for k, (st, d, txt) in enumerate(caps))
    return html_, js_, caps


def word_captions(words, total):
    """Karaoke captions: lines of <=3 words / <=20 chars; the spoken word turns green and pops."""
    lines, cur = [], []
    for w in words:
        if cur and (len(cur) >= 3 or len(" ".join(x[2] for x in cur + [w])) > 20 or w[3] != cur[-1][3]):
            lines.append(cur); cur = []
        cur.append(w)
        if w[2][-1] in ".?!,;:":
            lines.append(cur); cur = []
    if cur:
        lines.append(cur)
    html_, js_, caps = [], [], []
    for k, ln in enumerate(lines):
        st = ln[0][0]
        nxt = lines[k + 1][0][0] if k + 1 < len(lines) else total
        end = min(nxt, ln[-1][1] + 0.6)
        d = max(end - st, 0.3)
        spans = " ".join(f'<span class="cw" id="c{k}w{j}">{e(w[2])}</span>' for j, w in enumerate(ln))
        html_.append(f'<div class="clip cap" id="c{k}" data-start="{st:.3f}" data-duration="{d:.3f}" data-track-index="5">{spans}</div>')
        js_.append(f'tl.from("#c{k}",{{y:14,opacity:0,duration:.1}},{st:.3f});')
        for j, w in enumerate(ln):
            js_.append(f'tl.set("#c{k}w{j}",{{color:"{C["g"]}",scale:1.12}},{w[0]:.3f});')
            js_.append(f'tl.set("#c{k}w{j}",{{color:"{C["t"]}",scale:1}},{max(w[1], w[0] + 0.12):.3f});')
        caps.append((st, d, " ".join(w[2] for w in ln)))
    return "".join(html_), "".join(js_), caps


def scene_sfx(i, s):
    """Place sound effects on each scene's animation beats (times match the GSAP code)."""
    st, dur, t, v = s["start"], s["duration"], s["type"], s.get("viz") or {}
    if i > 0:
        sound.sfx("whoosh", st - 0.12, 0.7)
    if t == "counter":
        for k in range(8):
            sound.sfx("tick", st + 0.15 + k * 0.15, 0.6)
        sound.sfx("ding", st + 1.5, 0.8)
    elif t in ("bars", "compare"):
        for k in range(len(v.get("items", [])[:5])):
            sound.sfx("pop", st + 0.3 + k * 0.25)
    elif t == "cards":
        for k in range(len((v.get("items") or [1])[:3])):
            sound.sfx("pop", st + 0.3 + k * 0.2)
    elif t == "line":
        for k in range(len(v.get("points", []))):
            sound.sfx("pop", st + 0.45 + k * 0.15, 0.8)
    elif t == "kinetic":
        sound.sfx("pop", st + 0.05, 0.5)
    elif t == "outro":
        sound.sfx("ding", st + 0.9, 0.7)
    elif t == "title":
        sound.sfx("thud", st + 0.2, 0.6)
    elif t == "doodle":
        for b in s.get("_beats", []):
            sound.sfx("scribble", st + b, 0.55)
    elif t == "scene":
        prop = v.get("prop") or {}
        if prop.get("kind") == "chat":
            msgs = prop.get("msgs", [])[:4]
            for n in range(len(msgs)):
                sound.sfx("pop", st + 0.3 + n * max(0.6, (dur - 1.2) / max(len(msgs), 1)))
        elif prop.get("kind") == "doc":
            sound.sfx("pop", st + 0.05, 0.6)
            if prop.get("stamp"):
                sound.sfx("thud", st + max(0.8, dur * 0.45) + 0.2)
        elif prop.get("kind") == "headline":
            sound.sfx("pop", st + 0.05)


# hand-drawn wobble: displacement filter whose noise seed changes 8×/s (the "pencil boil" of hand animation)
ROUGH = ('<svg width="0" height="0" style="position:absolute"><filter id="rough" x="-5%" y="-5%" width="110%" height="110%">'
         '<feTurbulence id="roughT" type="fractalNoise" baseFrequency="0.022" numOctaves="2" seed="1"/>'
         '<feDisplacementMap in="SourceGraphic" scale="4.5" xChannelSelector="R" yChannelSelector="G"/></filter></svg>')


def boil_js(total):
    return "".join(f'tl.set("#roughT",{{attr:{{seed:{k % 5 + 1}}}}},{k / 8:.3f});' for k in range(int(total * 8) + 1))


def build(slug):
    job = VF / "jobs" / slug
    script = json.loads((job / "script.json").read_text())
    global C
    C = themes.get(script.get("theme", "ledger"))
    tim = json.loads((job / "timings.json").read_text())
    cues = json.loads((job / "mouth.json").read_text())["cues"]
    total = round(float(tim["total"]) + TAIL, 3)
    tmap = {x["id"]: x for x in tim["shots"]}
    shots = []
    for s in script["shots"]:
        tm = tmap[s["id"]]
        shots.append({**s, "start": float(tm["start"]), "duration": float(tm["duration"]) + (TAIL if s is script["shots"][-1] else 0)})

    if shots and shots[0]["start"] > 0:  # first scene builds during the lead-in silence
        shots[0]["duration"] += shots[0]["start"]
        shots[0]["start"] = 0.0
    proj = job / "project"
    (proj / "assets").mkdir(parents=True, exist_ok=True)
    for f in ("hyperframes.json", "meta.json", "package.json"):
        if not (proj / f).exists():
            shutil.copy(PRES / "demo" / f, proj / f)
    shutil.copy(job / "narration.mp3", proj / "assets/narration.mp3")
    svg = (PRES / "presenter.svg").read_text()
    fontcss = ""
    for fam, fn in C.get("fonts", []):  # theme fonts ship with the project (no network fonts at render time)
        (proj / "assets/fonts").mkdir(parents=True, exist_ok=True)
        shutil.copy(VF / "brand/fonts" / fn, proj / "assets/fonts" / fn)
        fontcss += f"@font-face{{font-family:'{fam}';src:url('assets/fonts/{fn}');font-weight:100 900}}\n"
    story_scenes.prepare(shots)

    clips, js = [], []
    for i, s in enumerate(shots):
        inner, sj = scene_html(i, s)
        scene_sfx(i, s)
        src = s.get("source") or script.get("source") or ""
        chip = f'<div class="chip">{e(src)}</div>' if src else ""
        clips.append(f'<div id="s{i}" class="clip scene" data-start="{s["start"]:.3f}" data-duration="{s["duration"]:.3f}" data-track-index="2">{chip}{inner}</div>')
        js.append(f"S={s['start']:.3f};" + "".join(sj))
        js.append(f'tl.from("#s{i} .chip",{{opacity:0,x:-30,duration:.3}},S);' if chip else "")
        face = s.get("face") or DEFAULT_FACE.get(s["type"], "neutral")
        js.append(f'face("{face}",{s["start"]+0.15:.3f});')
        if face in ("wow", "skeptic") and s["duration"] > 2.5:
            js.append(f'face("neutral",{s["start"]+2.2:.3f});')

    wfile = job / "words.json"
    if wfile.exists():
        cap_html, cap_js, caps = word_captions(json.loads(wfile.read_text()), total)
    else:
        cap_html, cap_js, caps = legacy_captions(shots)

    mouth_js = "".join(
        f'tl.set("#mouths > g",{{display:"none"}},{c["start"]});tl.set("#mouth-{c["value"]}",{{display:"inline"}},{c["start"]});'
        for c in cues if c["start"] < total)
    # blinks every ~3.2 s; restore whatever expression is current via a tracked variable
    blink_js = "".join(f'blink({t:.2f});' for t in [x * 3.2 + 1.7 for x in range(int(total / 3.2))])

    audio_src = "assets/narration.mp3"
    if not script.get("no_sound_design"):
        audio_src = sound.mix(job, proj, total, slug)
    doc = f'''<!doctype html><html lang="en"><head><meta charset="UTF-8"/><meta name="viewport" content="width={W}, height={H}"/>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>
*{{margin:0;padding:0;box-sizing:border-box}} html,body{{width:{W}px;height:{H}px;overflow:hidden;background:{C["bg"]}}}
#root{{position:relative;width:{W}px;height:{H}px;background:{C["bg"]};overflow:hidden;font-family:{C["head"]}}}
#grid{{position:absolute;inset:-90px;{C["grid"]}}}
#mark{{position:absolute;top:300px;left:120px;font:700 28px {C["num"]};letter-spacing:.2em;color:{C["m"]}}}
.scene{{position:absolute;left:0;top:0;width:{W}px;height:1250px}}

.chip{{position:absolute;top:352px;left:120px;font:500 28px {C["num"]};color:{C["m"]};border:2px solid {C["line"]};border-radius:10px;padding:6px 14px;max-width:760px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.kin{{position:absolute;left:120px;right:200px;top:460px;bottom:20px;display:flex;flex-direction:column;justify-content:center;gap:10px}}
.kl{{font-weight:700;line-height:1.05;letter-spacing:1px}} .w{{display:inline-block}}
.endcard{{margin-top:56px}} .ecw{{font:700 40px {C["num"]};letter-spacing:.2em;color:{C["g"]}}} .ect{{font:500 30px {C["body"]};color:{C["m"]};margin:8px 0 26px}}
.follow{{display:inline-block;transform-origin:20% 50%;background:{C["g"]};color:{C["on"]};font:700 40px {C["num"]};padding:14px 26px;border-radius:14px}}

.ctr{{position:absolute;left:120px;right:200px;top:440px;bottom:140px;display:flex;flex-direction:column;justify-content:center;text-align:center}}
.num{{font:700 210px {C["num"]};color:{C["g"]};line-height:1}} .num small{{font-size:76px;color:{C["m"]};margin-left:12px}}
.clab{{font-weight:700;font-size:{int(72 * C.get("hscale", 1))}px;color:{C["t"]};letter-spacing:3px;margin-top:10px}}
.delta{{align-self:center;margin-top:24px;background:{C["r"]};color:{C["on"]};font:700 54px {C["num"]};padding:8px 24px;border-radius:14px}}
.bars,.linec,.cardsw{{position:absolute;left:120px;right:200px;top:440px;bottom:140px;display:flex;flex-direction:column;justify-content:center}}
.vh{{font-weight:700;color:{C["t"]};line-height:1.05;margin-bottom:34px;letter-spacing:1px}}
.row{{display:grid;grid-template-columns:210px 1fr 190px;align-items:center;gap:18px;margin-bottom:40px}}
.rl{{font:600 34px {C["body"]};color:{C["t"]}}} .rv{{font:700 44px {C["num"]};text-align:right}} .rv small{{font-size:28px;color:{C["m"]}}}
.track{{height:58px;background:{C["track"]};border-radius:10px;overflow:hidden}} .fill{{height:100%;border-radius:10px}}
.cmp{{margin-bottom:10px}} .cnum{{font:700 110px {C["num"]};line-height:1}} .cnum small{{font-size:46px;color:{C["m"]};margin-left:8px}}
.clabel{{font:600 36px {C["body"]};color:{C["t"]};margin:6px 0 12px}} .vs{{font:700 40px {C["num"]};color:{C["m"]};margin:6px 0 12px}}
.unit{{font:500 30px {C["num"]};color:{C["m"]};margin-top:6px}}
.cards{{display:flex;gap:24px}} .card{{background:{C["panel"]};border:3px solid {C["line"]};border-radius:26px;padding:34px 22px;min-height:420px;display:flex;flex-direction:column;justify-content:center;text-align:center}}
.cb{{font-family:{C["num"]};font-weight:700;color:{C["g"]};line-height:1.05}} .cs{{font:600 34px {C["body"]};color:{C["t"]};margin-top:16px}}
.cw{{display:inline-block;transform-origin:50% 60%;color:{C["t"]};margin:0 .07em}}
.cap{{position:absolute;left:120px;right:200px;top:1150px;text-align:center;font-weight:700;font-size:62px;line-height:1.1;white-space:nowrap;text-transform:uppercase;letter-spacing:1px;text-shadow:{C["capsh"]}}}
{story_scenes.css(C)}
{doodle.css(C)}
{fontcss}#stage{{position:absolute;left:70px;top:1270px;width:340px;height:340px;background:{C["stage"]};border-radius:50%;overflow:hidden;border:8px solid {C["g"]};box-shadow:0 0 40px {C["glow"]},0 18px 50px rgba(0,0,0,.6)}}
{C["extra"]}
#who{{position:absolute;left:-68px;top:32px;width:391px;height:552px}} #who svg{{width:391px;height:552px}}
</style></head><body>
{ROUGH if C.get("rough") else ""}
<div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="{W}" data-height="{H}">
<div id="grid" class="clip" data-start="0" data-duration="{total}" data-track-index="0"></div>
<div id="mark" class="clip" data-start="0" data-duration="{total}" data-track-index="1">THE AI LEDGER</div>
{"".join(clips)}
<div id="stage" class="clip" data-start="0" data-duration="{total}" data-track-index="3"><div id="who">{svg}</div></div>
{cap_html}
<audio id="vo" src="{audio_src}" data-start="0" data-duration="{total}" data-track-index="6" data-volume="1"></audio>
</div>
<script>
window.__timelines=window.__timelines||{{}};
const tl=gsap.timeline({{paused:true}});let S=0;
const FACES=[];const face=(n,t)=>{{FACES.push([t,n]);tl.set("[id^=face-]",{{display:"none"}},t);tl.set("#face-"+n,{{display:"inline"}},t);}};
const cur=t=>{{let n="neutral";for(const [a,b] of FACES)if(a<=t)n=b;return n;}};
const blink=t=>{{const n=cur(t);if(n==="wow")return;tl.set("[id^=face-]",{{display:"none"}},t);tl.set("#face-blink",{{display:"inline"}},t);tl.set("#face-blink",{{display:"none"}},t+.12);tl.set("#face-"+n,{{display:"inline"}},t+.12);}};
tl.fromTo("#stage",{{scale:0,transformOrigin:"50% 50%"}},{{scale:1,duration:.6,ease:"back.out(1.8)"}},0.1);
tl.fromTo("#who",{{y:120,rotation:-3,transformOrigin:"50% 100%"}},{{y:0,rotation:0,duration:.7,ease:"back.out(1.4)"}},0.15);
tl.to("#who",{{rotation:1.5,y:-6,duration:1.5,ease:"sine.inOut",yoyo:true,repeat:Math.max(0,Math.floor({total}/1.5)-1),transformOrigin:"50% 100%"}},0.9);
{"".join(js)}
{boil_js(total) if C.get("rough") else ""}
{blink_js}
{cap_js}
{mouth_js}
window.__timelines["main"]=tl;tl.seek(0);
</script></body></html>'''
    (proj / "index.html").write_text(doc)
    print(json.dumps({"ok": True, "index": str(proj / "index.html"), "duration": total, "shots": len(shots), "captions": len(caps)}))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: build_video.py <slug>")
    build(sys.argv[1])
