"""AI Ledger v3 kit: the approved VID-002 pilot look as reusable parts (19 Dec 2026).

An episode script (jobs/<slug>/build.py) does:
    import ledger_kit as K
    e = K.Ep(__file__)                       # loads words.json + vo.wav (vo_flow output, already finished)
    e.hero("hero.jpg")                       # full-bleed photo at frame 0 (and again at the end: loop)
    F0 = e.f_image("hero.jpg"); F1 = e.f_cloud(); F2 = e.f_points(...)
    e.particles([F0, F1, F2], [(t0, t1, 0, 1), (t2, t3, 1, 2)], show=(a, b))
    e.heads([(0, "Line one", "green line"), ...]); e.chip(...); e.panel(...)
    e.end_loop(t)                            # card expands back to full-bleed hero
    e.build(drop=t_payoff, build_t=t_mid)    # render, sfx, music, mix, phone file, contact sheet
Rules kept from the pilot: one slow camera push, one focal glow rising to the payoff, a sound on every
big move, 3-word captions with the active word in green, last frame == first frame (seamless loop).
"""
import base64, json, os, shutil, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ledger_build as LB

A = "#37e0a0"
CX, CY, CS = 120, 470, 840
FULL = dict(left=0, top=0, width=1080, height=1920, borderRadius=0)
CARD = dict(left=CX, top=CY, width=CS, height=CS, borderRadius=36)
NX, NY = 90, 160
N = NX * NY
VOICE = "aresample=48000"   # vo.wav from bin/vo_flow.py is final: no denoise / gate / EQ here


def g(d): return "{" + ",".join(f"{k}:{v}" for k, v in d.items()) + "}"


def cover(path, w, h):
    im = Image.open(path).convert("RGB"); sw, sh = im.size; s = max(w / sw, h / sh)
    im = im.resize((round(sw * s), round(sh * s)), Image.LANCZOS); l, t = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((l, t, l + w, t + h))


