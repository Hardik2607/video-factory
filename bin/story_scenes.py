"""Story scene types for build_video.py (true-story videos).

title  — chapter/opening card.  viz: {"kicker": "NEW YORK · 2023", "title": "The lawyer who trusted ChatGPT"}
scene  — illustrated characters acting + optional prop.
  viz: {"place": "Law office",                       # small location chip (optional)
        "cast": [{"who": "lawyer", "pose": "laptop", "face": "smile", "flip": false,
                  "then": {"face": "shocked", "at": 0.6}}],          # 1–2 people; 'then' swaps face at a fraction of the shot
        "prop": {"kind": "chat", "msgs": [{"me": true, "t": "Is Varghese a real case?"}, {"t": "Yes, it is a real case."}]}
             |  {"kind": "doc", "title": "Varghese v. China Southern", "lines": 5, "stamp": "DOES NOT EXIST"}
             |  {"kind": "headline", "text": "Judge fines lawyers $5,000"}}
Cast ids / poses / faces: brand/character/cast/cast.json.  Chat/doc/headline text must be documented fact or a direct quote.
"""
import html
import json
import os
import re
import subprocess
from pathlib import Path

VF = Path(__file__).resolve().parent.parent
CAST = VF / "brand/character/cast"
TOOLS = VF / "brand/character/presenter/tools"
NODE = Path.home() / ".hermes/tools/node-26.12.1-linux-x64/bin"
CHROME = next((p for p in sorted((Path.home() / ".cache/hyperframes/chrome").glob("**/chrome-headless-shell")) if p.is_file() and os.access(p, os.X_OK)), None)
e = html.escape
SVG = {}


def _members(shots):
    out = []
    for s in shots:
        if s.get("type") != "scene":
            continue
        for m in (s.get("viz") or {}).get("cast", [])[:2]:
            out.append((m["who"], m.get("pose", "stand"), m.get("face", "neutral")))
            if m.get("then"):
                out.append((m["who"], m.get("pose", "stand"), m["then"]["face"]))
    return sorted(set(out))


def _tighten(paths):
    """Set each SVG's viewBox to its drawn bounds (+pad) so busts fill their box."""
    if not paths or not CHROME:
        return
    page = CAST / "cache/_measure.html"
    body = "".join(f'<div data-f="{p.name}">{p.read_text()}</div>' for p in paths)
    page.write_text("<html><body>" + body + """<pre id="o"></pre><script>
const r={};document.querySelectorAll('div[data-f]').forEach(d=>{const s=d.querySelector('svg');s.setAttribute('width','850');s.setAttribute('height','1200');
const b=s.querySelector('g').getBBox();r[d.dataset.f]=[b.x,b.y,b.width,b.height]});document.getElementById('o').textContent=JSON.stringify(r);</script></body></html>""")
    out = subprocess.run([str(CHROME), "--no-sandbox", "--dump-dom", page.as_uri()], capture_output=True, text=True, timeout=120).stdout
    m = re.search(r'<pre id="o">([^<]*)', out)
    page.unlink(missing_ok=True)
    if not m:
        return
    for name, (x, y, w, h) in json.loads(html.unescape(m.group(1))).items():
        p = CAST / "cache" / name
        pad = 12
        svg = re.sub(r'viewBox="[^"]*"', f'viewBox="{x-pad:.0f} {y-pad:.0f} {w+2*pad:.0f} {h+2*pad:.0f}" data-tight="1"', p.read_text(), count=1)
        p.write_text(svg)


def prepare(shots):
    need = _members(shots)
    if not need:
        return
    env = dict(os.environ, PATH=f"{NODE}:{os.environ['PATH']}")
    r = subprocess.run(["node", str(TOOLS / "make_cast.js"), json.dumps(need)], capture_output=True, text=True, env=env, cwd=TOOLS)
    if r.returncode:
        raise SystemExit("cast generation failed: " + r.stderr[-600:])
    _tighten([Path(p) for p in json.loads(r.stdout or "[]")])
    for k in need:
        SVG[k] = (CAST / "cache" / f"{k[0]}-{k[1]}-{k[2]}.svg").read_text()


def _bottom(svg):
    return svg.replace("<svg ", '<svg preserveAspectRatio="xMidYMax meet" ', 1)


def _fit(text, width, mx, mn=40, k=1.9):
    return int(max(mn, min(mx, width * k / max(len(text), 1))))


