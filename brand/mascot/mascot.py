"""'Ledger' — The AI Ledger mascot. Original hand-drawn robot (own geometry), sketch style.
Writes one SVG per variant to svg/<expression>-<pose>.svg and a character sheet (sheet/index.html) for HyperFrames snapshot.
Use in videos: inline the SVG; it is built from round-capped strokes, so the draw-on effect (pathLength) works."""
import shutil
from pathlib import Path
HERE = Path(__file__).resolve().parent; VF = HERE.parents[1]
BLUE, INK, RED, GREEN, YEL, PAPER = "#2b59c3", "#1f1d1a", "#d93a2b", "#2f8f4e", "#fff3b0", "#f6f1e5"
SW = 11

def P(d, col=BLUE, w=SW, fill="none", extra=""):
    return f'<path d="{d}" fill="{fill}" stroke="{col}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" pathLength="1" {extra}/>'
def C(x, y, r, col=BLUE, fill=None):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill or "none"}" stroke="{col}" stroke-width="{SW}"/>'

# body geometry (viewBox 400x460): head 110..290 x 70..210, slightly wobbly hand-drawn rectangle
HEAD = P("M118 86 Q114 72 130 70 L272 68 Q290 70 288 88 L290 192 Q290 210 272 210 L128 212 Q110 210 112 192 Z")
ANT = P("M200 68 L200 36") + C(200, 26, 10, BLUE, BLUE)
EARS = P("M112 128 L98 128 L98 156 L112 156") + P("M288 126 L302 126 L302 154 L288 154")
BODY = P("M156 226 Q150 226 152 236 L154 330 Q156 340 166 340 L236 338 Q248 338 248 328 L246 236 Q246 226 236 226 Z") + P("M200 212 L200 226")
CHEST = P("M182 262 L218 262", BLUE, 8) + P("M182 286 L208 286", BLUE, 8)
LEGS = P("M178 340 L174 396 L156 398") + P("M222 340 L226 396 L244 398")
EYES = {
    "neutral": C(162, 136, 9, BLUE, BLUE) + C(238, 136, 9, BLUE, BLUE),
    "happy": P("M148 140 Q162 124 176 140") + P("M224 140 Q238 124 252 140"),
    "confused": C(162, 136, 9, BLUE, BLUE) + C(238, 132, 13, BLUE) + P("M144 110 L180 116", BLUE, 8) + P("M222 106 L256 98", BLUE, 8),
    "shocked": C(162, 134, 16, BLUE) + C(238, 134, 16, BLUE) + C(162, 134, 4, BLUE, BLUE) + C(238, 134, 4, BLUE, BLUE),
    "thinking": C(168, 130, 9, BLUE, BLUE) + C(244, 130, 9, BLUE, BLUE) + P("M150 108 L182 104", BLUE, 8) + P("M226 102 L258 106", BLUE, 8),
    "sly": P("M148 136 L178 136") + C(166, 142, 6, BLUE, BLUE) + P("M222 136 L252 136") + C(240, 142, 6, BLUE, BLUE),
}
MOUTH = {
    "neutral": P("M184 176 L216 176"), "happy": P("M174 170 Q200 196 226 170"), "confused": P("M180 180 Q192 170 204 180 Q214 188 222 176"),
    "shocked": C(200, 180, 12), "thinking": P("M188 178 L214 174"), "sly": P("M176 176 Q206 188 226 168"),
}
ARMS = {
    "idle": P("M152 246 Q126 270 130 304") + P("M248 246 Q274 270 270 304"),
    "wave": P("M152 246 Q126 270 130 304") + P("M248 244 Q286 220 300 176") + P("M292 160 L300 148 M306 166 L322 160 M300 176 L316 182", BLUE, 7),
    "point": P("M152 246 Q126 270 130 304") + P("M248 248 L330 232") + P("M318 222 L334 232 L318 244", BLUE, 9),
    "shrug": P("M152 248 Q120 240 112 214 L100 206") + P("M248 248 Q280 240 288 214 L300 206"),
    "chin": P("M152 246 Q126 270 130 304") + P("M248 246 Q262 236 236 214 Q222 204 214 196"),
    "note": (P("M152 246 Q126 270 130 304") + P("M248 246 Q278 246 292 232")
             + '<g transform="rotate(-6 320 210)"><rect x="276" y="168" width="96" height="88" rx="4" fill="' + YEL + '" stroke="none"/>'
             + P("M292 196 L352 196 M292 214 L344 214 M292 232 L330 232", INK, 6) + '</g>'),
}
EXTRA = {"thinking": P("M300 70 Q312 50 330 60 Q346 40 362 58 Q382 56 378 76 Q384 96 360 96 L306 96 Q290 94 300 70 Z", INK, 6)
                     + '<text x="340" y="86" font-family="Kalam" font-weight="700" font-size="34" fill="' + INK + '" text-anchor="middle">?</text>',
         "shocked": P("M320 60 L330 100 M346 52 L346 96 M370 62 L360 100", RED, 8), "confused": '<text x="330" y="110" font-family="Kalam" font-weight="700" font-size="70" fill="' + RED + '">?</text>'}