class Ep:
    def __init__(self, build_file, lead=0.25, tail=1.1, cap_words=3, accent=A):
        self.J = os.path.abspath(os.path.dirname(build_file)); self.slug = os.path.basename(self.J)
        self.words = json.load(open(f"{self.J}/words.json"))
        self.lead, self.A = lead, accent
        self.total = round(lead + LB.dur_of(f"{self.J}/vo.wav") + tail, 3)
        self.js, self.parts, self.sfx, self.css, self.assets = [], [], [], "", []
        self.cards, self.cap_words = [], cap_words
        self.rng = np.random.default_rng(7)
        self.perm = self.rng.permutation(N)   # fixed: point k of every f_points list is always the same particle

    # ---------- timing
    def W(self, word, n=0, end=False):
        q = word.strip(".,?!;:").lower(); hits = [x for x in self.words if x["w"].strip(".,?!;:").lower() == q]
        if len(hits) <= n: raise KeyError(f"word {word!r} #{n} not in words.json")
        return round(hits[n]["e" if end else "s"] + self.lead, 3)

    def P(self, s): self.js.append(s)

    def asset(self, src, name=None):
        name = name or os.path.basename(src); self.assets.append((src if os.path.isabs(src) else f"{self.J}/{src}", name)); return f"assets/{name}"

    # ---------- generic tweens
    def T(self, sel, frm, to, t, dur=.5, ease="expo.out"):
        to = dict(to, duration=dur, ease=f"'{ease}'")
        self.P(f"tl.fromTo('{sel}',{g(frm)},{{...{g(to)},immediateRender:false}},{t:.3f});" if frm is not None else f"tl.to('{sel}',{g(to)},{t:.3f});")

    def show(self, sel, t, dy=40, dur=.5, sound=None, gain=1.0):
        self.P(f"tl.fromTo('{sel}',{{opacity:0,y:{dy}}},{{opacity:1,y:0,duration:{dur},ease:'expo.out',immediateRender:false}},{t:.3f});")
        if sound: self.sfx.append((t, sound, gain))

    def pop(self, sel, t, sound="pop", gain=1.0):
        self.P(f"tl.fromTo('{sel}',{{opacity:0,scale:.5,rotation:-6}},{{opacity:1,scale:1,rotation:0,duration:.55,ease:'back.out(2.2)',immediateRender:false}},{t:.3f});")
        if sound: self.sfx.append((t, sound, gain))

    def hide(self, sel, t, dur=.25, dy=0):
        self.P(f"tl.to('{sel}',{{opacity:0,y:{dy},duration:{dur},ease:'power2.in'}},{t:.3f});")

    def html(self, s): self.parts.append(s)

    # ---------- hero card (the pilot's full-bleed photo <-> card)
    def card_layers(self, files):
        """Images that can appear inside the card. Returns ids in order."""
        ids = []
        for f in files:
            i = len(self.cards); self.cards.append(self.asset(f, f"card{i}{os.path.splitext(f)[1]}")); ids.append(f"#ci{i}")
        return ids

    def hero(self, file, push_until):
        self.hero_id = self.card_layers([file])[0]
        self.P(f"tl.set('#cardwrap',{g(FULL)},0);tl.set('#card',{{borderRadius:0}},0);tl.set('{self.hero_id}',{{opacity:1}},0);")
        self.P(f"tl.fromTo('#card',{{scale:1}},{{scale:1.06,duration:{push_until:.3f},ease:'power1.inOut'}},0);")

    def card_geom(self, t, geom=None, dur=0, ease="power3.inOut"):
        geom = geom or CARD; r = geom["borderRadius"]
        if dur == 0:
            self.P(f"tl.set('#cardwrap',{g(geom)},{t:.3f});tl.set('#card',{{scale:1,borderRadius:{r}}},{t:.3f});")
        else:
            self.P(f"tl.to('#cardwrap',{{...{g(geom)},duration:{dur},ease:'{ease}'}},{t:.3f});tl.to('#card',{{borderRadius:{r},duration:{dur}}},{t:.3f});")

    def card_show(self, t, dur=.35): self.P(f"tl.to('#cardwrap',{{opacity:1,duration:{dur}}},{t:.3f});")

    def card_hide(self, t, dur=.3): self.P(f"tl.to('#cardwrap',{{opacity:0,duration:{dur},ease:'power2.in'}},{t:.3f});")

    def card_img(self, sel, t, dur=.4):
        """crossfade the card to layer sel"""
        self.P(f"tl.to('#card .L',{{opacity:0,duration:{dur}}},{t:.3f});tl.to('{sel}',{{opacity:1,duration:{dur}}},{t:.3f});")

    def card_reveal(self, sel, t):
        """payoff: card flies up into place with the riser + impact"""
        self.P(f"tl.set('#card .L',{{opacity:0}},{t - 0.25:.3f});tl.set('{sel}',{{opacity:1}},{t - 0.25:.3f});tl.set('#cardwrap',{{opacity:1}},{t - 0.25:.3f});")
        self.P(f"tl.fromTo('#card',{{opacity:0,scale:.35,y:330}},{{opacity:1,scale:1,y:0,duration:.8,ease:'expo.out',immediateRender:false}},{t:.3f});")
        self.sfx += [(t - 1.1, "riser", 1.1), (t, "impact", 0.8)]
        self.P(f"tl.to('#glow',{{opacity:1,scale:1.25,duration:.5,ease:'expo.out'}},{t:.3f});")

    def end_loop(self, t):
        """card expands back to the full-bleed hero = frame 1, glow fades: seamless replay"""
        self.P(f"tl.to('#card .L',{{opacity:0,duration:.5}},{t:.3f});tl.to('{self.hero_id}',{{opacity:1,duration:.5}},{t:.3f});tl.set('#cardwrap',{{opacity:1}},{t:.3f});")
        self.P(f"tl.to('#cardwrap',{{...{g(FULL)},duration:1.1,ease:'power3.inOut'}},{t + 0.2:.3f});tl.to('#card',{{borderRadius:0,scale:1,y:0,opacity:1,duration:1.1}},{t + 0.2:.3f});")
        self.P(f"tl.to('#glow',{{opacity:0,duration:.8}},{t + 0.2:.3f});")
        self.sfx.append((t + 0.2, "swell", 1.4)); self.t_end = t

    # ---------- particle formations (positions in 1080x1920 px)
    def _blank(self):
        return dict(x=self.rng.uniform(0, 1080, N), y=self.rng.uniform(0, 1920, N), s=np.full(N, 4.0),
                    r=np.full(N, 120.0), g=np.full(N, 130.0), b=np.full(N, 140.0), a=np.zeros(N))

    def f_image(self, file, rect=(0, 0, 1080, 1920)):
        """every particle is one tile of the picture (the pilot's dissolve start)"""
        L, Tp, Wd, Ht = rect; im = np.asarray(cover(f"{self.J}/{file}", NX, NY)).reshape(-1, 3).astype(float)
        col, row = np.arange(N) % NX, np.arange(N) // NX
        return dict(x=L + col * Wd / NX, y=Tp + row * Ht / NY, s=np.full(N, max(Wd / NX, Ht / NY)) + 0.6,
                    r=im[:, 0], g=im[:, 1], b=im[:, 2], a=np.ones(N))

    def f_cloud(self, cx=540, cy=900, R=520, accent_frac=0.07, spin=0.55):
        """3D noise cloud that slowly turns (the pilot's 'pure noise')"""
        u = self.rng.normal(size=(N, 3)); u /= np.linalg.norm(u, axis=1, keepdims=True)
        rr = np.cbrt(self.rng.uniform(size=N)) * R; P3 = u * rr[:, None]
        gv = 90 + self.rng.uniform(0, 120, N); f = self._blank()
        f.update(x=P3[:, 0], y=P3[:, 1] * 1.25, z=P3[:, 2], cx=cx, cy=cy, spin=spin, s=np.full(N, 4.0),
                 r=gv + self.rng.uniform(-20, 20, N), g=gv + self.rng.uniform(-20, 20, N), b=gv + self.rng.uniform(-20, 20, N), a=np.full(N, .85))
        m = self.rng.uniform(size=N) < accent_frac; f["r"][m], f["g"][m], f["b"][m] = 55, 224, 160
        return f

    def f_points(self, pts, rest="hide", base=None):
        """pts: list of (x, y, size, (r,g,b), alpha). Spare particles: 'hide' (fade where they are) or 'dust' (faint drift)."""
        f = base or self._blank(); k = min(len(pts), N); idx = self.perm
        use, spare = idx[:k], idx[k:]
        P = np.array([(p[0], p[1], p[2], *p[3], p[4]) for p in pts[:k]], float)
        for j, key in enumerate("xysrgba"): f[key][use] = P[:, j]
        if rest == "dust": f["a"][spare] = 0.12; f["s"][spare] = 2.5
        else: f["a"][spare] = 0
        return f

    # shape helpers returning point lists
    @staticmethod
    def grid(x, y, w, h, cols, rows, size, color, alpha=1.0, jitter=0.0, rng=None):
        out = []
        for i in range(rows):
            for j in range(cols):
                px, py = x + (j + .5) * w / cols, y + (i + .5) * h / rows
                if jitter and rng is not None: px += rng.normal(0, jitter); py += rng.normal(0, jitter)
                out.append((px, py, size, color, alpha))
        return out

    @staticmethod
    def box(x, y, w, h, step, size, color, alpha=1.0, fill=False):
        out = []
        if fill:
            for yy in np.arange(y, y + h, step):
                for xx in np.arange(x, x + w, step): out.append((xx, yy, size, color, alpha))
            return out
        for xx in np.arange(x, x + w + 1e-6, step): out += [(xx, y, size, color, alpha), (xx, y + h, size, color, alpha)]
        for yy in np.arange(y + step, y + h, step): out += [(x, yy, size, color, alpha), (x + w, yy, size, color, alpha)]
        return out

    def text_pts(self, text, cx, cy, height, color, step=6, size=5, alpha=1.0, font="head"):
        fnt = ImageFont.truetype(LB.FONTS[font], int(height)); bb = fnt.getbbox(text)
        im = Image.new("L", (bb[2] - bb[0] + 4, bb[3] - bb[1] + 4)); ImageDraw.Draw(im).text((2 - bb[0], 2 - bb[1]), text, font=fnt, fill=255)
        m = np.asarray(im); ys, xs = np.nonzero(m[::step, ::step] > 128)
        ox, oy = cx - im.width / 2, cy - im.height / 2
        return [(ox + x * step, oy + y * step, size, color, alpha) for x, y in zip(xs, ys)]

    def particles(self, forms, keys, show, fade_out=.35):
        """forms: formations; keys: (t0, t1, from, to[, stagger]) transitions; show: (t_on, t_off) canvas visibility"""
        enc = []
        for f in forms:
            d = {k: base64.b64encode(np.round(np.asarray(f[k], float) * (100 if k == "a" else 10)).astype(np.int16).tobytes()).decode()
                 for k in "xysrgba"}
            if "z" in f:
                d["z"] = base64.b64encode(np.round(np.asarray(f["z"]) * 10).astype(np.int16).tobytes()).decode()
                d.update(cx=f["cx"], cy=f["cy"], spin=f["spin"])
            enc.append(d)
        K_ = [[k[0], k[1], k[2], k[3], k[4] if len(k) > 4 else .35] for k in keys]
        t_on, t_off = show
        self.P(f"const PF={json.dumps(enc, separators=(',', ':'))};const PK={json.dumps(K_)};const PON={t_on:.3f},POFF={t_off:.3f},PFO={fade_out};")
        self.P("""
const dec=s=>{const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);return new Int16Array(u.buffer);};
const FS=PF.map(f=>{const o={};for(const k of ['x','y','s','r','g','b','a'])o[k]=dec(f[k]);if(f.z){o.z=dec(f.z);o.cx=f.cx;o.cy=f.cy;o.spin=f.spin;}return o;});
const NP=FS[0].x.length,DL=new Float32Array(NP);(function(){let a=99;for(let i=0;i<NP;i++){a=(a*1103515245+12345)%2147483648;DL[i]=a/2147483648;}})();
const cv=document.getElementById('pc'),cx=cv.getContext('2d');
const cl=x=>Math.max(0,Math.min(1,x)),io=x=>x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2;
function pos(f,i,u,o){if(f.z){const ang=f.spin*Math.max(0,u-PON),ca=Math.cos(ang),sa=Math.sin(ang);const X=f.x[i]/10,Z=f.z[i]/10;
 const x3=X*ca+Z*sa,z3=-X*sa+Z*ca,pz=1400/(1400+z3);o[0]=f.cx+x3*pz;o[1]=f.cy+(f.y[i]/10)*pz;o[2]=f.s[i]/10*pz;o[3]=Math.min(1,f.a[i]/100*(0.55+0.45*pz));}
 else{o[0]=f.x[i]/10;o[1]=f.y[i]/10;o[2]=f.s[i]/10;o[3]=f.a[i]/100;}}
const PS={u:0},pa=[0,0,0,0],pb=[0,0,0,0];
function draw(){const u=PS.u;const vis=u>=PON-0.02&&u<=POFF+PFO;cv.style.opacity=vis?(u>POFF?cl(1-(u-POFF)/PFO):1):0;if(!vis)return;
 let k=null,fa=PK.length?PK[0][2]:0,fb=fa,t0=0,t1=1;for(const q of PK){if(u>=q[0]){k=q;}}
 if(k){fa=k[2];fb=k[3];t0=k[0];t1=k[1];}const st=k?k[4]:0;
 cx.clearRect(0,0,1080,1920);const A=FS[fa],B=FS[fb];
 for(let i=0;i<NP;i++){let p=k?cl(((u-t0)/(t1-t0)-DL[i]*st)/(1-st)):0;p=io(p);
  pos(A,i,u,pa);if(p>0){pos(B,i,u,pb);}else{pb[0]=pa[0];pb[1]=pa[1];pb[2]=pa[2];pb[3]=pa[3];}
  const al=pa[3]+(pb[3]-pa[3])*p;if(al<0.01)continue;
  const x=pa[0]+(pb[0]-pa[0])*p,y=pa[1]+(pb[1]-pa[1])*p,s=pa[2]+(pb[2]-pa[2])*p;
  const r=(A.r[i]+(B.r[i]-A.r[i])*p)/10,gg=(A.g[i]+(B.g[i]-A.g[i])*p)/10,bb=(A.b[i]+(B.b[i]-A.b[i])*p)/10;
  cx.globalAlpha=al;cx.fillStyle='rgb('+(r|0)+','+(gg|0)+','+(bb|0)+')';cx.fillRect(x-s/2,y-s/2,s,s);}
 cx.globalAlpha=1;}
""")
        self.P(f"tl.fromTo(PS,{{u:{t_on - 0.05:.3f}}},{{u:{t_off + fade_out + 0.05:.3f},duration:{t_off + fade_out + 0.1 - t_on:.3f},ease:'none',onUpdate:draw}},{t_on - 0.05:.3f});")
        self.has_particles = True

    # ---------- standard pieces
    def heads(self, items):
        for i, (t0, h1, h2) in enumerate(items):
            t1 = items[i + 1][0] if i + 1 < len(items) else self.total
            self.html(f'<div class="head" id="h{i}"><div class="l1">{LB.esc(h1)}</div><div class="l2">{LB.esc(h2)}</div></div>')
            self.P(f"tl.set('#h{i}',{{opacity:1}},{t0:.3f});")
            if i == 0: self.P("tl.set('#h0 .l1,#h0 .l2',{y:0,opacity:1},0);")
            else:
                self.P(f"tl.fromTo('#h{i} .l1',{{y:40,opacity:0}},{{y:0,opacity:1,duration:.5,ease:'expo.out'}},{t0:.3f});")
                self.P(f"tl.fromTo('#h{i} .l2',{{y:40,opacity:0}},{{y:0,opacity:1,duration:.55,ease:'expo.out'}},{t0 + 0.06:.3f});")
            if i + 1 < len(items): self.P(f"tl.to('#h{i}',{{opacity:0,y:-20,duration:.18,ease:'power2.in'}},{t1 - 0.18:.3f});")
            else: self.P(f"tl.to('#h{i}',{{opacity:0,duration:.35}},{self.total - 0.45:.3f});")

    def chip(self, cid, text, t_in, t_out, top=430, right=70, left=None):
        pos = f"left:{left}px" if left is not None else f"right:{right}px"
        self.html(f'<div class="chip" id="{cid}" style="top:{top}px;{pos}">{LB.esc(text)}</div>')
        self.pop(f"#{cid}", t_in); self.hide(f"#{cid}", t_out, .2)

    def note(self, nid, html, t_in, t_out, top=1270):
        """the pilot's info panel under the visual (e.g. 'SD 1.x example ... illustrative')"""
        self.html(f'<div class="note" id="{nid}" style="top:{top}px">{html}</div>')
        self.P(f"tl.fromTo('#{nid}',{{opacity:0,y:20}},{{opacity:1,y:0,duration:.5,ease:'expo.out',immediateRender:false}},{t_in:.3f});")
        self.hide(f"#{nid}", t_out)

    def glow(self, t_rise):
        self.P(f"tl.fromTo('#glow',{{opacity:0,scale:.9}},{{opacity:.45,scale:1,duration:2,ease:'power2.inOut',immediateRender:false}},{t_rise:.3f});")

    def _captions(self):
        caps = []; lead = self.lead
        groups = LB.caption_groups([dict(x) for x in self.words], self.cap_words)
        for gi, gp in enumerate(groups):
            caps.append(f'<div class="cap" id="cg{gi}">' + " ".join(f'<span id="cw{gi}_{k}">{LB.esc(x["w"])}</span>' for k, x in enumerate(gp)) + "</div>")
            gs, ge = gp[0]["s"] + lead - 0.05, gp[-1]["e"] + lead + 0.1
            if gi + 1 < len(groups): ge = min(ge, groups[gi + 1][0]["s"] + lead - 0.06)
            self.P(f"tl.fromTo('#cg{gi}',{{opacity:0,y:10}},{{opacity:1,y:0,duration:.12,ease:'power2.out'}},{max(0, gs):.3f});tl.to('#cg{gi}',{{opacity:0,duration:.01}},{ge:.3f});")
            for k, x in enumerate(gp):
                self.P(f"tl.to('#cw{gi}_{k}',{{color:'{self.A}',duration:.06}},{x['s'] + lead:.3f});tl.to('#cw{gi}_{k}',{{color:'#ffffff',duration:.1}},{x['e'] + lead:.3f});")
        return "".join(caps)

    # ---------- build
    def build(self, drop, build_t, out=None, snap=None):
        J, total, A_ = self.J, self.total, self.A
        out = out or f"{self.slug.upper().replace('-', '_')}"
        self.P(f"tl.fromTo('#stage',{{scale:1}},{{scale:1.05,duration:{total:.3f},ease:'power1.inOut'}},0);")
        nfr = int(total * 15)
        self.P(f"tl.to('#grain',{{backgroundPosition:'{97 * nfr}px {53 * nfr}px',duration:{total:.3f},ease:'steps({nfr})'}},0);")
        caps = self._captions()
        self.P(f"tl.set({{}},{{}},{total:.3f});window.__timelines={{main:tl}};")
        card_layers = "".join(f'<img class="L" id="ci{i}" src="{src}">' for i, src in enumerate(self.cards))
        css = BASE_CSS.replace("@A", A_) + self.css
        html = f"""<!doctype html><html lang="en" data-resolution="portrait"><head><meta charset="UTF-8"><meta name="viewport" content="width=1080, height=1920">
<script src="assets/gsap.min.js"></script><style>{css}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{total:.3f}" data-width="1080" data-height="1920" data-fps="30">
 <div id="stage" class="clip" data-start="0" data-duration="{total:.3f}">
  <div id="glow"></div>
  <div id="cardwrap"><div id="card">{card_layers}</div></div>
  <canvas id="pc" width="1080" height="1920"></canvas>
  <div id="topfade"></div><div id="mark">THE <b>AI</b> LEDGER</div>
  {''.join(self.parts)}
 </div>
 <div id="caps" class="clip" data-start="0" data-duration="{total:.3f}">{caps}</div>
 <div id="vig" class="clip" data-start="0" data-duration="{total:.3f}"></div>
 <div id="grain" class="clip" data-start="0" data-duration="{total:.3f}"></div>
</div><script>const tl=gsap.timeline({{paused:true}});const $=s=>document.querySelector(s);
{chr(10).join(self.js)}
{'draw();' if getattr(self, 'has_particles', False) else ''}</script></body></html>"""
        proj = f"{J}/hf"; ad = f"{proj}/assets"
        if os.path.isdir(proj): shutil.rmtree(proj)
        os.makedirs(ad)
        for src, name in self.assets: shutil.copy(src, f"{ad}/{name}")
        shutil.copy(LB.GSAP, f"{ad}/gsap.min.js"); shutil.copy(LB.FONTS["head"], f"{ad}/head.ttf"); shutil.copy(LB.FONTS["mono"], f"{ad}/mono.ttf")
        Image.fromarray(np.random.default_rng(3).normal(128, 60, (256, 256)).clip(0, 255).astype(np.uint8)).save(f"{ad}/grain.png")
        open(f"{proj}/index.html", "w").write(html)
        json.dump({"id": self.slug, "name": self.slug}, open(f"{proj}/meta.json", "w"))
        json.dump({"paths": {"assets": "assets"}}, open(f"{proj}/hyperframes.json", "w"))
        json.dump({"name": self.slug, "private": True, "type": "module"}, open(f"{proj}/package.json", "w"))
        os.chdir(proj)
        if snap:
            LB.sh(f"npx --yes {LB.HF} snapshot --at {snap}"); return
        subprocess.run(f"npx --yes {LB.HF} check", shell=True)
        LB.sh(f"npx --yes {LB.HF} render -o {J}/silent.mp4 -q delivery -w 4")
        LB.synth_sfx(self.sfx, total, f"{J}/sfx.wav")
        LB.sh(["python3", os.path.join(os.path.dirname(LB.__file__), "music_bed.py"), f"{J}/music.wav", "--dur", f"{total:.3f}",
               "--drop", f"{drop:.3f}", "--build", f"{build_t:.3f}"])
        d = int(self.lead * 1000)
        LB.sh(["ffmpeg", "-v", "error", "-y", "-i", f"{J}/silent.mp4", "-i", f"{J}/vo.wav", "-i", f"{J}/sfx.wav", "-i", f"{J}/music.wav", "-filter_complex",
               f"[1]{VOICE},adelay={d}|{d},apad,asplit=2[v][vsc];"
               "[3]aresample=48000,volume=0.30[m];[m][vsc]sidechaincompress=threshold=0.02:ratio=6:attack=15:release=350[md];"
               "[2]aresample=48000[s];[v][s][md]amix=inputs=3:duration=first:normalize=0,atrim=0:" + f"{total:.3f}" + ",loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]",
               "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-shortest", f"{J}/{out}.mp4"])
        LB.sh(["ffmpeg", "-v", "error", "-y", "-i", f"{J}/{out}.mp4", "-c:v", "libx264", "-crf", "23", "-maxrate", "1900k", "-bufsize", "3800k",
               "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", f"{J}/{out}_phone.mp4"])
        LB.sh(["ffmpeg", "-v", "error", "-y", "-i", f"{J}/{out}_phone.mp4", "-vf", f"fps={12 / total:.5f},scale=270:-1,tile=6x2", "-frames:v", "1", f"{J}/sheet.jpg"])
        print("DONE", out, "total", total)


