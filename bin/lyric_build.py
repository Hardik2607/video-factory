#!/usr/bin/env python3
"""Mood-driven lyric video builder v2 (HyperFrames + three.js). Words live inside the 3D world.

Usage: lyric_build.py JOBDIR [--draft]

JOBDIR must contain:
  song.wav      the song (owned or licensed music only)
  vocals.wav    the isolated vocal stem (Demucs), used to refine word starts
  mood.json     from bin/lyric_mood.py (mood preset, beats, strong beats, energy)
  words.json    Whisper word timings [{w,s,e}, ...]
  lines.json    lyric lines exactly as sung, ["line one", "line two", ...]
Writes JOBDIR/hf (HyperFrames project), JOBDIR/silent.mp4, JOBDIR/lyric.mp4 and JOBDIR/lyric_phone.mp4.

The mood preset decides palette, fonts, word motion and the three.js background:
  euphoric     hot palette, ring tunnel that speeds up with the song's energy, beat pulses, 3D shape bursts, punch-in words
  melancholic  cold palette, falling rain, drifting soft lights, one warm glow, slow dolly, blur-in serif words
(dreamy and dark fall back to the closest of these two until they get their own scene.)
"""
import json, os, re, shutil, subprocess, sys
import numpy as np
import soundfile as sf

VF = os.path.expanduser("~/hermes-workspace/video-factory")
HF = "hyperframes@0.10.46"
NODE = os.path.expanduser("~/.hermes/tools/node-26.12.1-linux-x64/bin")
THREE = f"{VF}/vendor/explainer-video/node_modules/three/build/three.module.min.js"
GSAP = f"{VF}/jobs/vid-038-quantization/hf/assets/gsap.min.js"
FONTS = {"ArchivoBlack": f"{VF}/lemo/crime-citations/fonts/ArchivoBlack.ttf",
         "CormorantItalic": None}

PRESET = {
    "euphoric": dict(calm=False, font="ArchivoBlack", weight="400", upper=True, pieces=["fly", "ring", "drop"], flash=0.28,
                     bg=["#2a0640", "#ff2d6f", "#ffb627"], ink="#ffffff", edge="#ff2d6f", deep="#3b0a45", accent="#ffe14d",
                     ring=["#ff2d6f", "#ffb627", "#ff6bd6", "#7cf6ff"], shapes=["#ff2d6f", "#ffb627", "#7cf6ff", "#ffffff", "#b14dff"]),
    "melancholic": dict(calm=True, font="CormorantItalic", weight="italic 500", upper=False, pieces=["drift", "lantern", "slowring"], flash=0.0,
                        bg=["#05080f", "#0b1426", "#1b2a44"], ink="#e4ecf6", edge="#9fb8d6", deep="#0b1426", accent="#e9b97a", glow="#6f8fb8",
                        rain="#9fb8d6", bokeh=["#6f8fb8", "#9fb8d6", "#e9b97a"]),
}
PRESET["dreamy"] = PRESET["melancholic"]
PRESET["dark"] = PRESET["euphoric"]


def find_font(name):
    for root, _, files in os.walk(VF):
        if "node_modules" in root:
            continue
        for f in files:
            if f == name:
                return os.path.join(root, f)
    raise SystemExit(f"font {name} not found")


def norm(w):
    return re.sub(r"[^a-z']", "", w.lower())


def align(lines, words):
    """Give every lyric word a start/end from Whisper words (greedy in-order match, gaps interpolated)."""
    out, j = [], 0
    for li, line in enumerate(lines):
        toks = line.split()
        row = []
        for t in toks:
            hit = None
            for k in range(j, min(j + 6, len(words))):
                if norm(words[k]["w"]) == norm(t):
                    hit = k
                    break
            if hit is not None:
                row.append(dict(t=t, s=float(words[hit]["s"]), e=float(words[hit]["e"])))
                j = hit + 1
            else:
                row.append(dict(t=t, s=None, e=None))
        known = [i for i, r in enumerate(row) if r["s"] is not None]
        if not known:
            raise SystemExit(f"line {li} not found in words.json: {line}")
        for i, r in enumerate(row):  # interpolate missing words between neighbours
            if r["s"] is None:
                a = max([k for k in known if k < i], default=None)
                b = min([k for k in known if k > i], default=None)
                if a is not None and b is not None:
                    f = (i - a) / (b - a)
                    r["s"] = row[a]["e"] + f * (row[b]["s"] - row[a]["e"])
                elif a is not None:
                    r["s"] = row[a]["e"] + 0.25 * (i - a)
                else:
                    r["s"] = row[b]["s"] - 0.25 * (b - i)
                r["e"] = r["s"] + 0.25
        out.append(row)
    return out