def svg(expr, pose):
    inner = HEAD + ANT + EARS + EYES[expr] + MOUTH[expr] + BODY + CHEST + ARMS[pose] + LEGS + EXTRA.get(expr, "")
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 460" width="400" height="460">{inner}</svg>'

VARIANTS = [("neutral", "idle"), ("happy", "wave"), ("neutral", "point"), ("confused", "shrug"),
            ("thinking", "chin"), ("shocked", "idle"), ("happy", "note"), ("sly", "point")]
(HERE / "svg").mkdir(exist_ok=True)
for ex in EYES:
    for po in ARMS:
        (HERE / "svg" / f"{ex}-{po}.svg").write_text(svg(ex, po))

sheet = HERE / "sheet"; (sheet / "assets/fonts").mkdir(parents=True, exist_ok=True)
for f in ("Kalam-Bold.ttf", "PatrickHand-Regular.ttf"): shutil.copy(VF / "brand/fonts" / f, sheet / "assets/fonts" / f)
for f in ("hyperframes.json", "meta.json", "package.json"):
    s = VF / "brand/character/presenter/demo" / f
    if s.exists(): shutil.copy(s, sheet / f)
cells = "".join(f'<div class="cell">{svg(e, p)}<div class="lab">{e} · {p}</div></div>' for e, p in VARIANTS)
(sheet / "index.html").write_text(f'''<!doctype html><html><head><meta charset="UTF-8"/>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script><style>
@font-face{{font-family:'Kalam';src:url('assets/fonts/Kalam-Bold.ttf')}} @font-face{{font-family:'Patrick Hand';src:url('assets/fonts/PatrickHand-Regular.ttf')}}
*{{margin:0;padding:0;box-sizing:border-box}} html,body{{width:1920px;height:1080px;overflow:hidden;background:{PAPER}}}
#root{{position:relative;width:1920px;height:1080px;background:{PAPER}}}
h1{{position:absolute;left:60px;top:28px;font:700 64px Kalam,cursive;color:{INK}}} h1 span{{color:{BLUE}}}
.sub{{position:absolute;left:62px;top:110px;font:400 34px 'Patrick Hand',cursive;color:#7b7366}}
.grid{{position:absolute;left:40px;top:170px;display:grid;grid-template-columns:repeat(4,460px);gap:0 0}}
.cell{{height:450px;display:flex;flex-direction:column;align-items:center}} .cell svg{{width:340px;height:391px;filter:url(#rough)}}
.lab{{font:400 30px 'Patrick Hand',cursive;color:#7b7366;margin-top:4px}}
</style></head><body><svg width="0" height="0" style="position:absolute"><filter id="rough"><feTurbulence type="fractalNoise" baseFrequency="0.02" numOctaves="2" seed="3"/><feDisplacementMap in="SourceGraphic" scale="4" xChannelSelector="R" yChannelSelector="G"/></filter></svg>
<div id="root" data-composition-id="main" data-start="0" data-duration="1" data-width="1920" data-height="1080">
<div class="clip" data-start="0" data-duration="1" data-track-index="0"><h1>Meet <span>Ledger</span> — The AI Ledger mascot</h1>
<div class="sub">6 expressions × 6 poses = 36 drawings in svg/ · every line draws on in video</div><div class="grid">{cells}</div></div></div>
<script>window.__timelines={{}};const tl=gsap.timeline({{paused:true}});tl.set({{}},{{}},1);window.__timelines["main"]=tl;</script></body></html>''')
print(len(list((HERE / "svg").glob("*.svg"))), "svgs")
