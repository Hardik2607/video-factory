#!/usr/bin/env python3
"""AI Ledger "directed card" template -> finished Short.

usage: python3 bin/ledger_build.py jobs/<id> [--draft] [--snap 1,5,9]

The job folder needs:
  video.json   beats (see brand/LEDGER_TEMPLATE.md for the schema)
  vo.wav       narration (bin/tts_omnivoice.py)
  words.json   [{"w","s","e"}] word timings of vo.wav (seconds from vo start)
  any images the beats reference (paths relative to the job folder)

It writes jobs/<id>/hf/ (HyperFrames project), final.mp4, final_phone.mp4, sheet.jpg.
Direction rules baked in (do not remove): eased motion with anticipation and
follow-through, ONE bright focal glow, ONE slow camera push-in, a sound on every big move.
"""
import json, math, os, re, shutil, subprocess, sys, wave
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HF = "hyperframes@0.10.46"
GSAP = None
for base in [os.path.expanduser("~/.npm/_npx")]:
    for dp, dn, fn in os.walk(base):
        if dp.endswith("gsap@3.15.0/dist") and "gsap.min.js" in fn:
            GSAP = os.path.join(dp, "gsap.min.js"); break
        if GSAP: break
FONTS = {"head": "/usr/share/fonts/TTF/RobotoCondensed-Bold.ttf",
         "mono": "/usr/share/fonts/noto/NotoSansMono-Bold.ttf"}
W, H, FPS = 1080, 1920, 30
LOADHTML = ['']
SR = 48000


def sh(cmd, **kw):
    print("+", cmd if isinstance(cmd, str) else " ".join(cmd), flush=True)
    return subprocess.run(cmd, shell=isinstance(cmd, str), check=True, **kw)


