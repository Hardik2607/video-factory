#!/usr/bin/env python3
"""Mood-driven lyric video builder (HyperFrames + three.js).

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
    "euphoric": dict(scene="tunnel", font="ArchivoBlack", upper=True,
                     bg=["#2a0640", "#ff2d6f", "#ffb627"], ink="#ffffff", accent="#ffe14d", deep="#3b0a45",
                     ring=["#ff2d6f", "#ffb627", "#ff6bd6", "#7cf6ff"], shapes=["#ff2d6f", "#ffb627", "#7cf6ff", "#ffffff", "#b14dff"]),
    "melancholic": dict(scene="rain", font="CormorantItalic", upper=False,
                        bg=["#05080f", "#0b1426", "#1b2a44"], ink="#dce6f2", accent="#e9b97a", deep="#0b1426",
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
    lines_html, tl = [], []
    upper = P["upper"]
    for li, row in enumerate(rows):
        ls = row[0]["s"] - (0.12 if P["scene"] == "tunnel" else 0.45)
        nxt = rows[li + 1][0]["s"] - 0.25 if li + 1 < len(rows) else dur - 0.6
        le = min(nxt, row[-1]["e"] + (2.2 if P["scene"] == "tunnel" else 3.2))
        spans = []
        for wi, w in enumerate(row):
            txt = w["t"].upper() if upper else w["t"]
            big = " big" if (wi == len(row) - 1 or len(norm(w["t"])) >= 6) else ""
            spans.append(f'<span class="w{big}" id="w{li}_{wi}"><span class="in">{txt}</span></span>')
        lines_html.append(f'<div class="line" id="l{li}">{" ".join(spans)}</div>')
        tl.append(f"tl.set('#l{li}',{{opacity:1}},{ls:.3f});")
        for wi, w in enumerate(row):
            s = w["s"]
            sel = f"#w{li}_{wi} .in"
            if P["scene"] == "tunnel":
                tl.append(f"tl.fromTo('{sel}',{{opacity:0,scale:2.6,rotationX:-70,z:400,transformPerspective:900}},"
                          f"{{opacity:1,scale:1,rotationX:0,z:0,duration:.32,ease:'back.out(2.2)'}},{s - 0.06:.3f});")
                tl.append(f"tl.fromTo('{sel}',{{color:'{P['accent']}'}},{{color:'{P['ink']}',duration:.45}},{s + 0.2:.3f});")
            else:
                tl.append(f"tl.fromTo('{sel}',{{opacity:0,y:26,filter:'blur(14px)'}},"
                          f"{{opacity:1,y:0,filter:'blur(0px)',duration:1.1,ease:'sine.out'}},{s - 0.25:.3f});")
        if P["scene"] == "tunnel":   # the line shatters outward when it leaves
            for wi in range(len(row)):
                ang = (wi - (len(row) - 1) / 2) * 0.9
                tl.append(f"tl.to('#w{li}_{wi} .in',{{x:{ang * 260:.0f},y:{-120 - 60 * (wi % 2)},rotation:{ang * 25:.0f},"
                          f"scale:.4,opacity:0,duration:.35,ease:'power2.in'}},{le - 0.35:.3f});")
        else:                        # the line drifts up and dissolves
            tl.append(f"tl.to('#l{li}',{{y:-60,opacity:0,filter:'blur(10px)',duration:1.4,ease:'sine.in'}},{le - 1.4:.3f});")
        tl.append(f"tl.set('#l{li}',{{opacity:0}},{le:.3f});")
    tl.append(f"tl.to('#veil',{{opacity:1,duration:.8}},{dur - 0.8:.3f});")

    bg = P["bg"]
    fontfaces = "".join(f"@font-face{{font-family:'{k}';src:url('assets/{os.path.basename(v)}')}}" for k, v in font_files.items())
    if P["scene"] == "tunnel":
        wordcss = (f".line{{font-family:'ArchivoBlack';font-size:150px;line-height:1.02;letter-spacing:-2px}}"
                   f".w .in{{color:{P['ink']};text-shadow:0 6px 0 {P['ring'][0]},0 12px 0 {P['deep']},0 24px 40px rgba(0,0,0,.45)}}"
                   f".w.big .in{{font-size:190px}}")
    else:
        wordcss = (f".line{{font-family:'CormorantItalic';font-size:156px;line-height:1.12;font-style:italic}}"
                   f".w .in{{color:{P['ink']};text-shadow:0 0 30px rgba(159,184,214,.35)}}"
                   f".w.big .in{{color:#fff3e2;text-shadow:0 0 40px rgba(233,185,122,.55)}}")
    data = dict(mood=mood["mood"], dur=dur, beats=mood["beats"], strong=mood["strong_beats"],
                path=camera_path(mood, dur, *(6.0, 22.0) if P["scene"] == "tunnel" else (0.6, 0.6)),
                energy=mood["energy10hz"], P=P,
                lineEnds=[r[-1]["e"] for r in rows], lineStarts=[r[0]["s"] for r in rows])
    return f"""<!doctype html><html lang="en" data-resolution="portrait"><head><meta charset="UTF-8">