def refine_starts(rows, vocals):
    """Whisper snaps a line's first word early (often to 0.0). Move it to the real vocal onset."""
    y, sr = sf.read(vocals, always_2d=True)
    y = y.mean(axis=1)
    hop = int(sr * 0.01)
    rms = np.sqrt(np.convolve(y ** 2, np.ones(hop) / hop, mode="same"))[::hop]
    thr = 0.12 * rms.max()
    for row in rows:
        w = row[0]
        a, b = int(max(0, w["s"] - 0.3) * 100), int(w["e"] * 100)
        seg = rms[a:b]
        idx = np.argmax(seg > thr) if (seg > thr).any() else 0
        w["s"] = round(max(w["s"], (a + idx) / 100 - 0.04), 2)
        if w["e"] - w["s"] > 0.8:   # first word held too long by Whisper: keep a sane length
            w["e"] = round(w["s"] + 0.6, 2)
    return rows


def camera_path(mood, dur, base, gain):
    """Distance travelled at 10 Hz: speed = base + gain * energy (energy from the song)."""
    env = np.array(mood["energy10hz"] + [mood["energy10hz"][-1]] * 50)[: int(dur * 10) + 2]
    return [round(float(x), 3) for x in np.cumsum((base + gain * env) * 0.1)]


def html(P, rows, mood, dur, font_files):
    """v2: every word lives inside the three.js world (no DOM text). One set piece per lyric line."""
    pieces = P["pieces"]
    lines = []
    for li, row in enumerate(rows):
        ls = row[0]["s"] - 0.45
        nxt = rows[li + 1][0]["s"] - 0.45 if li + 1 < len(rows) else dur
        lines.append(dict(piece=pieces[li % len(pieces)], ls=round(ls, 3), le=round(nxt, 3),
                          words=[dict(t=(w["t"].upper() if P["upper"] else w["t"]), s=round(w["s"], 3), e=round(w["e"], 3),
                                      big=(wi == len(row) - 1 or len(norm(w["t"])) >= 6)) for wi, w in enumerate(row)]))
    lines[0]["ls"] = 0.0
    data = dict(mood=mood["mood"], dur=dur, beats=mood["beats"], strong=mood["strong_beats"], energy=mood["energy10hz"],
                P=P, lines=lines, fonts={k: f"assets/{os.path.basename(v)}" for k, v in font_files.items()})
    bg = P["bg"]
    return f"""<!doctype html><html lang="en" data-resolution="portrait"><head><meta charset="UTF-8">
<meta name="viewport" content="width=1080, height=1920"><script src="assets/gsap.min.js"></script><style>
*{{margin:0;padding:0;box-sizing:border-box}} html,body{{width:1080px;height:1920px;overflow:hidden;background:{bg[0]}}}
#root{{position:relative;width:1080px;height:1920px;overflow:hidden;background:linear-gradient(180deg,{bg[0]} 0%,{bg[1]} 62%,{bg[2]} 100%)}}
#gl{{position:absolute;inset:0;width:1080px;height:1920px}}
#flash{{position:absolute;inset:0;background:#fff;opacity:0;mix-blend-mode:screen}}
#veil{{position:absolute;inset:0;background:{bg[0]};opacity:0}}
</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{dur:.3f}" data-width="1080" data-height="1920" data-fps="30">
<canvas id="gl" width="1080" height="1920"></canvas><div id="flash"></div><div id="veil"></div></div>
<script>window.LYR={json.dumps(data)};
const tl=gsap.timeline({{paused:true}});
{''.join(f"tl.fromTo('#flash',{{opacity:{P['flash']}}},{{opacity:0,duration:.22,ease:'power2.out',immediateRender:false}},{l['ls']:.3f});" for l in lines[1:])}
tl.to('#veil',{{opacity:1,duration:.8}},{dur - 0.8:.3f});
tl.set({{}},{{}},{dur:.3f});window.__timelines={{main:tl}};</script>
<script type="module" src="assets/scene.js"></script>
</body></html>"""