def dur_of(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def esc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ---------------------------------------------------------------- captions
def caption_groups(words, maxw=4):
    groups, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= maxw or re.search(r"[.,!?;:]$", w["w"]):
            groups.append(cur); cur = []
    if cur: groups.append(cur)
    return groups


# ---------------------------------------------------------------- html
def build_html(job, cfg, words, total, lead):
    A = cfg.get("accent", "#37e0a0")
    beats = cfg["beats"]
    seq = cfg.get("seq")
    T = lambda t: round(t + lead, 3)          # vo time -> video time
    ends = [b["t"] for b in beats[1:]] + [total - lead]
    parts, js = [], []

    # card layers
    layers = []
    if seq:
        for i in range(seq["count"]):
            layers.append(f'<img class="L sq" id="sq{i}" src="assets/{seq["dir"]}/{seq["pattern"].format(i)}">')
        for i in range(seq.get("shimmer_count", 0)):
            layers.append(f'<img class="L sh" id="sh{i}" src="assets/{seq["dir"]}/{seq["shimmer"].format(i)}">')
    imgs = {}
    for b in beats:
        c = b.get("card", {})
        if "img" in c and c["img"] not in imgs:
            k = f"im{len(imgs)}"; imgs[c["img"]] = k
            pix = ' style="image-rendering:pixelated"' if c.get("pixelated") else ""
            layers.append(f'<img class="L im" id="{k}" src="assets/{os.path.basename(c["img"])}"{pix}>')

    # --- timeline js
    js.append("const tl=gsap.timeline({paused:true});")
    js.append("const $=s=>document.querySelector(s);")
    js.append("function showSeq(f){const n=%d;const a=Math.max(0,Math.min(n-1,Math.floor(f)));const fr=f-a;"
              "for(let i=0;i<n;i++){const e=document.getElementById('sq'+i);e.style.opacity=i===a?1:(i===a+1?fr:0);}}"
              % (seq["count"] if seq else 0))
    js.append("function showSh(s){const n=%d;const a=Math.floor(s)%%n;for(let i=0;i<n;i++)document.getElementById('sh'+i).style.opacity=i===a?1:0;}"
              % (seq.get("shimmer_count", 1) if seq else 1))
    # camera: one slow push-in for the whole video, with a reason (we lean into the picture)
    js.append(f"tl.fromTo('#stage',{{scale:1,y:0}},{{scale:1.075,y:-18,duration:{total:.3f},ease:'power1.inOut'}},0);")
    # grain
    js.append(f"tl.to('#grain',{{backgroundPosition:'{97*int(total*15)}px {53*int(total*15)}px',duration:{total:.3f},ease:'steps({int(total*15)})'}},0);")
    # card entrance with anticipation
    js.append("tl.fromTo('#cardwrap',{scale:.86,opacity:0,y:60},{scale:1,opacity:1,y:0,duration:.7,ease:'expo.out'},0);")
    js.append("tl.fromTo('#mark',{opacity:0,x:-20},{opacity:1,x:0,duration:.5,ease:'power3.out'},.2);")

    sfx = []          # (time, kind, extra)
    LOADHTML[0] = ""
    for i, b in enumerate(beats):
        lo = b.get("card", {}).get("loading")
        if not lo: continue
        t0, t1 = T(b["t"]), T(ends[i]); bd = t1 - t0
        LOADHTML[0] = ('<div id="load"><svg id="spin" viewBox="0 0 100 100"><circle cx="50" cy="50" r="40" fill="none" stroke="rgba(255,255,255,.12)" stroke-width="7"/>'
                       f'<circle cx="50" cy="50" r="40" fill="none" stroke="{A}" stroke-width="7" stroke-linecap="round" stroke-dasharray="70 200"/></svg>'
                       f'<div class="lt">{esc(lo.get("text","Generating image..."))}</div><div class="lp"><span id="lpn">0</span>%</div><div class="bar lbar"><i></i></div></div>')
        js.append(f"tl.set('#load',{{yPercent:0,opacity:1}},0);")
        js.append(f"tl.fromTo('#spin',{{rotation:0}},{{rotation:{int(bd*1.6)*360},duration:{bd+0.4:.3f},ease:'none'}},0);")
        js.append(f"const lp{i}={{n:0}};tl.to(lp{i},{{n:{lo.get('to',37)},duration:{bd:.3f},ease:'power2.out',onUpdate:()=>{{$('#lpn').textContent=Math.round(lp{i}.n);}}}},{t0+0.3:.3f});")
        js.append(f"tl.fromTo('#load .lbar i',{{scaleX:0}},{{scaleX:{lo.get('to',37)/100:.3f},duration:{bd:.3f},ease:'power2.out'}},{t0+0.3:.3f});")
        # the curtain lifts on the next beat (anticipation dip, then fast exit up)
        js.append(f"tl.to('#load',{{yPercent:4,duration:.18,ease:'power2.out'}},{t1-0.12:.3f});")
        js.append(f"tl.to('#load',{{yPercent:-105,duration:.55,ease:'expo.in'}},{t1+0.06:.3f});")
        sfx.append((t1 + 0.3, "whoosh", 1.3))
    seqf = 0.0
    glow_level = 0.25
    for i, b in enumerate(beats):
        t0, t1 = T(b["t"]), T(ends[i])
        bd = t1 - t0
        # headline: exit old (ends exactly on the beat), enter new with anticipation
        h1, h2 = b.get("head", ["", ""])
        hid = f"h{i}"
        parts.append(f'<div class="head" id="{hid}"><div class="l1">{esc(h1)}</div><div class="l2">{esc(h2)}</div></div>')
        js.append(f"tl.set('#{hid}',{{opacity:1}},{t0});")
        js.append(f"tl.fromTo('#{hid} .l1',{{y:46,opacity:0,scale:.96}},{{y:0,opacity:1,scale:1,duration:.55,ease:'expo.out'}},{t0});")
        js.append(f"tl.fromTo('#{hid} .l2',{{y:46,opacity:0,scale:.96}},{{y:0,opacity:1,scale:1,duration:.6,ease:'expo.out'}},{t0+0.07:.3f});")
        if i < len(beats) - 1:
            js.append(f"tl.to('#{hid}',{{y:-24,opacity:0,filter:'blur(8px)',duration:.22,ease:'power2.in'}},{t1-0.22:.3f});")
        if i > 0:
            sfx.append((t0 - 0.12, "whoosh", 1.0))
        # card mode
        c = b.get("card", {})
        mode = "sh" if c.get("shimmer") else ("im" if "img" in c else "sq")
        for m in ("sh", "sq", "im"):
            js.append(f"tl.to('.{m}grp',{{opacity:{1 if m == mode else 0},duration:.28,ease:'power2.inOut'}},{t0-0.1:.3f});")
        if mode == "im":
            k = imgs[c["img"]]
            js.append(f"tl.set('.L.im',{{opacity:0}},{t0-0.1:.3f});tl.set('#{k}',{{opacity:1}},{t0-0.1:.3f});")
            # anticipation squash -> settle (follow-through) so the swap is a physical beat
            js.append(f"tl.fromTo('#card',{{scale:.94}},{{scale:1,duration:.7,ease:'back.out(1.4)'}},{t0-0.1:.3f});")
            js.append(f"tl.fromTo('#{k}',{{scale:1}},{{scale:{c.get('zoom',1.12)},duration:{bd:.3f},ease:'none'}},{t0-0.1:.3f});")
        if mode == "sh":
            js.append(f"const shp{i}={{s:0}};tl.to(shp{i},{{s:{int(bd*15)},duration:{bd:.3f},ease:'none',onUpdate:()=>showSh(shp{i}.s)}},{t0});")
        if mode == "sq":
            a, z = c["seq"]
            o0, o1 = c.get("over", [b["t"], ends[i]])
            o0, o1 = T(o0), T(o1)
            js.append(f"const sqp{i}={{f:{a}}};tl.fromTo(sqp{i},{{f:{a}}},{{f:{z},duration:{o1-o0:.3f},ease:'{c.get('ease','power1.inOut')}',onUpdate:()=>showSeq(sqp{i}.f)}},{o0:.3f});")
            js.append(f"tl.call(()=>showSeq({a}),null,{t0-0.1:.3f});")
        # glow: the one brightest spot
        g = b.get("glow")
        if g is not None:
            js.append(f"tl.to('#glow',{{opacity:{g},scale:{0.9+0.3*g:.3f},duration:{min(bd,1.6):.3f},ease:'power2.inOut'}},{t0});")
        # chip (pops with follow-through)
        if b.get("chip"):
            cid = f"c{i}"
            parts.append(f'<div class="chip" id="{cid}">{esc(b["chip"])}</div>')
            ct = t0 + 0.3
            js.append(f"tl.fromTo('#{cid}',{{opacity:0,scale:.5,rotation:-6}},{{opacity:1,scale:1,rotation:0,duration:.55,ease:'back.out(2.2)'}},{ct:.3f});")
            js.append(f"tl.to('#{cid}',{{opacity:0,scale:.9,duration:.2,ease:'power2.in'}},{t1-0.25:.3f});")
            sfx.append((ct, "pop", 1.0))
        # typed prompt (silent: no typing sounds on AI Ledger)
        if b.get("typed"):
            ty = b["typed"]; pid = f"p{i}"; txt = ty["text"]
            parts.append(f'<div class="pill" id="{pid}"><span class="lab">{esc(ty.get("label","PROMPT"))}</span><span class="tx"></span><span class="caret"></span></div>')
            js.append(f"tl.fromTo('#{pid}',{{opacity:0,y:40}},{{opacity:1,y:0,duration:.5,ease:'expo.out'}},{t0+0.15:.3f});")
            js.append(f"const tp{i}={{n:0}};const tt{i}={json.dumps(txt)};tl.to(tp{i},{{n:tt{i}.length,duration:{min(1.8,bd*0.6):.3f},ease:'none',"
                      f"onUpdate:()=>{{$('#{pid} .tx').textContent=tt{i}.slice(0,Math.round(tp{i}.n));}}}},{t0+0.35:.3f});")
            js.append(f"tl.to('#{pid} .caret',{{opacity:0,duration:{bd:.3f},ease:'steps({int(bd*2)})',repeat:0}},{t0:.3f});")
            js.append(f"tl.to('#{pid}',{{opacity:0,y:20,duration:.22,ease:'power2.in'}},{t1-0.22:.3f});")
            sfx.append((t0 + 0.15, "pop", 0.6))
        # counter + progress bar, one tick per integer
        if b.get("counter"):
            co = b["counter"]; kid = f"k{i}"
            parts.append(f'<div class="pill ctr" id="{kid}"><span class="lab">{esc(co.get("label","STEP"))}</span>'
                         f'<span class="num">{co["from"]}</span><span class="of">/ {co["of"]}</span>'
                         f'<div class="bar"><i></i></div><div class="note">{esc(co.get("note",""))}</div></div>')
            o0, o1 = T(co.get("over", [b["t"], ends[i]])[0]), T(co.get("over", [b["t"], ends[i]])[1])
            js.append(f"tl.fromTo('#{kid}',{{opacity:0,y:40}},{{opacity:1,y:0,duration:.5,ease:'expo.out'}},{t0+0.1:.3f});")
            js.append(f"const kp{i}={{n:{co['from']}}};tl.to(kp{i},{{n:{co['to']},duration:{o1-o0:.3f},ease:'power1.inOut',"
                      f"onUpdate:()=>{{$('#{kid} .num').textContent=Math.round(kp{i}.n);}}}},{o0:.3f});")
            js.append(f"tl.fromTo('#{kid} .bar i',{{scaleX:{co['from']/co['of']:.3f}}},{{scaleX:{co['to']/co['of']:.3f},duration:{o1-o0:.3f},ease:'power1.inOut'}},{o0:.3f});")
            js.append(f"tl.to('#{kid}',{{opacity:0,y:20,duration:.22,ease:'power2.in'}},{t1-0.22:.3f});")
            # ticks follow the same easing as the number
            n = co["to"] - co["from"]
            for j in range(1, n + 1):
                u = j / n
                # invert power1.inOut
                p = math.sqrt(u / 2) if u < 0.5 else 1 - math.sqrt((1 - u) / 2)
                sfx.append((o0 + p * (o1 - o0), "tick", 0.5))
        # reveal: riser into a bloom of the glow + card flash
        if b.get("reveal"):
            rt = T(b["reveal"])
            js.append(f"tl.fromTo('#flash',{{opacity:0}},{{opacity:.55,duration:.08,ease:'power2.out'}},{rt:.3f});tl.to('#flash',{{opacity:0,duration:.9,ease:'power2.out'}},{rt+0.08:.3f});")
            js.append(f"tl.to('#glow',{{opacity:1,scale:1.35,duration:.5,ease:'expo.out'}},{rt:.3f});tl.to('#glow',{{opacity:.8,scale:1.2,duration:1.2,ease:'power2.inOut'}},{rt+0.5:.3f});")
            js.append(f"tl.fromTo('#card',{{scale:.97}},{{scale:1.02,duration:.6,ease:'expo.out'}},{rt:.3f});tl.to('#card',{{scale:1,duration:.8,ease:'power2.inOut'}},{rt+0.6:.3f});")
            sfx.append((rt - 1.4, "riser", 1.4))
            sfx.append((rt, "impact", 1.0))
    # end card
    et = T(words[-1]["e"]) + 0.25
    parts.append(f'<div id="endc"><div class="w">{esc(cfg.get("end",{}).get("text","THE AI LEDGER"))}</div><div class="s">{esc(cfg.get("end",{}).get("sub","Follow for more"))}</div></div>')
    js.append(f"tl.fromTo('#endc',{{opacity:0,y:30}},{{opacity:1,y:0,duration:.6,ease:'expo.out'}},{et:.3f});")
    js.append(f"tl.to('#caps',{{opacity:0,duration:.25}},{et-0.05:.3f});")
    sfx.append((et, "chime", 1.0))

    # captions: word groups, active word in accent
    capparts = []
    groups = caption_groups(words)
    for gi, g in enumerate(groups):
        spans = "".join(f'<span id="w{gi}_{k}">{esc(w["w"])}</span> ' for k, w in enumerate(g))
        capparts.append(f'<div class="cap" id="g{gi}">{spans}</div>')
        gs = T(g[0]["s"]) - 0.05
        ge = T(g[-1]["e"]) + 0.12
        if gi + 1 < len(groups): ge = min(ge, T(groups[gi + 1][0]["s"]) - 0.08)
        js.append(f"tl.fromTo('#g{gi}',{{opacity:0,y:14}},{{opacity:1,y:0,duration:.16,ease:'power2.out'}},{gs:.3f});")
        js.append(f"tl.to('#g{gi}',{{opacity:0,duration:.06}},{ge:.3f});")
        for k, w in enumerate(g):
            js.append(f"tl.to('#w{gi}_{k}',{{color:'{A}',scale:1.08,duration:.08}},{T(w['s']):.3f});")
            js.append(f"tl.to('#w{gi}_{k}',{{color:'#ffffff',scale:1,duration:.12}},{T(w['e']):.3f});")
    js.append(f"tl.set({{}},{{}},{total:.3f});")
    js.append("window.__timelines=window.__timelines||{};window.__timelines['main']=tl;")
    if seq:
        js.append("showSeq(0);showSh(0);")

    css = f"""
@font-face{{font-family:'H';src:url('assets/head.ttf')}}
@font-face{{font-family:'M';src:url('assets/mono.ttf')}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{W}px;height:{H}px;overflow:hidden;background:#0a0e14}}
#root{{position:relative;width:{W}px;height:{H}px;overflow:hidden;font-family:'H',sans-serif;color:#e8edf2;
 background:radial-gradient(1200px 900px at 50% 38%,#17222e 0%,#0d131b 55%,#080b10 100%)}}
#stage{{position:absolute;inset:0;transform-origin:50% 45%}}
#glow{{position:absolute;left:50%;top:880px;width:1300px;height:1300px;margin:-650px 0 0 -650px;border-radius:50%;
 background:radial-gradient(circle,rgba(255,165,70,.85) 0%,rgba(255,120,40,.30) 38%,rgba(255,110,40,0) 68%);opacity:.25}}
#cardwrap{{position:absolute;left:{(W-840)//2}px;top:470px;width:840px;height:840px}}
#card{{position:absolute;inset:0;border-radius:36px;overflow:hidden;background:#000;
 box-shadow:0 40px 120px rgba(0,0,0,.65),0 0 0 2px rgba(255,255,255,.10)}}
.L{{position:absolute;inset:0;width:100%;height:100%;opacity:0;object-fit:cover}}
.grp{{position:absolute;inset:0}}
#flash{{position:absolute;inset:0;background:#fff;opacity:0;mix-blend-mode:screen}}
#mark{{position:absolute;left:90px;top:150px;font-family:'M';font-size:30px;letter-spacing:4px;color:#8b98a5}}
#mark b{{color:{A}}}
.head{{position:absolute;left:90px;right:90px;top:230px;text-align:center;opacity:0;text-transform:uppercase;line-height:1.02}}
.head .l1{{font-size:88px;color:#fff}} .head .l2{{font-size:88px;color:{A}}}
.chip{{position:absolute;right:70px;top:430px;padding:14px 30px;border-radius:40px;background:#0a0e14;border:3px solid {A};
 color:{A};font-family:'M';font-size:36px;opacity:0;box-shadow:0 10px 40px rgba(0,0,0,.6)}}
.pill{{position:absolute;left:120px;right:120px;top:1255px;padding:22px 34px;border-radius:30px;background:rgba(10,14,20,.92);
 border:2px solid rgba(255,255,255,.14);font-size:46px;opacity:0;box-shadow:0 20px 60px rgba(0,0,0,.6)}}
.pill .lab{{font-family:'M';font-size:28px;color:{A};letter-spacing:3px;margin-right:22px;vertical-align:middle}}
.pill .caret{{display:inline-block;width:5px;height:46px;background:{A};vertical-align:middle;margin-left:6px}}
.ctr{{text-align:center}} .ctr .num{{font-family:'M';font-size:64px;color:#fff;vertical-align:middle}}
.ctr .of{{font-family:'M';font-size:40px;color:#8b98a5;margin-left:12px;vertical-align:middle}}
.bar{{height:10px;border-radius:5px;background:rgba(255,255,255,.12);margin:16px 10px 10px;overflow:hidden}}
.bar i{{display:block;height:100%;background:{A};transform-origin:0 50%}}
.note{{font-family:'M';font-size:24px;color:#8b98a5;letter-spacing:1px}}
#caps{{position:absolute;left:80px;right:80px;top:1480px;height:200px}}
.cap{{position:absolute;inset:0;text-align:center;font-size:66px;line-height:1.1;opacity:0;color:#fff;
 text-shadow:0 4px 18px rgba(0,0,0,.9)}}
.cap span{{display:inline-block}}
#endc{{position:absolute;left:0;right:0;top:1490px;text-align:center;opacity:0}}
#endc .w{{font-family:'M';font-size:50px;letter-spacing:8px;color:#fff}} #endc .w::first-letter{{color:{A}}}
#endc .s{{font-size:38px;color:#8b98a5;margin-top:10px}}
#load{{position:absolute;inset:0;z-index:4;background:linear-gradient(#141b24,#0d1219);display:flex;flex-direction:column;align-items:center;justify-content:center}}
#spin{{width:170px;height:170px}}
#load .lt{{font-size:52px;color:#e8edf2;margin-top:44px}}
#load .lp{{font-family:'M';font-size:40px;color:#8b98a5;margin-top:14px}}
#load .lbar{{width:520px;margin-top:26px}}
#vig{{position:absolute;inset:0;pointer-events:none;background:radial-gradient(ellipse at 50% 45%,rgba(0,0,0,0) 55%,rgba(0,0,0,.55) 100%)}}
#grain{{position:absolute;inset:0;pointer-events:none;opacity:.07;background:url('assets/grain.png');mix-blend-mode:overlay}}
"""
    loadhtml = LOADHTML[0]
    grp = lambda cls: "".join(l for l in layers if f'L {cls}' in l)
    html = f"""<!doctype html>
<html lang="en" data-resolution="portrait"><head><meta charset="UTF-8"><meta name="viewport" content="width={W}, height={H}">
<script src="assets/gsap.min.js"></script><style>{css}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{total:.3f}" data-width="{W}" data-height="{H}" data-fps="{FPS}">
 <div id="stage" class="clip" data-start="0" data-duration="{total:.3f}">
  <div id="glow"></div>
  <div id="mark">THE <b>AI</b> LEDGER</div>
  <div id="cardwrap"><div id="card">
   <div class="grp shgrp">{grp('sh')}</div><div class="grp sqgrp" style="opacity:0">{grp('sq')}</div><div class="grp imgrp" style="opacity:0">{grp('im')}</div>
   {loadhtml}<div id="flash"></div></div></div>
  {''.join(parts)}
 </div>
 <div id="caps" class="clip" data-start="0" data-duration="{total:.3f}">{''.join(capparts)}</div>
 <div id="vig" class="clip" data-start="0" data-duration="{total:.3f}"></div>
 <div id="grain" class="clip" data-start="0" data-duration="{total:.3f}"></div>
</div>
<script>{chr(10).join(js)}</script></body></html>"""
    return html, sfx


# ---------------------------------------------------------------- sound design (synthesised, no licence issues)
def synth_sfx(events, total, path):
    n = int(total * SR) + SR
    out = np.zeros(n, np.float32)
    rng = np.random.default_rng(7)
    t = lambda d: np.arange(int(d * SR)) / SR

    def add(at, sig, gain):
        i = int(max(0, at) * SR); j = min(n, i + len(sig))
        out[i:j] += sig[: j - i] * gain

    def lp(x, a):  # one-pole low-pass, a in (0,1]
        y = np.empty_like(x); acc = 0.0
        for k in range(len(x)):
            acc += a * (x[k] - acc); y[k] = acc
        return y

    # bed: soft low drone (two detuned sines + slow swell)
    tt = np.arange(n) / SR
    bed = (np.sin(2 * np.pi * 55 * tt) + 0.6 * np.sin(2 * np.pi * 82.6 * tt) + 0.3 * np.sin(2 * np.pi * 110.3 * tt))
    bed *= (0.55 + 0.45 * np.sin(2 * np.pi * tt / 9.0) ** 2) * np.minimum(1, tt / 1.5) * np.minimum(1, np.maximum(0, (total + 0.6 - tt) / 1.2))
    out += bed.astype(np.float32) * 0.022
    for at, kind, g in events:
        if kind == "whoosh":
            d = t(0.45); env = np.sin(np.pi * np.clip(d / 0.45, 0, 1)) ** 2
            sig = lp(lp(rng.normal(0, 1, len(d)).astype(np.float32), 0.03), 0.05) * env * 9.0
            add(at - 0.2, sig, 0.07 * g)
        elif kind == "pop":
            d = t(0.12); f = 900 - 500 * d / 0.12
            sig = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-d * 40)
            add(at, sig, 0.16 * g)
        elif kind == "tick":
            d = t(0.03); sig = np.sin(2 * np.pi * 2400 * d) * np.exp(-d * 220)
            add(at, sig, 0.06 * g)
        elif kind == "riser":
            dur = g; d = t(dur); f = 200 + 1400 * (d / dur) ** 2
            tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25
            nz = lp(lp(rng.normal(0, 1, len(d)).astype(np.float32), 0.04), 0.06) * 3.0
            sig = (tone + nz * 0.5) * (d / dur) ** 2.2
            add(at, sig, 0.14)
        elif kind == "impact":
            d = t(2.2)
            boom = np.sin(2 * np.pi * (48 + 30 * np.exp(-d * 8)) * d) * np.exp(-d * 2.6)
            shim = sum(np.sin(2 * np.pi * fq * d) for fq in (1318.5, 1975.5, 2637)) * np.exp(-d * 1.8) * 0.12
            add(at, boom * 0.55 + shim, 0.5 * g)
        elif kind == "scatter":   # granular sparkle: many tiny soft grains over g seconds
            dur = g; gr = rng.uniform(0, dur, 140); gr.sort()
            for k, gt in enumerate(gr):
                d = t(0.03); fq = 1800 + 2600 * rng.random()
                add(at + gt, np.sin(2 * np.pi * fq * d) * np.exp(-d * 160) * (1 - gt / dur) ** 0.7, 0.05)
            d = t(dur); add(at, lp(lp(rng.normal(0, 1, len(d)).astype(np.float32), 0.02), 0.03) * 6 * np.exp(-d * 2.2), 0.05)
        elif kind == "blip":      # soft data bleep
            d = t(0.18); add(at, np.sin(2 * np.pi * (660 * g) * d) * np.exp(-d * 22), 0.10)
        elif kind == "swell":     # gentle resolve pad over g seconds
            dur = g; d = t(dur + 1.5)
            env = np.minimum(1, d / dur) ** 2 * np.exp(-np.maximum(0, d - dur) * 2.0)
            sig = sum(a * np.sin(2 * np.pi * fq * d) for fq, a in ((220, .5), (329.6, .35), (440, .25), (659.3, .12))) * env
            add(at, sig, 0.10)
        elif kind == "chime":
            d = t(1.6)
            sig = sum(a * np.sin(2 * np.pi * fq * d) for fq, a in ((880, .5), (1318.5, .35), (1760, .2))) * np.exp(-d * 2.5)
            add(at, sig, 0.15 * g)
    out = np.clip(out, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((out * 32767).astype("<i2").tobytes())


# ---------------------------------------------------------------- main
def main():
    job = os.path.abspath(sys.argv[1]); draft = "--draft" in sys.argv
    snap = None
    if "--snap" in sys.argv: snap = sys.argv[sys.argv.index("--snap") + 1]
    cfg = json.load(open(os.path.join(job, "video.json")))
    words = json.load(open(os.path.join(job, cfg.get("words", "words.json"))))
    vo = os.path.join(job, cfg.get("vo", "vo.wav"))
    lead, tail = cfg.get("lead", 0.35), cfg.get("tail", 1.8)
    total = round(lead + dur_of(vo) + tail, 3)
    proj = os.path.join(job, "hf"); ad = os.path.join(proj, "assets")
    if os.path.isdir(proj): shutil.rmtree(proj)
    os.makedirs(ad)
    shutil.copy(GSAP, os.path.join(ad, "gsap.min.js"))
    shutil.copy(FONTS["head"], os.path.join(ad, "head.ttf")); shutil.copy(FONTS["mono"], os.path.join(ad, "mono.ttf"))
    g = (np.random.default_rng(3).normal(128, 60, (256, 256))).clip(0, 255).astype(np.uint8)
    from PIL import Image
    Image.fromarray(g).save(os.path.join(ad, "grain.png"))
    if cfg.get("seq"): shutil.copytree(os.path.join(job, cfg["seq"]["dir"]), os.path.join(ad, cfg["seq"]["dir"]))
    for b in cfg["beats"]:
        c = b.get("card", {})
        if "img" in c: shutil.copy(os.path.join(job, c["img"]), os.path.join(ad, os.path.basename(c["img"])))
    html, sfx = build_html(job, cfg, words, total, lead)
    open(os.path.join(proj, "index.html"), "w").write(html)
    json.dump({"id": os.path.basename(job), "name": os.path.basename(job)}, open(os.path.join(proj, "meta.json"), "w"))
    json.dump({"paths": {"assets": "assets"}}, open(os.path.join(proj, "hyperframes.json"), "w"))
    json.dump({"name": os.path.basename(job), "private": True, "type": "module"}, open(os.path.join(proj, "package.json"), "w"))
    os.chdir(proj)
    subprocess.run(f"npx --yes {HF} check", shell=True)
    if snap:
        sh(f"npx --yes {HF} snapshot --at {snap}"); return
    sh(f"npx --yes {HF} render -o {job}/silent.mp4 -q {'draft' if draft else 'delivery'} -w 4")
    synth_sfx(sfx, total, os.path.join(job, "sfx.wav"))
    # mix: vo (delayed by lead) + sfx, loudness -14 LUFS, true peak -1.5
    d = int(lead * 1000)
    # vo_flow voices are already finished (warm EQ, room tone): denoise/gate would chop word endings again
    vo_fx = "" if os.path.exists(os.path.join(job, "vo_flow.json")) or "flow" in os.path.basename(vo) else \
        "highpass=f=70,afftdn=nr=18:nf=-38:tn=1,lowpass=f=11500,agate=threshold=0.012:ratio=3:attack=5:release=120,"
    sh(["ffmpeg", "-v", "error", "-y", "-i", f"{job}/silent.mp4", "-i", vo, "-i", f"{job}/sfx.wav", "-filter_complex",
        f"[1]aresample=48000,{vo_fx}adelay={d}|{d},apad[v];[2]aresample=48000[s];[v][s]amix=inputs=2:duration=shortest:normalize=0,"
        "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]",
        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-shortest", f"{job}/final.mp4"])
    sh(["ffmpeg", "-v", "error", "-y", "-i", f"{job}/final.mp4", "-c:v", "libx264", "-crf", "23", "-maxrate", "2200k", "-bufsize", "4400k", "-preset", "slow",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", f"{job}/final_phone.mp4"])
    sh(["ffmpeg", "-v", "error", "-y", "-i", f"{job}/final_phone.mp4", "-vf", f"fps=12/{total},scale=270:480,tile=6x2",
        "-frames:v", "1", f"{job}/sheet.jpg"])
    print("DONE", job, "total", total)


if __name__ == "__main__":
    main()
