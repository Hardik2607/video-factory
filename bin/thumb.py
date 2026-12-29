#!/usr/bin/env python3
"""The AI Ledger thumbnails (1280x720, sketch style, readable at phone size).

  python3 bin/thumb.py <spec.json> [out_dir]      -> out_dir/thumb-A.png, thumb-B.png, thumb-C.png  (default: spec's folder)

spec.json:
{
  "variants": [
    {"layout": "hook", "words": "6 FAKE CASES", "hi": "FAKE", "mascot": "sly-idle",
     "prop": {"stamp": "FAKE"} | {"icon": "gavel"} | {"doc": ["Varghese v. ...", "Shaboon v. ..."]}, "bg": "paper|yellow|blue"},
    {"layout": "versus", "left": "ChatGPT", "right": "Claude", "words": "WHO LIES MORE?", "hi": "LIES", "mascot": "thinking-chin", "bg": "yellow"}
  ]
}
Rules (YouTube research): 3-4 words max, one highlighted word, one face (Ledger), one big object, high contrast.
Model/brand names are plain text chips — never logos.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

VF = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(VF / "bin"))
import doodle  # noqa: E402

INK, BLUE, RED, PAPER, YEL, GREEN = "#1f1d1a", "#2b59c3", "#d93a2b", "#f6f1e5", "#ffe066", "#2f8f4e"
BG = {"paper": (PAPER, INK, RED), "yellow": (YEL, INK, RED), "blue": (BLUE, "#ffffff", YEL)}
NOISE = ("url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='400' height='400'><filter id='n'><feTurbulence "
         "type='fractalNoise' baseFrequency='.9' numOctaves='2' seed='4'/><feColorMatrix values='0 0 0 0 .35  0 0 0 0 .3  0 0 0 0 .22  0 0 0 .09 0'/>"
         "</filter><rect width='400' height='400' filter='url(%23n)'/></svg>\")")


def mascot(name, x, y, h, col=None):
    f = VF / "brand/mascot/svg" / f"{name}.svg"
    if not f.exists():
        raise SystemExit(f"thumb: no mascot drawing {name!r}; see brand/mascot/svg/")
    inner = re.sub(r"^<svg[^>]*>|</svg>$", "", f.read_text())
    if col:
        inner = inner.replace(BLUE, col)
    k = h / 460
    return f'<g transform="translate({x - 200 * k:.0f},{y - 230 * k:.0f}) scale({k:.4f})">{inner}</g>'


def icon(name, x, y, size, col, sw=1.8):
    return (f'<g transform="translate({x - size / 2:.0f},{y - size / 2:.0f}) scale({size / 24:.4f})" fill="none" stroke="{col}" '
            f'stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">{doodle.shapes(doodle.resolve(name))}</g>')


def words_html(words, hi, ink, mark, left, top, width, size):
    out = []
    for w in words.split():
        if hi and w.strip("?!.,").upper() == hi.upper():
            out.append(f'<span style="background:{mark};color:{"#fff" if mark == RED else INK};padding:0 14px;border-radius:10px;'
                       f'display:inline-block;transform:rotate(-2deg);margin:4px 0">{w}</span>')
        else:
            out.append(w)
    return (f'<div style="position:absolute;left:{left}px;top:{top}px;width:{width}px;font:700 {size}px Kalam,cursive;color:{ink};'
            f'line-height:1.02;text-transform:uppercase;-webkit-text-stroke:2px {ink}">{" ".join(out)}</div>')


def variant_html(v):
    bg, ink, mark = BG[v.get("bg", "paper")]
    body, svg = "", ""
    words = v.get("words", "")
    n = len(words)
    size = 178 if n <= 12 else 140 if n <= 18 else 112
    if v.get("layout", "hook") == "hook":
        body += words_html(words, v.get("hi"), ink, mark, 50, 50, 760, size)
        svg += mascot(v.get("mascot", "neutral-idle"), 1050, 450, 660, "#ffffff" if v.get("bg") == "blue" else None)
        p = v.get("prop") or {}
        if "stamp" in p:
            body += (f'<div style="position:absolute;left:560px;top:450px;font:700 126px Kalam,cursive;color:{RED};border:10px solid {RED};'
                     f'padding:0 24px;border-radius:14px;transform:rotate(-12deg);background:rgba(255,255,255,.55)">{p["stamp"]}</div>')
        if "icon" in p:
            svg += icon(p["icon"], 700, 540, 300, mark if v.get("bg") == "blue" else RED)
        if "doc" in p:
            lines = "".join(f'<div style="border-bottom:3px solid #ccc;padding:6px 0">{x}</div>' for x in p["doc"][:4])
            body += (f'<div style="position:absolute;left:640px;top:360px;width:330px;background:#fffdf6;border:5px solid {INK};border-radius:10px;'
                     f'padding:16px 20px;transform:rotate(-5deg);font:400 28px \'Patrick Hand\',cursive;color:{INK}">{lines}</div>')
    else:  # versus
        chip = (lambda t, x, rot: f'<div style="position:absolute;left:{x}px;top:70px;width:460px;text-align:center;background:#fffdf6;border:7px solid {INK};'
                f'border-radius:24px;padding:14px 0;font:700 84px Kalam,cursive;color:{INK};transform:rotate({rot}deg)">{t}</div>')
        body += chip(v["left"], 60, -3) + chip(v["right"], 760, 3)
        body += f'<div style="position:absolute;left:560px;top:90px;width:160px;text-align:center;font:700 110px Kalam,cursive;color:{mark}">VS</div>'
        body += words_html(words, v.get("hi"), ink, mark, 60, 330, 720, 118)
        svg += mascot(v.get("mascot", "thinking-chin"), 1060, 470, 440, "#ffffff" if v.get("bg") == "blue" else None)
    paper = f"background-color:{bg};" + (f"background-image:{NOISE};" if v.get("bg", "paper") == "paper" else "")
    return f'''<!doctype html><html><head><meta charset="UTF-8"/>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script><style>
@font-face{{font-family:'Kalam';src:url('assets/fonts/Kalam-Bold.ttf')}} @font-face{{font-family:'Patrick Hand';src:url('assets/fonts/PatrickHand-Regular.ttf')}}
*{{margin:0;padding:0;box-sizing:border-box}} html,body{{width:1280px;height:720px;overflow:hidden}}
#root{{position:relative;width:1280px;height:720px;overflow:hidden;{paper}}}
.ds{{stroke-dashoffset:0!important;stroke-dasharray:none!important}}
</style></head><body>
<svg width="0" height="0" style="position:absolute"><filter id="rough"><feTurbulence type="fractalNoise" baseFrequency="0.02" numOctaves="2" seed="3"/><feDisplacementMap in="SourceGraphic" scale="3" xChannelSelector="R" yChannelSelector="G"/></filter></svg>
<div id="root" data-composition-id="main" data-start="0" data-duration="1" data-width="1280" data-height="720">
<div class="clip" data-start="0" data-duration="1" data-track-index="0" style="position:absolute;inset:0;filter:url(#rough)">
<svg width="1280" height="720" style="position:absolute;left:0;top:0">{svg}</svg>{body}
<div style="position:absolute;left:0;right:0;bottom:0;height:16px;background:{mark}"></div></div></div>
<script>window.__timelines={{}};const tl=gsap.timeline({{paused:true}});tl.set({{}},{{}},1);window.__timelines["main"]=tl;</script></body></html>'''


def render(v, out_png, work):
    work.mkdir(parents=True, exist_ok=True)
    (work / "assets/fonts").mkdir(parents=True, exist_ok=True)
    for f in ("Kalam-Bold.ttf", "PatrickHand-Regular.ttf"):
        shutil.copy(VF / "brand/fonts" / f, work / "assets/fonts" / f)
    for f in ("hyperframes.json", "meta.json", "package.json"):
        s = VF / "brand/character/presenter/demo" / f
        if s.exists():
            shutil.copy(s, work / f)
    (work / "index.html").write_text(variant_html(v))
    shot = work / "shot"
    shutil.rmtree(shot, ignore_errors=True)
    subprocess.run([str(VF / "bin/hf"), "snapshot", ".", "--at", "0.5", "--no-end", "-o", "shot"], cwd=work,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300, check=True)
    shutil.copy(next(shot.glob("frame-*.png")), out_png)


def main():
    spec_p = Path(sys.argv[1]).resolve()
    out = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else spec_p.parent
    spec = json.loads(spec_p.read_text())
    res = []
    for i, v in enumerate(spec["variants"][:3]):
        n = len(v.get("words", "").split())
        if n > 5:
            print(f"thumb: variant {i}: {n} words — keep it to 3-4", file=sys.stderr)
        png = out / f"thumb-{'ABC'[i]}.png"
        render(v, png, out / f".thumb-work-{i}")
        shutil.rmtree(out / f".thumb-work-{i}", ignore_errors=True)
        res.append(str(png))
    print(json.dumps({"ok": True, "thumbs": res}))


if __name__ == "__main__":
    main()