SCENE_JS = r"""
import * as THREE from './three.module.min.js';
const L = window.LYR, P = L.P, W = 1080, H = 1920, CALM = P.calm;
window.__hf = window.__hf || {}; window.__hf.buildReady = window.__hf.buildReady || {};
const canvas = document.getElementById('gl');
const renderer = new THREE.WebGLRenderer({canvas, antialias: true, alpha: true, preserveDrawingBuffer: true});
renderer.setPixelRatio(1); renderer.setSize(W, H, false); renderer.setClearColor(0x000000, 0);
const scene = new THREE.Scene();
scene.fog = CALM ? new THREE.FogExp2(new THREE.Color(P.bg[1]), .045) : new THREE.Fog(new THREE.Color(P.bg[1]), 18, 120);
const cam = new THREE.PerspectiveCamera(60, W / H, 0.1, 500);
scene.add(new THREE.AmbientLight(0xffffff, 1.3)); const sun = new THREE.DirectionalLight(0xffffff, 2); sun.position.set(4, 8, 10); scene.add(sun);

// ---------- helpers ----------
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const smooth = (x) => { x = clamp(x); return x * x * (3 - 2 * x); };
const easeOutBack = (x) => { x = clamp(x); const c = 2.2; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
const easeOut = (x) => 1 - Math.pow(1 - clamp(x), 3);
function rng(seed) { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }
function lerpArr(a, t, hz) { const x = t * hz, i = Math.min(a.length - 2, Math.max(0, Math.floor(x))); const f = clamp(x - i); return a[i] * (1 - f) + a[i + 1] * f; }
function lastBefore(arr, t) { let lo = 0, hi = arr.length - 1, r = -1; while (lo <= hi) { const m = (lo + hi) >> 1; if (arr[m] <= t) { r = m; lo = m + 1; } else hi = m - 1; } return r < 0 ? -99 : arr[r]; }
const pulse = (t, arr, k) => Math.exp(-Math.max(0, t - lastBefore(arr, t)) * k);

// A word = a canvas texture on stacked planes (front face + extrusion layers), so it reads as a solid 3D block.
function wordMesh(text, heightU, big) {
  const fam = P.font, px = 220, pad = 40;
  const c = document.createElement('canvas'), g = c.getContext('2d');
  g.font = `${P.weight} ${px}px '${fam}'`; const w = Math.ceil(g.measureText(text).width) + pad * 2;
  c.width = w; c.height = px + pad * 2; g.font = `${P.weight} ${px}px '${fam}'`;
  g.textBaseline = 'middle'; g.textAlign = 'center'; g.fillStyle = '#fff'; g.fillText(text, w / 2, c.height / 2 + px * .04);
  const tex = new THREE.CanvasTexture(c); tex.anisotropy = 8; tex.colorSpace = THREE.SRGBColorSpace;
  let hU = heightU * (big ? 1.3 : 1), wU = hU * (w / c.height);
  const MAXW = CALM ? 5.6 : 5.4; if (wU > MAXW) { hU *= MAXW / wU; wU = MAXW; }
  const grp = new THREE.Group(), geo = new THREE.PlaneGeometry(wU, hU);
  const layers = CALM ? 0 : 12, depth = hU * .22;
  const mats = [];
  for (let k = layers; k >= 0; k--) {
    const front = k === 0;
    const m = new THREE.MeshBasicMaterial({map: tex, transparent: true, depthWrite: false, side: THREE.DoubleSide,
      color: new THREE.Color(front ? P.ink : (k < 3 ? P.edge : P.deep)), fog: true});
    const pl = new THREE.Mesh(geo, m); pl.position.z = -k * depth / Math.max(1, layers); pl.renderOrder = layers - k; grp.add(pl); mats.push(m);
  }
  if (CALM && window.GLOWTEX) { // soft light behind calm words
    const hm = new THREE.SpriteMaterial({map: window.GLOWTEX, color: new THREE.Color(big ? P.accent : P.glow), transparent: true, opacity: .3, depthWrite: false, blending: THREE.AdditiveBlending});
    const halo = new THREE.Sprite(hm); halo.scale.set(wU * 1.5, hU * 2.2, 1); halo.position.z = -.05; grp.add(halo); mats.push(hm);
  }
  grp.userData = {mats, front: mats[mats.length - (CALM ? 2 : 1)], wU, hU};
  return grp;
}
function setOpacity(grp, o) { for (const m of grp.userData.mats) m.opacity = (m.blending === THREE.AdditiveBlending ? .3 : 1) * o; }

// ---------- ambient world that travels with the camera ----------
const amb = new THREE.Group(); scene.add(amb);
let ambUpdate = () => {};
if (!CALM) {
  const rings = [];
  for (let i = 0; i < 16; i++) {
    const m = new THREE.MeshBasicMaterial({color: P.ring[i % P.ring.length], transparent: true, opacity: .7, blending: THREE.AdditiveBlending, depthWrite: false});
    const r = new THREE.Mesh(new THREE.TorusGeometry(13, .08, 8, 120), m); amb.add(r); rings.push(r);
  }
  const grid = new THREE.GridHelper(300, 60, P.ring[2], P.ring[2]); grid.material.transparent = true; grid.material.opacity = .25; amb.add(grid);
  const geos = [new THREE.IcosahedronGeometry(.6, 0), new THREE.TorusGeometry(.5, .2, 12, 28), new THREE.BoxGeometry(.9, .9, .9), new THREE.OctahedronGeometry(.7, 0), new THREE.SphereGeometry(.55, 20, 14)];
  const smats = P.shapes.map(c => new THREE.MeshStandardMaterial({color: c, roughness: .35}));
  const floaters = []; const r = rng(5);
  for (let i = 0; i < 26; i++) { const m = new THREE.Mesh(geos[i % 5], smats[i % smats.length]); m.userData = {x: (r() - .5) * 26, y: (r() - .5) * 30, z: -r() * 50, sx: r() * 3, sy: r() * 3, ph: r() * 6}; amb.add(m); floaters.push(m); }
  ambUpdate = (t, cp) => {
    const bp = pulse(t, L.beats, 8);
    rings.forEach((rg, i) => { const span = 96; const wz = cp.z - 3 - (((cp.z - 3 - i * 6) % span) + span) % span; rg.position.set(cp.x, cp.y, wz); rg.rotation.z = t * .3 + i;
      const s = 1 + .12 * bp; rg.scale.set(s, s, s); rg.material.opacity = .35 + .5 * bp; });
    grid.position.set(cp.x - (cp.x % 5), cp.y - 7, cp.z - (cp.z % 5));
    floaters.forEach((m) => { const u = m.userData; const wz = cp.z - 5 - (((cp.z - 5 - u.z) % 50) + 50) % 50;
      m.position.set(cp.x + u.x * (Math.abs(u.x) < 5 ? 2.4 : 1), cp.y + u.y + Math.sin(t + u.ph) * .5, wz);
      m.rotation.set(t * u.sx * .3, t * u.sy * .3, 0); const s = 1 + .3 * bp; m.scale.set(s, s, s); });
  };
} else {
  const RN = 1500, r = rng(7);
  const rain = new THREE.InstancedMesh(new THREE.BoxGeometry(.012, .9, .012), new THREE.MeshBasicMaterial({color: P.rain, transparent: true, opacity: .35, depthWrite: false}), RN);
  const drops = []; for (let i = 0; i < RN; i++) drops.push({x: (r() - .5) * 36, y: r() * 30, z: -r() * 40, v: 9 + r() * 6});
  rain.frustumCulled = false; amb.add(rain);
  const tex = (() => { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'); const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(.45, 'rgba(255,255,255,.35)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c); })();
  window.GLOWTEX = tex;
  const bokeh = []; const br = rng(11);
  for (let i = 0; i < 34; i++) { const sp = new THREE.Sprite(new THREE.SpriteMaterial({map: tex, color: P.bokeh[i % 7 === 0 ? 2 : i % 2], transparent: true, opacity: .25, depthWrite: false, blending: THREE.AdditiveBlending}));
    const s = 1.5 + br() * 4.5; sp.scale.set(s, s, 1); bokeh.push({sp, x: (br() - .5) * 28, y: (br() - .4) * 24, z: -4 - br() * 30, ph: br() * 6.28, f: .1 + br() * .25}); amb.add(sp); }
  const dummy = new THREE.Object3D();
  ambUpdate = (t, cp) => {
    const e = lerpArr(L.energy, t, 10);
    for (let i = 0; i < RN; i++) { const d = drops[i]; dummy.position.set(cp.x + d.x, cp.y + 16 - ((d.y + t * d.v) % 30), cp.z + d.z - 2); dummy.rotation.z = .08; dummy.updateMatrix(); rain.setMatrixAt(i, dummy.matrix); }
    rain.instanceMatrix.needsUpdate = true;
    for (const b of bokeh) { b.sp.position.set(cp.x + b.x + Math.sin(t * b.f + b.ph) * 1.2, cp.y + b.y + Math.cos(t * b.f * .8 + b.ph) * .8, cp.z + b.z); b.sp.material.opacity = .12 + .28 * e; }
  };
}

// ---------- set pieces: each lyric line gets its own place in the world and its own camera move ----------
const SPEED = CALM ? 2.2 : 7.5;
function buildLine(line, li) {
  const root = new THREE.Group(); root.position.set(li * 400, 0, 0); scene.add(root);
  const ws = line.words.map((w) => { const m = wordMesh(w.t, CALM ? (line.piece === 'lantern' ? 1.7 : 1.35) : 1.55, w.big); root.add(m); return {w, m}; });
  const N = ws.length, O = root.position;
  const piece = line.piece;
  if (piece === 'fly' || piece === 'drift') {
    // Words stand in the camera's path; the camera reaches each one as it is sung, then flies through it.
    const D = CALM ? 10 : 11, sp = SPEED;
    ws.forEach(({w, m}, i) => { const side = CALM ? [-1.1, .9, -.4, 1.2, -.9][i % 5] : (i % 2 ? 1 : -1) * .55 * (w.big ? .2 : 1);
      m.position.set(side, CALM ? [.9, -.3, .5, -.7, .2][i % 5] : (i % 3 - 1) * .9, -(w.s - line.ls) * sp - D); m.rotation.set(0, -side * .12, side * (CALM ? .02 : .08)); });
    return {root, update(t) {
      const lt = t - line.ls; const cz = -lt * sp;
      ws.forEach(({w, m}, i) => { const a = (t - (w.s - (CALM ? .45 : .18))) / (CALM ? .6 : .22);
        const nx = ws[i + 1] ? ws[i + 1].w.s : 1e9; const gone = 1 - smooth((t - (nx - (CALM ? .1 : -.02))) / (CALM ? .45 : .16));
        const s = CALM ? 1 : easeOutBack(a) ; m.scale.setScalar(Math.max(.001, CALM ? 1 : s));
        const dist = (m.position.z - cz) * -1;  // how far ahead of the camera
        const pass = smooth((dist - (CALM ? 2.5 : 3.5)) / (CALM ? 3 : 2.5));
        setOpacity(m, (CALM ? smooth(a) : clamp(a * 3)) * pass * gone); m.visible = a > 0 && dist > .5 && gone > 0;
        if (CALM) m.position.y += 0; });
      const sway = Math.sin(lt * (CALM ? .4 : 1.1));
      return {pos: new THREE.Vector3(O.x + sway * (CALM ? .4 : 1.0), (CALM ? .3 : .5) + Math.cos(lt * .7) * .25, cz), look: new THREE.Vector3(O.x, 0, cz - 20), roll: sway * (CALM ? .02 : .07)};
    }};
  }
  if (piece === 'ring' || piece === 'slowring') {
    // Words printed around a turning ring; the ring turns each word to the front on its beat.
    const total = ws.reduce((a, {m}) => a + m.userData.wU + .9, 0);
    const R = Math.max(5.5, total / (2 * Math.PI) * 1.25);
    let acc = 0; const ang = ws.map(({m}) => { const a = (acc + m.userData.wU / 2) / R; acc += m.userData.wU + .9; return a; });
    const band = new THREE.Group(); root.add(band);
    ws.forEach(({m}, i) => { root.remove(m); band.add(m); m.position.set(Math.sin(ang[i]) * R, 0, Math.cos(ang[i]) * R); m.rotation.y = ang[i]; });
    if (!CALM) for (let k = -1; k <= 1; k += 2) { const tr = new THREE.Mesh(new THREE.TorusGeometry(R, .05, 6, 160), new THREE.MeshBasicMaterial({color: P.ring[k > 0 ? 1 : 3], transparent: true, opacity: .8, blending: THREE.AdditiveBlending}));
      tr.rotation.x = Math.PI / 2; tr.position.y = k * 1.5; band.add(tr); }
    return {root, update(t) {
      // rotation: hold on each word, swing to the next just before it is sung
      let rot = -ang[0];
      for (let i = 1; i < N; i++) { const ws0 = ws[i].w.s; const sw = CALM ? .6 : .22; rot += -(ang[i] - ang[i - 1]) * smooth((t - (ws0 - sw)) / sw); }
      band.rotation.y = rot + Math.sin(t * .5) * .04;
      ws.forEach(({w, m}, i) => { const a = (t - (w.s - (CALM ? .7 : .25))) / (CALM ? .8 : .25);
        const face = Math.cos(ang[i] + band.rotation.y);   // 1 = facing the camera, <0 = back of the ring
        m.visible = a > 0 && face > .05; setOpacity(m, smooth(a) * smooth((face - .05) / .45));
        const s = CALM ? 1 : 1 + .25 * Math.exp(-Math.max(0, t - w.s) * 7) * (t > w.s ? 1 : 0); m.scale.setScalar(s); });
      const lt = t - line.ls, orb = Math.sin(lt * (CALM ? .25 : .6)) * (CALM ? .15 : .35);
      return {pos: new THREE.Vector3(O.x + Math.sin(orb) * (R + 8.5), .7 + Math.sin(lt * .5) * .4, Math.cos(orb) * (R + 8.5)), look: new THREE.Vector3(O.x, .1, R * .5), roll: CALM ? 0 : .05 * Math.sin(lt)};
    }};
  }
  // 'drop' (energetic) / 'lantern' (calm): words arrive in rows, falling with a bounce or rising like lanterns.
  const maxW = CALM ? 6.2 : 6.4; const rowsL = []; let cur = [], cw = 0;
  ws.forEach((o) => { const ww = o.m.userData.wU + .6; if (cw + ww > maxW && cur.length) { rowsL.push(cur); cur = []; cw = 0; } cur.push(o); cw += ww; }); if (cur.length) rowsL.push(cur);
  rowsL.forEach((row, ri) => { const rw = row.reduce((a, o) => a + o.m.userData.wU + .6, -.6); let x = -rw / 2;
    row.forEach((o) => { o.tx = x + o.m.userData.wU / 2; o.ty = ((rowsL.length - 1) / 2 - ri) * (CALM ? 1.9 : 2.3); x += o.m.userData.wU + .6; }); });
  const floor = CALM ? null : new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.MeshBasicMaterial({color: P.deep, transparent: true, opacity: .35}));
  if (floor) { floor.rotation.x = -Math.PI / 2; floor.position.y = -rowsL.length * 1.3 - 1.2; root.add(floor); }
  const glows = [];
  if (CALM) ws.forEach((o) => { const g = new THREE.Sprite(new THREE.SpriteMaterial({map: window.GLOWTEX, color: P.accent, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending}));
    g.scale.set(o.m.userData.wU * 1.3, 2.2, 1); root.add(g); glows.push(g); });
  return {root, update(t) {
    ws.forEach((o, i) => { const {w, m} = o; const dt = t - w.s;
      let y;
      if (!CALM) { const fall = clamp((t - (w.s - .32)) / .32); y = dt < 0 ? o.ty + 14 * (1 - fall * fall) : o.ty + .9 * Math.exp(-dt * 5) * Math.abs(Math.sin(dt * 11));
        m.rotation.z = dt < 0 ? (1 - fall) * .6 * (i % 2 ? 1 : -1) : .12 * Math.exp(-dt * 4) * Math.sin(dt * 14); m.visible = fall > 0; setOpacity(m, 1); }
      else { const a = (t - (w.s - .9)) / 1.2; y = o.ty - 3 * (1 - easeOut(a)) + Math.sin(t * .8 + i) * .08; m.visible = a > 0; setOpacity(m, smooth(a));
        glows[i].position.set(o.tx, y - .1, -.3); glows[i].material.opacity = .32 * smooth(a); }
      m.position.set(o.tx, y, 0); });
    const lt = t - line.ls, end = line.le - line.ls;
    const crane = smooth((lt - (end - 1.4)) / 1.4);
    return {pos: new THREE.Vector3(O.x + Math.sin(lt * .5) * 1.2, (CALM ? .4 : -1.2) + lt * (CALM ? .12 : .25) + crane * 5, (CALM ? 12.5 : 16) - lt * (CALM ? .3 : .7)),
            look: new THREE.Vector3(O.x, CALM ? lt * .1 : -.3 + crane * 2, 0), roll: CALM ? 0 : .04 * Math.sin(lt * 1.3)};
  }};
}

let pieces = [];
async function build() {
  for (const [fam, url] of Object.entries(L.fonts)) { const f = new FontFace(fam, `url(${url})`); await f.load(); document.fonts.add(f); }
  pieces = L.lines.map(buildLine);
  renderAt(0);
}
function renderAt(t) {
  if (!pieces.length) return;
  let li = 0; for (let i = 0; i < L.lines.length; i++) if (t >= L.lines[i].ls) li = i;
  pieces.forEach((p, i) => { p.root.visible = (i === li); });
  const c = pieces[li].update(t);
  const sp = pulse(t, L.strong, 6), bp = pulse(t, L.beats, 9);
  cam.position.copy(c.pos); cam.lookAt(c.look); cam.rotateZ(c.roll || 0);
  cam.fov = 60 - (CALM ? 0 : 3 * bp + 3 * sp); cam.updateProjectionMatrix();
  ambUpdate(t, cam.position);
  renderer.render(scene, cam);
}
window.__hf.buildReady.scene = build();
window.addEventListener('hf-seek', (e) => { e.detail.waitUntil && e.detail.waitUntil(window.__hf.buildReady.scene); renderAt(e.detail.time); });
"""