def scene_html(i, s, C):
    t, v, p = s["type"], s.get("viz") or {}, f"s{i}"
    dur = s["duration"]
    js = []
    if t == "title":
        kick = v.get("kicker", "")
        title = v.get("title") or s.get("onscreen", "")
        h = (f'<div class="ttl"><div class="tk">{e(kick)}</div><div class="tt" style="font-size:{_fit(title, 760, 130, 80, 3.4)}px">{e(title)}</div>'
             f'<div class="tu"></div></div>')
        js += [f'tl.from("#{p} .tk",{{y:-30,opacity:0,duration:.4,ease:"expo.out"}},S);',
               f'tl.from("#{p} .tt",{{y:50,opacity:0,duration:.5,ease:"expo.out"}},S+.2);',
               f'tl.from("#{p} .tu",{{width:0,duration:.6,ease:"power3.inOut"}},S+.5);']
        return h, js
    if t != "scene":
        return None
    cast = v.get("cast", [])[:2]
    prop = v.get("prop")
    parts = []
    if v.get("place"):
        parts.append(f'<div class="place">● {e(v["place"])}</div>')
        js.append(f'tl.from("#{p} .place",{{opacity:0,x:-20,duration:.3}},S+.1);')
    kind = (prop or {}).get("kind")
    side = kind in ("chat", "doc")          # prop left, one big character right
    if side:
        cast = cast[:1]
    top, bottom = (760, 1135) if kind == "headline" else (470, 1135)
    if prop:
        k = prop.get("kind")
        if k == "chat":
            msgs = prop.get("msgs", [])[:4]
            bub = "".join(
                f'<div class="msg {"me" if m.get("me") else "ai"}">{"" if m.get("me") else "<b>AI</b>"}<span>{e(m["t"])}</span></div>' for m in msgs)
            parts.append(f'<div class="prop chat"><div class="ch">AI chatbot</div>{bub}</div>')
            js.append(f'tl.from("#{p} .chat",{{y:-40,opacity:0,duration:.4,ease:"expo.out"}},S);')
            for n in range(len(msgs)):
                js.append(f'tl.from("#{p} .msg:nth-of-type({n+2})",{{scale:.6,opacity:0,transformOrigin:"{"100%" if msgs[n].get("me") else "0%"} 50%",duration:.3,ease:"back.out(2)"}},S+{0.3 + n * max(0.6, (dur - 1.2) / max(len(msgs), 1)):.2f});')
        elif k == "doc":
            lines = "".join(f'<i style="width:{[92, 80, 88, 70, 85, 60][n % 6]}%"></i>' for n in range(int(prop.get("lines", 5))))
            stamp = f'<div class="stamp">{e(prop["stamp"])}</div>' if prop.get("stamp") else ""
            parts.append(f'<div class="prop doc"><div class="dt">{e(prop.get("title", ""))}</div>{lines}{stamp}</div>')
            js.append(f'tl.from("#{p} .doc",{{y:-60,rotation:-3,opacity:0,duration:.45,ease:"back.out(1.6)"}},S);')
            if stamp:
                js.append(f'tl.from("#{p} .stamp",{{scale:3,opacity:0,rotation:-30,duration:.25,ease:"power4.in"}},S+{max(0.8, dur * 0.45):.2f});')
                js.append(f'tl.to("#{p} .doc",{{x:8,duration:.05,yoyo:true,repeat:3}},S+{max(0.8, dur * 0.45) + 0.25:.2f});')
        elif k == "headline":
            txt = prop.get("text", "")
            parts.append(f'<div class="prop news"><div class="nk">{e(prop.get("kicker", "HEADLINE"))}</div><div class="nt" style="font-size:{_fit(txt, 700, 76, 44, 2.0)}px">{e(txt)}</div></div>')
            js.append(f'tl.from("#{p} .news",{{scale:.8,opacity:0,duration:.4,ease:"back.out(1.8)"}},S);')
    n = len(cast)
    for j, m in enumerate(cast):
        key = (m["who"], m.get("pose", "stand"), m.get("face", "neutral"))
        w = 335 if side else 760 // max(n, 1)
        left = 545 if side else 120 + j * w
        flip = "transform:scaleX(-1);" if m.get("flip") else ""
        a = f'<div class="cf a">{_bottom(SVG[key])}</div>'
        b = ""
        if m.get("then"):
            k2 = (key[0], key[1], m["then"]["face"])
            b = f'<div class="cf b" style="display:none">{_bottom(SVG[k2])}</div>'
            at = dur * float(m["then"].get("at", 0.5))
            js.append(f'tl.set("#{p}-m{j} .a",{{display:"none"}},S+{at:.2f});tl.set("#{p}-m{j} .b",{{display:"block"}},S+{at:.2f});')
        parts.append(f'<div class="cm" id="{p}-m{j}" style="left:{left}px;top:{top}px;width:{w}px;height:{bottom-top}px;{flip}">{a}{b}</div>')
        js.append(f'tl.from("#{p}-m{j}",{{x:{-90 if j == 0 else 90},opacity:0,duration:.5,ease:"expo.out"}},S+{0.1 + j * 0.15:.2f});')
        js.append(f'tl.to("#{p}-m{j} .cf",{{y:-6,duration:.9,yoyo:true,repeat:Math.max(0,Math.floor({dur:.2f}/.9)-1),ease:"sine.inOut"}},S+.6);')
    js.append(f'tl.fromTo("#{p} .set",{{scale:1}},{{scale:1.045,duration:{dur:.2f},ease:"none",transformOrigin:"50% 75%"}},S);')
    floor = '<div class="floor"></div>'
    return f'<div class="set">{floor}{"".join(parts)}</div>', js