<meta name="viewport" content="width=1080, height=1920"><script src="assets/gsap.min.js"></script><style>
{fontfaces}
*{{margin:0;padding:0;box-sizing:border-box}} html,body{{width:1080px;height:1920px;overflow:hidden;background:{bg[0]}}}
#root{{position:relative;width:1080px;height:1920px;overflow:hidden;background:linear-gradient(180deg,{bg[0]} 0%,{bg[1]} 62%,{bg[2]} 100%)}}
#gl{{position:absolute;inset:0;width:1080px;height:1920px}}
#words{{position:absolute;left:80px;right:80px;top:0;height:1920px;perspective:1400px}}
.line{{position:absolute;left:0;right:0;top:0;bottom:180px;display:flex;flex-wrap:wrap;align-content:center;justify-content:center;text-align:center;opacity:0}}
.w{{display:inline-block;margin:0 14px}} .w .in{{display:inline-block;opacity:0;transform-origin:50% 60%}}
{wordcss}
#veil{{position:absolute;inset:0;background:{bg[0]};opacity:0}}
</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{dur:.3f}" data-width="1080" data-height="1920" data-fps="30">
<canvas id="gl" width="1080" height="1920"></canvas>
<div id="words">{''.join(lines_html)}</div><div id="veil"></div></div>
<script>window.LYR={json.dumps(data)};
const tl=gsap.timeline({{paused:true}});
{''.join(tl)}
tl.set({{}},{{}},{dur:.3f});window.__timelines={{main:tl}};</script>
<script type="module" src="assets/scene.js"></script>
</body></html>"""


SCENE_JS = r"""
import * as THREE from './three.module.min.js';
const L = window.LYR, P = L.P, W = 1080, H = 1920;
const canvas = document.getElementById('gl');
const renderer = new THREE.WebGLRenderer({canvas, antialias: true, alpha: true, preserveDrawingBuffer: true});
renderer.setPixelRatio(1); renderer.setSize(W, H, false);
const scene = new THREE.Scene();
const cam = new THREE.PerspectiveCamera(P.scene === 'tunnel' ? 78 : 55, W / H, 0.1, 400);
function rng(seed) { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }
function lerpArr(a, t, hz) { const x = t * hz, i = Math.min(a.length - 2, Math.max(0, Math.floor(x))); const f = Math.min(1, Math.max(0, x - i)); return a[i] * (1 - f) + a[i + 1] * f; }
function lastBefore(arr, t) { let lo = 0, hi = arr.length - 1, r = -1; while (lo <= hi) { const m = (lo + hi) >> 1; if (arr[m] <= t) { r = m; lo = m + 1; } else hi = m - 1; } return r < 0 ? -99 : arr[r]; }
const pulse = (t, arr, k) => Math.exp(-Math.max(0, t - lastBefore(arr, t)) * k);
let update;

