# Visual Learning Shorts Pilot Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build and locally verify a reusable **Three.js Blackboard + Blueprint** template and **Pilot #1** (~45s vertical YouTube Short explaining calculus intuitively: *derivative = speedometer, integral = slicing into bricks*) ending with a comment-driven CTA, completely draft-only with zero Blender and minimal disk usage.

**Architecture:** Place the reusable theme module, episode script/timing data, and HTML/Three.js scene under `channels/visual-learning/` (tracked in git) while writing all audio/MP4/QA outputs under `queue_learn/` (gitignored). Reuse `vendor/explainer-video/core/render/render-video.mjs` and `readcheck.mjs` without modifying `vendor/`, paired with local `Kokoro-82M` TTS (`bin/tts_kokoro.py`) for word-synced narration and captions.

**Tech Stack:** Three.js (`^0.170.0` via `vendor/explainer-video/node_modules`), `ExplainerStage` (`/core/runtime/stage.js`), `render-video.mjs` / `readcheck.mjs`, `playwright-core`, `Kokoro-82M` TTS (`/home/hardik/.hermes/tools/kokoro/venv/bin/python`), `ffmpeg`, Python 3 (`pytest` or direct assertions).

**Spec:** [2026-12-29-visual-learning-shorts-design.md](file:///home/hardik/hermes-workspace/video-factory/docs/superpowers/specs/2026-12-29-visual-learning-shorts-design.md)

## Global Constraints
- Visual style: **Blackboard + Blueprint** (dark slate/blueprint grid, crisp chalk/accent lines, basic 3D geometric shapes/curves/slices — **no Blender**, **no rigged characters**).
- Target audience: **13+, general/student-friendly (NOT "Made for Kids")**; closing CTA asks viewers to comment the next topic.
- Aspect & length: **9:16 vertical (`1080×1920`)**, **30 fps**, **40–55 seconds** (hook `0–3s`, animated steps `3–35s`, "aha!" formula/takeaway `35–48s`, comment CTA `48–55s` or scaled cleanly to exact VO duration).
- Deterministic rendering: all visuals depend strictly on `t` (seconds); **zero `Math.random()` or `Date.now()`**.
- Math integrity: all formulas and geometry rendered programmatically in code (zero AI-image-generated math/labels).
- Draft-only & disk safety: **no new YouTube channel, no systemd timer, no uploads/scheduling**, do **not** modify `vendor/`, keep `/home` safe (**23 GB free** — `queue_learn/` target `<25 MB` per pilot, clean temp frames immediately).

## Review Focus
1. **Unreadable or clipped mobile formulas in `9:16`:** Long equations or axis labels can clip outside safe margins or overlap captions — verified by `readcheck.mjs --aspect 9:16` plus manual contact-sheet inspection.
2. **Audio/visual desync when VO length shifts:** Hardcoding scene durations causes visuals to cut mid-sentence — pinned by generating `narration_manifest.json` from real Kokoro word timestamps and having the scene read exact beat times from it.
3. **Nondeterministic or frozen frames:** Calling `Math.random()` or stalling between beats triggers flicker or `freezes_s` warnings — pinned by deterministic `createRng(seed)` check and `readcheck.mjs` + `ffmpeg` freeze/black-frame detection.
4. **Disk bloat or tracked generated media:** Rendering PNG sequences or forgetting to ignore `queue_learn/` leaks large binaries into git or disk — pinned by using `render-video.mjs` direct `image2pipe` to FFmpeg and adding `queue_learn/` to `.gitignore`.
5. **Math inaccuracy in the calculus demo:** Derivative slope line or Riemann rectangle areas mismatching the plotted curve $f(x)$ destroys trust — pinned by deriving both the tangent slope $f'(x)$ and bar heights $f(x_i)$ analytically from the exact same JS function used to draw the curve, verified with a Node math assertion test.

---

### Task 1: Workspace Scaffold, Ignore Rules & Episode Script Spec

**Files:**
- Modify: `.gitignore`
- Create: `channels/visual-learning/episodes/pilot01-calculus/episode.json`
- Create: `channels/visual-learning/tests/test_episode.py`

**Interfaces:**
- Produces: `channels/visual-learning/episodes/pilot01-calculus/episode.json` with keys `id`, `title`, `subject`, `audience`, `voice`, `speed`, `beats` (list of `{id, phase, text, formula_label, visual_cue}`), and `cta`.

- [ ] **Step 1: Add `queue_learn/` to `.gitignore`**
  Append `queue_learn/` under the generated queues section so local renders/audio/QA never enter git.

- [ ] **Step 2: Write `channels/visual-learning/tests/test_episode.py`**
  ```python
  import json
  from pathlib import Path

  EP = Path("channels/visual-learning/episodes/pilot01-calculus/episode.json")

  def test_episode_contract():
      data = json.loads(EP.read_text(encoding="utf-8"))
      assert data["id"] == "pilot01-calculus"
      assert data["audience"] == "13plus_general"
      assert data["beats"][0]["phase"] == "hook"
      assert data["beats"][-1]["phase"] == "cta"
      assert "comment" in data["beats"][-1]["text"].lower()
      total_words = sum(len(b["text"].split()) for b in data["beats"])
      assert 85 <= total_words <= 145, f"Unexpected word count for 40-55s Short: {total_words}"
      # Avoid dry intro openers
      assert not data["beats"][0]["text"].lower().startswith("today we")
  ```

- [ ] **Step 3: Run test to verify it fails**
  Run: `pytest channels/visual-learning/tests/test_episode.py -v` (or `python3 -m pytest` if installed; fallback `python3 channels/visual-learning/tests/test_episode.py`)
  Expected: FAIL (`FileNotFoundError` for `episode.json`).

- [ ] **Step 4: Create `channels/visual-learning/episodes/pilot01-calculus/episode.json`**
  Author crisp, playful, kid/teen-accessible narration (~110–130 words total, ~42–50s at `speed: 1.08`, voice `am_puck` or `af_heart`):
  - `hook`: mid-action visual hook (*"Stop memorizing calculus formulas. Calculus is secretly just two dumb-simple tricks: zooming in, and slicing stuff."*)
  - `derivative`: rollercoaster / glowing curve analogy — tangent line showing exact speed at one instant ($f'(x) = \text{slope}$).
  - `integral`: slicing the area under the curve into glowing blueprint blocks / pizza strips, refining from coarse blocks ($n=4$) to smooth fill ($n=24$).
  - `aha`: connecting both symbols cleanly ($\frac{dy}{dx}$ = instant speed, $\int f(x)\,dx$ = total stacked area) — *"They're just opposites."*
  - `cta`: *"Which topic made zero sense in class? Comment it below — we'll break it down next."*

- [ ] **Step 5: Run test to verify it passes and commit**
  Run: `python3 -m pytest channels/visual-learning/tests/test_episode.py -v`
  Expected: PASS
  Commit: `git add .gitignore channels/visual-learning/episodes/pilot01-calculus/episode.json channels/visual-learning/tests/test_episode.py && git commit -m "feat(learn): add pilot01 calculus script and queue_learn gitignore"`

---

### Task 2: Narration Audio & Word-Synced Beat Manifest

**Files:**
- Create: `channels/visual-learning/build_audio.py`
- Test: `channels/visual-learning/tests/test_audio_manifest.py`

**Interfaces:**
- Consumes: `episode.json` (`beats[].text`, `voice`, `speed`) and `bin/tts_kokoro.py` via `/home/hardik/.hermes/tools/kokoro/venv/bin/python`.
- Produces:
  - `queue_learn/<id>/audio/vo_full.wav` (single concatenated normalized `-16 LUFS` narration track, subtle beat pauses `0.22s`).
  - `queue_learn/<id>/audio/manifest.json` (`{id, duration_s, beats: [{id, phase, start_s, end_s, formula_label, text, words: [[s,e,w],...]}]}`).

- [ ] **Step 1: Write `channels/visual-learning/tests/test_audio_manifest.py`**
  ```python
  import json
  from pathlib import Path

  MAN = Path("queue_learn/pilot01-calculus/audio/manifest.json")
  WAV = Path("queue_learn/pilot01-calculus/audio/vo_full.wav")

  def test_manifest_timing():
      assert WAV.is_file() and WAV.stat().st_size > 100_000
      m = json.loads(MAN.read_text(encoding="utf-8"))
      assert 38.0 <= m["duration_s"] <= 56.0
      prev_end = 0.0
      for b in m["beats"]:
          assert b["start_s"] >= prev_end - 1e-3
          assert b["end_s"] > b["start_s"]
          assert len(b["words"]) >= 3
          prev_end = b["end_s"]
  ```

- [ ] **Step 2: Run test to verify it fails**
  Run: `python3 -m pytest channels/visual-learning/tests/test_audio_manifest.py -v`
  Expected: FAIL (`vo_full.wav` / `manifest.json` missing).

- [ ] **Step 3: Implement `channels/visual-learning/build_audio.py`**
  CLI signature: `python3 channels/visual-learning/build_audio.py <episode.json> <out_dir>`
  - Calls `/home/hardik/.hermes/tools/kokoro/venv/bin/python bin/tts_kokoro.py` once for all beats in a batch.
  - Concatenates beat `.wav` files with `0.22s` silence padding (+ `0.6s` tail pad) using `ffmpeg`, normalizes with `loudnorm=I=-16:TP=-1.5:LRA=9`, removes per-beat intermediate `.mp3`/`.wav` after muxing to stay tiny on disk.
  - Offsets every word timestamp into global timeline seconds and writes `manifest.json`.

- [ ] **Step 4: Run `build_audio.py` and verify manifest test passes**
  Run:
  ```bash
  python3 channels/visual-learning/build_audio.py channels/visual-learning/episodes/pilot01-calculus/episode.json queue_learn/pilot01-calculus/audio
  python3 -m pytest channels/visual-learning/tests/test_audio_manifest.py -v
  ```
  Expected: PASS (`38s <= duration_s <= 56s`, non-overlapping beat intervals).

- [ ] **Step 5: Commit script and test (not `queue_learn/` outputs)**
  ```bash
  git add channels/visual-learning/build_audio.py channels/visual-learning/tests/test_audio_manifest.py
  git commit -m "feat(learn): add Kokoro batch narration builder and manifest test"
  ```

---

### Task 3: Calculus Math Kernel & Blackboard/Blueprint Three.js Scene

**Files:**
- Create: `channels/visual-learning/themes/blackboard-blueprint.js`
- Create: `channels/visual-learning/lib/calculus-math.mjs`
- Create: `channels/visual-learning/tests/test_calculus_math.mjs`
- Create: `channels/visual-learning/episodes/pilot01-calculus/index.html`

**Interfaces:**
- Consumes: `manifest.json` timing data (inlined or fetched relative to project dir), `three` (`/node_modules/three/build/three.module.js`), `ExplainerStage` (`/core/runtime/stage.js`).
- Produces:
  - `blackboard-blueprint.js`: palette constants (`bgSlate: "#0E1B24"`, `gridMinor`, `gridMajor`, `chalkWhite`, `accentCyan`, `accentAmber`, `accentCoral`), blueprint grid drawer, and crisp chalk-label helpers.
  - `calculus-math.mjs`: pure functions `f(x)`, `df(x)`, `exactArea(a, b)`, `riemannBars(a, b, n)` used identically by tests and the 3D scene.
  - `index.html`: deterministic Three.js + Canvas explainer exposing `window.READY = true`, `window.DUR`, `window.seekTo(t)`, `window.EXPLAINER_META`.

- [ ] **Step 1: Write `channels/visual-learning/tests/test_calculus_math.mjs`**
  Verify analytically:
  - Curve function $f(x) = 0.25x^2 + 0.6$ (smooth positive bowl, great rollercoaster shape!).
  - Derivative `df(x)` matches finite difference `(f(x+h)-f(x-h))/(2h)` within `1e-5` across `[-2, 4]`.
  - `riemannBars(0, 4, n)` sum converges monotonically toward `exactArea(0, 4)` (`16/3 + 2.4 = 7.7333...`) within `0.15` at `n = 24`.

- [ ] **Step 2: Run math test to verify it fails**
  Run: `node --test channels/visual-learning/tests/test_calculus_math.mjs`
  Expected: FAIL (`calculus-math.mjs` not found).

- [ ] **Step 3: Implement `lib/calculus-math.mjs` and `themes/blackboard-blueprint.js`**
  Zero `Math.random()`, zero `Date.now()`. Export pure math functions and shared blueprint/chalk palette + grid helper so future episodes (math tricks, physics, history, poems) reuse the exact same visual identity.

- [ ] **Step 4: Run math test to verify it passes**
  Run: `node --test channels/visual-learning/tests/test_calculus_math.mjs`
  Expected: PASS.

- [ ] **Step 5: Build `channels/visual-learning/episodes/pilot01-calculus/index.html`**
  Reuse `ExplainerStage` + Three.js (`THREE.Line`, `THREE.BoxGeometry` blueprint slices, glowing tangent line & slope triangle, orbiting subtle 3D camera parallax driven strictly by `t`):
  - **Beat 1 (`hook`):** Fast mid-action split — glowing rollercoaster curve zooms in, splits cleanly into **ZOOM** vs **SLICE** icons.
  - **Beat 2 (`derivative`):** Glowing dot rides the curve while a live tangent bar pivots to exact `df(x)` and a rise/run triangle prints live slope readout.
  - **Beat 3 (`integral`):** 3D translucent blueprint bricks pop up under the curve smoothly transitioning `n = 4 → 8 → 16 → 24`, live area counter converging to `7.73`.
  - **Beat 4 (`aha`):** Clean side-by-side / stacked equation card (`dy/dx = Instant Speed` | `∫ f(x)dx = Stacked Area`) over faded curve.
  - **Beat 5 (`cta`):** Crisp prompt card (*"What broke your brain in class? Comment the topic below!"*).
  - **Synced word captions:** Highlight current spoken word from `manifest.json` inside the safe lower caption lane (clear of YouTube Shorts UI chrome).
  - *Note:* Load `manifest.json` cleanly (or embed generated `manifest.js` next to `index.html` during render so `file://`/static server paths work without CORS issues).

- [ ] **Step 6: Verify no nondeterminism and commit**
  Run: `grep -rnE "Math\.random|Date\.now" channels/visual-learning/episodes/ channels/visual-learning/themes/ channels/visual-learning/lib/` (Expected: no output)
  Commit:
  ```bash
  git add channels/visual-learning/themes/ channels/visual-learning/lib/ channels/visual-learning/tests/test_calculus_math.mjs channels/visual-learning/episodes/pilot01-calculus/index.html
  git commit -m "feat(learn): add blackboard-blueprint theme, math kernel, and pilot01 Three.js scene"
  ```

---

### Task 4: Visual Readcheck, MP4 Render & Draft-Only QA Verification

**Files:**
- Create: `channels/visual-learning/render_pilot.sh` (tiny wrapper invoking `vendor/explainer-video/core/render/readcheck.mjs` and `render-video.mjs` + generating contact sheet via `ffmpeg`)

**Interfaces:**
- Consumes: `channels/visual-learning/episodes/pilot01-calculus/index.html`, `queue_learn/pilot01-calculus/audio/vo_full.wav`.
- Produces (gitignored):
  - `queue_learn/pilot01-calculus/pilot01-calculus.mp4` (`1080×1920`, `30 fps`, H.264/AAC, `<25 MB`)
  - `queue_learn/pilot01-calculus/pilot01-calculus_poster.webp`
  - `queue_learn/pilot01-calculus/pilot01-calculus_sheet.jpg` (contact sheet for visual inspection)
  - `queue_learn/pilot01-calculus/qa_report.json`

- [ ] **Step 1: Run `readcheck.mjs` on `9:16` viewport**
  Run: `node vendor/explainer-video/core/render/readcheck.mjs channels/visual-learning/episodes/pilot01-calculus/index.html --aspect 9:16`
  Expected: JSON with `"passed": true`, zero clipped text boxes, zero overlaps, positive motion variance. Fix any layout overlap before full render.

- [ ] **Step 2: Render full MP4 + poster + contact sheet (direct pipe, zero raw PNG dump)**
  Run:
  ```bash
  node vendor/explainer-video/core/render/render-video.mjs \
    channels/visual-learning/episodes/pilot01-calculus/index.html \
    --aspect 9:16 --fps 30 \
    --audio queue_learn/pilot01-calculus/audio/vo_full.wav \
    --out queue_learn/pilot01-calculus/pilot01-calculus.mp4 \
    --poster queue_learn/pilot01-calculus/pilot01-calculus_poster.webp
  ffmpeg -y -i queue_learn/pilot01-calculus/pilot01-calculus.mp4 \
    -vf "fps=1/4,scale=360:-1,tile=4x3" -frames:v 1 \
    queue_learn/pilot01-calculus/pilot01-calculus_sheet.jpg
  ```
  Expected: Exit 0, MP4 created (`<25 MB`), poster & contact sheet created.

- [ ] **Step 3: Automated technical QA check (`ffprobe` + freeze/black/volume)**
  Run `ffprobe` for `1080x1920`, `h264`, `aac`, `38–56s`, plus `ffmpeg` `freezedetect`, `blackdetect`, and `volumedetect` (`mean_volume` near `-16 dB`, `max_volume <= -1 dB`). Verify `/home` free space stays well above `20 GB`.

- [ ] **Step 4: Visually inspect contact sheet (`read_file` on `pilot01-calculus_sheet.jpg` and poster)**
  Confirm equations are razor-sharp, legible on mobile, properly centered, zero UI overlap, and each beat visibly advances.

- [ ] **Step 5: Commit wrapper script**
  ```bash
  git add channels/visual-learning/render_pilot.sh
  git commit -m "feat(learn): add readcheck + pipe render script for visual learning pilots"
  ```

---

### Task 5: Optional Handover / Next-Step Pause (No Upload)
- Present `pilot01-calculus.mp4`, contact sheet, QA results, and exact disk footprint to the owner.
- Stop before creating any YouTube channel, systemd timer, upload, or schedule. Wait for explicit feedback on look/pacing and whether to build Pilot #2 (a Math Trick or History of a Discovery using the exact same `blackboard-blueprint.js` theme).