CSS = """
.ttl{{position:absolute;left:120px;right:200px;top:440px;bottom:140px;display:flex;flex-direction:column;justify-content:center}}
.tk{{font:700 34px {num};color:{g};letter-spacing:.18em}} .tt{{font-weight:700;color:{t};line-height:1.02;margin-top:18px}}
.tu{{height:10px;width:240px;background:{g};border-radius:6px;margin-top:28px}}
.set{{position:absolute;left:0;top:0;width:1080px;height:1250px}}
.floor{{position:absolute;left:90px;right:170px;top:1128px;height:6px;border-radius:4px;background:linear-gradient(90deg,transparent,{line},transparent)}}
.place{{position:absolute;top:418px;left:120px;font:600 28px {body};color:{g}}}
.cm{{position:absolute}} .cf{{position:absolute;inset:0}} .cf svg{{width:100%;height:100%}}
.prop{{position:absolute;left:120px;width:760px;top:470px}} .chat,.doc{{width:410px;top:540px}}
.chat{{background:{panel};border:3px solid {line};border-radius:30px;padding:20px 20px}}
.ch{{font:600 26px {num};color:{m};margin-bottom:14px}}
.msg{{display:flex;gap:12px;align-items:flex-start;margin:12px 0}} .msg span{{font:600 29px {body};line-height:1.25;padding:12px 16px;border-radius:20px;max-width:310px}}
.msg.me{{justify-content:flex-end}} .msg.me span{{background:{g};color:#fff}} .msg.ai span{{background:{track};color:{t}}}
.msg b{{font:700 18px {num};color:{bg};background:{b};border-radius:50%;width:42px;height:42px;display:flex;align-items:center;justify-content:center;flex:none}}
.doc{{background:#f4efe6;border-radius:12px;padding:30px 30px 90px;min-height:380px;box-shadow:0 20px 50px rgba(0,0,0,.5)}}
.dt{{font:700 38px Georgia,serif;line-height:1.15;color:#0a0e14;margin-bottom:20px}} .doc i{{display:block;height:14px;background:#cfc6b6;border-radius:7px;margin:14px 0}}
.stamp{{position:absolute;left:24px;bottom:34px;white-space:nowrap;border:8px solid {r};color:{r};font:800 40px {num};padding:6px 16px;transform:rotate(-10deg);border-radius:10px;background:rgba(244,239,230,.85)}}
.news{{background:#f4efe6;border-radius:12px;padding:26px 34px;border-top:14px solid {r}}} .nk{{font:800 28px {num};color:{r};letter-spacing:.2em}}
.nt{{font-family:Georgia,serif;font-weight:700;color:#0a0e14;line-height:1.1;margin-top:10px}}
"""


def css(C):
    return CSS.format(g=C["g"], t=C["t"], m=C["m"], r=C["r"], b=C["b"], bg=C["bg"], num=C["num"], body=C["body"], panel=C["panel"], line=C["line"], track=C["track"])