if (P.scene === 'tunnel') {
  scene.fog = new THREE.Fog(new THREE.Color(P.bg[1]), 20, 150);
  const N = 44, GAP = 4, rings = [];
  for (let i = 0; i < N; i++) {
    const m = new THREE.MeshBasicMaterial({color: P.ring[i % P.ring.length], transparent: true, opacity: .9, blending: THREE.AdditiveBlending, depthWrite: false});
    const r = new THREE.Mesh(new THREE.TorusGeometry(7 + (i % 3) * .6, .07 + (i % 2) * .05, 8, 96), m);
    scene.add(r); rings.push(r);
  }
  const grid = new THREE.GridHelper(400, 80, P.ring[2], P.ring[2]); grid.material.transparent = true; grid.material.opacity = .22;
  grid.position.y = -9; scene.add(grid);
  scene.add(new THREE.AmbientLight(0xffffff, 1.4)); const dl = new THREE.DirectionalLight(0xffffff, 2.2); dl.position.set(3, 6, 8); scene.add(dl);
  // Shape bursts: on strong beats that fall outside sung words, and on each line's last word.
  const geos = [new THREE.IcosahedronGeometry(.7, 0), new THREE.TorusGeometry(.55, .22, 12, 28), new THREE.BoxGeometry(1, 1, 1),
                new THREE.OctahedronGeometry(.75, 0), new THREE.SphereGeometry(.6, 20, 14)];
  const mats = P.shapes.map(c => new THREE.MeshStandardMaterial({color: c, roughness: .35, metalness: .1}));
  const burstTimes = [...L.lineEnds.map(e => e - 0.05)];
  for (const b of L.strong) { if (!L.lineStarts.some((s, i) => b > s - .2 && b < L.lineEnds[i] + .2) && !burstTimes.some(x => Math.abs(x - b) < .9)) burstTimes.push(b); }
  burstTimes.sort((a, b) => a - b);
  const bursts = burstTimes.map((t0, bi) => {
    const r = rng(1000 + bi), parts = [];
    for (let k = 0; k < 16; k++) {
      const mesh = new THREE.Mesh(geos[k % geos.length], mats[Math.floor(r() * mats.length)]);
      const a = r() * Math.PI * 2, sp = 7 + r() * 9;
      parts.push({mesh, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp * .8 + 5, vz: (r() - .2) * 6, rx: r() * 6, ry: r() * 6, s: .7 + r() * .9});
      mesh.visible = false; scene.add(mesh);
    }
    return {t0, parts};
  });
  update = (t) => {
    const z = lerpArr(L.path, t, 10), bp = pulse(t, L.beats, 9), sp = pulse(t, L.strong, 6);
    cam.position.set(Math.sin(t * .35) * .6, Math.cos(t * .27) * .4, -z); cam.rotation.z = Math.sin(t * .2) * .08 + sp * .03;
    rings.forEach((r, i) => {
      let rz = i * GAP - (z % (N * GAP)); if (rz < 2) rz += N * GAP;
      r.position.set(0, 0, -z - rz + 2); r.rotation.z = t * .25 + i * .3;
      const s = 1 + bp * .14 * (1 - rz / (N * GAP)); r.scale.set(s, s, s); r.material.opacity = .55 + .45 * bp;
    });
    grid.position.z = -z - ((-z) % 5);
    for (const b of bursts) {
      const dt = t - b.t0, on = dt >= 0 && dt < 1.8;
      for (const p of b.parts) {
        p.mesh.visible = on; if (!on) continue;
        p.mesh.position.set(cam.position.x + p.vx * dt, cam.position.y + p.vy * dt - 9 * dt * dt, -z - 12 + p.vz * dt);
        p.mesh.rotation.set(p.rx + dt * 4, p.ry + dt * 3, 0); const sc = p.s * Math.min(1, dt * 6) * (dt > 1.4 ? (1.8 - dt) / .4 : 1); p.mesh.scale.set(sc, sc, sc);
      }
    }
    renderer.setClearColor(0x000000, 0);
  };
} else {
  scene.fog = new THREE.FogExp2(new THREE.Color(P.bg[1]), .035);
  const r = rng(7), RN = 1400;
  const rainGeo = new THREE.BoxGeometry(.012, .9, .012);
  const rain = new THREE.InstancedMesh(rainGeo, new THREE.MeshBasicMaterial({color: P.rain, transparent: true, opacity: .38, depthWrite: false}), RN);
  const drops = []; for (let i = 0; i < RN; i++) drops.push({x: (r() - .5) * 34, y: r() * 30, z: -r() * 40, v: 9 + r() * 6});
  scene.add(rain);
  const tex = (() => { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d');
    const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(.45, 'rgba(255,255,255,.35)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = gr; g.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c); })();
  const bokeh = []; const br = rng(11);
  for (let i = 0; i < 34; i++) {
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({map: tex, color: P.bokeh[i % 7 === 0 ? 2 : i % 2], transparent: true, opacity: .3, depthWrite: false, blending: THREE.AdditiveBlending}));
    const s = 1.5 + br() * 4.5; sp.scale.set(s, s, 1);
    bokeh.push({sp, x: (br() - .5) * 26, y: (br() - .3) * 22, z: -6 - br() * 30, ph: br() * 6.28, sp0: .1 + br() * .25}); scene.add(sp);
  }
  const lamp = new THREE.Sprite(new THREE.SpriteMaterial({map: tex, color: P.accent, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending}));
  lamp.scale.set(14, 14, 1); scene.add(lamp);
  const dummy = new THREE.Object3D();
  update = (t) => {
    const z = lerpArr(L.path, t, 10), e = lerpArr(L.energy, t, 10);
    cam.position.set(Math.sin(t * .12) * .5, 1 + Math.sin(t * .09) * .2, 8 - z); cam.lookAt(0, 0.5, -20 - z);
    for (let i = 0; i < RN; i++) { const d = drops[i]; let y = 18 - ((d.y + t * d.v) % 30); dummy.position.set(d.x, y, d.z - z); dummy.rotation.z = .08; dummy.updateMatrix(); rain.setMatrixAt(i, dummy.matrix); }
    rain.instanceMatrix.needsUpdate = true;
    for (const b of bokeh) { b.sp.position.set(b.x + Math.sin(t * b.sp0 + b.ph) * 1.2, b.y + Math.cos(t * b.sp0 * .8 + b.ph) * .8, b.z - z * .3);
      b.sp.material.opacity = .14 + .3 * e; }
    // the warm light grows on the last line ("keep the light on")
    const lastS = L.lineStarts[L.lineStarts.length - 1];
    lamp.position.set(0, -1.5, -14 - z * .3 + 8 - 8); lamp.position.z = cam.position.z - 22;
    lamp.material.opacity = Math.min(.75, Math.max(0, (t - lastS + .5) / 3)) ;
    renderer.setClearColor(0x000000, 0);
  };
}
function renderAt(t) { update(t); renderer.render(scene, cam); }
window.addEventListener('hf-seek', (e) => renderAt(e.detail.time));
renderAt(0);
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