def main():
    job = os.path.abspath(sys.argv[1]); draft = "--draft" in sys.argv
    mood = json.load(open(f"{job}/mood.json")); P = PRESET[mood["mood"]]
    lines = json.load(open(f"{job}/lines.json")); words = json.load(open(f"{job}/words.json"))
    rows = refine_starts(align(lines, words), f"{job}/vocals.wav")
    json.dump(rows, open(f"{job}/timing.json", "w"), indent=1)
    dur = round(min(mood["duration"], rows[-1][-1]["e"] + 3.8), 2)
    proj = f"{job}/hf"; ad = f"{proj}/assets"
    shutil.rmtree(proj, ignore_errors=True); os.makedirs(ad)
    font_files = {"ArchivoBlack": FONTS["ArchivoBlack"], "CormorantItalic": find_font("CormorantGaramond-Italic.ttf")}
    for f in [THREE, GSAP, *font_files.values()]:
        shutil.copy(f, ad)
    open(f"{ad}/scene.js", "w").write(SCENE_JS)
    open(f"{proj}/index.html", "w").write(html(P, rows, mood, dur, font_files))
    name = os.path.basename(job)
    json.dump({"paths": {"assets": "assets"}}, open(f"{proj}/hyperframes.json", "w"))
    json.dump({"id": name, "name": name}, open(f"{proj}/meta.json", "w"))
    json.dump({"name": name, "private": True, "type": "module"}, open(f"{proj}/package.json", "w"))
    env = dict(os.environ, PATH=NODE + ":" + os.environ["PATH"])
    subprocess.run(f"npx --yes {HF} render -o {job}/silent.mp4 -q {'draft' if draft else 'delivery'} -w 4",
                   shell=True, cwd=proj, env=env, check=True)
    fo = dur - 1.0
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{job}/silent.mp4", "-i", f"{job}/song.wav", "-filter_complex",
                    f"[1:a]atrim=0:{dur},afade=t=in:d=0.05,afade=t=out:st={fo}:d=1.0,loudnorm=I=-14:TP=-1.5[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", f"{job}/lyric.mp4"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{job}/lyric.mp4", "-c:v", "libx264", "-crf", "22", "-maxrate", "1900k",
                    "-bufsize", "3800k", "-c:a", "copy", "-movflags", "+faststart", f"{job}/lyric_phone.mp4"], check=True)
    print(json.dumps(dict(mood=mood["mood"], duration=dur, out=f"{job}/lyric.mp4")))


if __name__ == "__main__":
    main()