BASE_CSS = """
@font-face{font-family:'H';src:url('assets/head.ttf')} @font-face{font-family:'M';src:url('assets/mono.ttf')}
*{margin:0;padding:0;box-sizing:border-box} html,body{width:1080px;height:1920px;overflow:hidden;background:#0a0e14}
#root{position:relative;width:1080px;height:1920px;overflow:hidden;font-family:'H',sans-serif;color:#e8edf2;
 background:radial-gradient(1200px 900px at 50% 40%,#17222e 0%,#0d131b 55%,#080b10 100%)}
#stage{position:absolute;inset:0;transform-origin:50% 45%}
#glow{position:absolute;left:-110px;top:240px;width:1300px;height:1300px;border-radius:50%;opacity:0;
 background:radial-gradient(circle,rgba(255,165,70,.8) 0%,rgba(255,120,40,.28) 38%,rgba(255,110,40,0) 68%)}
#cardwrap{position:absolute;perspective:1600px}
#card{position:absolute;inset:0;overflow:hidden;background:#000;box-shadow:0 40px 120px rgba(0,0,0,.65)}
.L{position:absolute;inset:0;width:100%;height:100%;opacity:0;object-fit:cover}
#pc{position:absolute;left:0;top:0;width:1080px;height:1920px;opacity:0}
#topfade{position:absolute;left:0;right:0;top:0;height:640px;background:linear-gradient(rgba(5,8,12,.78),rgba(5,8,12,0))}
#mark{position:absolute;left:90px;top:150px;font-family:'M';font-size:30px;letter-spacing:4px;color:#aab4be} #mark b{color:@A}
.head{position:absolute;left:90px;right:90px;top:230px;text-align:center;opacity:0;text-transform:uppercase;line-height:1.02;
 text-shadow:0 6px 30px rgba(0,0,0,.6)} .head .l1{font-size:90px;color:#fff} .head .l2{font-size:90px;color:@A}
.chip{position:absolute;padding:14px 30px;border-radius:40px;background:#0a0e14;border:3px solid @A;color:@A;font-family:'M';font-size:36px;opacity:0;white-space:nowrap}
.note{position:absolute;left:90px;right:90px;text-align:center;font-size:40px;color:#e8edf2;opacity:0;
 background:rgba(10,14,20,.9);padding:18px;border-radius:24px;border:2px solid rgba(55,224,160,.4)} .note b{color:@A} .note i{font-family:'M';font-size:26px;color:#aab4be;font-style:normal}
.pill{position:absolute;left:100px;right:100px;top:1255px;padding:20px 30px;border-radius:30px;background:rgba(10,14,20,.94);
 border:2px solid rgba(255,255,255,.14);font-size:40px;opacity:0;white-space:nowrap}
.pill .lab{font-family:'M';font-size:28px;color:@A;letter-spacing:3px;margin-right:22px}
.lab2{position:absolute;font-family:'M';font-size:34px;letter-spacing:3px;color:#c4ccd4;opacity:0;text-align:center;white-space:nowrap}
.big{position:absolute;font-family:'H';color:#fff;opacity:0;text-align:center;white-space:nowrap;text-shadow:0 6px 30px rgba(0,0,0,.6)}
.mono{font-family:'M'}
#caps{position:absolute;left:60px;right:60px;top:1470px;height:140px}
.cap{position:absolute;left:50%;top:0;transform:translateX(-50%);white-space:nowrap;font-size:64px;opacity:0;color:#fff;
 background:rgba(5,8,12,.72);padding:10px 30px;border-radius:22px}
#vig{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 45%,rgba(0,0,0,0) 55%,rgba(0,0,0,.5) 100%)}
#grain{position:absolute;inset:0;opacity:.06;background:url('assets/grain.png');mix-blend-mode:overlay}
"""
