# Handover — Mac → Manjaro `agy` (as of 29 Dec 2026 · 22:30 IST)

## 1. Two Channels & Standing Rules

| Channel | Handle | YouTube Channel ID | Cadence & Mode |
|---|---|---|---|
| **The AI Ledger** | `@AI_Explained_Right` | `UCXj6ZVuyYg51wUhfamQ4IJQ` | **100% hands-free scheduled** — daily `08:00 IST` timer builds & schedules next open `14:00 IST` YT Short slot |
| **Farside Files** | `@FarfilesHQ` | `UCO2HgZ__QITjLGPSJn0pYUw` | **2×/day draft-only** — `06:00 IST` (`documented_case`: `hybrid` parallax + 3D) & `17:00 IST` (`paranormal_report`/`folklore_legend`: `parallax_bob`). **Never publish/schedule publicly without explicit owner approval per video + specific slot.** |

### Hard Safety Boundaries (NEVER Violate)
- **Blocked accounts:** `PuranVaani`, `puran.vaani`, `nordyboy928`, `Nordyboy`, `nerdyboy928`.
- **LinkedIn:** `DevopsWays` (`/company/74519386/`) ONLY — never post to personal `/feed/`.
- **No bypasses:** never bypass CAPTCHAs, 2FA, login walls, or Cloudflare. Never read/print/commit `~/.social-publisher/profiles/` cookies or `notify.env` tokens.
- **No leaks:** never put system specs, paths, hostnames, `.env`, or tokens in public descriptions, screenshots, or articles.
- **Editorial integrity:** strictly separate `CONFIRMED:` facts from `THEORY (not confirmed):` with real verified sources in every `farfiles` script & description. Always visually inspect stills/contact sheets/proof screenshots before claiming success.
- **Modular skills:** every reusable skill lives in its own directory under `~/.hermes/skills/<skill>/` (keep lean; `/home` has **~23 GB free** / 92% used).

---

## 2. Live Manjaro Automation & Timers (`systemctl --user list-timers`)

All automation runs natively on Manjaro (`Asia/Kolkata`, IST) — works even when the Mac is closed:

| Timer | Schedule (IST) | Script | Notes |
|---|---|---|---|
| `farfiles-daily.timer` | `06:00` & `17:00` | `~/hermes-workspace/video-factory/automation/daily_farfiles.py` | Draft-only + Telegram. Drop-in `TimeoutStartSec=35min`, `--max-turns 50`. |
| `ai-ledger-daily.timer` | `08:00` | `~/hermes-workspace/video-factory/automation/daily_ai_ledger.py` | Auto-schedules YT Short into next open `14:00 IST` slot after QA. Drop-in `TimeoutStartSec=35min`. |
| `yt-analytics.timer` | `21:30` | `~/hermes-workspace/video-factory/automation/yt_analytics_check.py` | **Read-only** Shorts Content + Analytics check for **both** channels, saves JSON + PNGs to `~/hermes-workspace/video-factory/analytics/`, sends Telegram digest + screenshots. |

Telegram notifications use `notify_telegram.py` (reads `~/.social-publisher/notify.env`). Never print tokens.

---

## 3. Hardware, Browser & Installed Skills on Manjaro

- **GPU / Blender:** `NVIDIA GeForce RTX 3060 (12 GB)`, **`Blender 5.3.1`** at `/usr/bin/blender`, **`CYCLES_DEVICE=OPTIX`**, `rigify_available: true`.
- **Browser:** Helium at `/home/hardik/.local/bin/helium-browser` (isolated profiles under `~/.social-publisher/profiles/<channel>/youtube/`).
- **Playwright venv:** `/home/hardik/.hermes/tools/playwright/venv/bin/python`
- **3.2× Blender Cycles speedup (verified & saved in `farfiles-video/SKILL.md`):**
  ```python
  scene.cycles.denoiser = "OPTIX"
  scene.render.use_persistent_data = True
  scene.render.image_settings.compression = 15
  ```
  Cuts RTX 3060 `1080×1920` volumetric-fog Cycles time from `6.06s` → **`1.89s/frame`** (305 frames @ 24fps, `14 SPP`, `StormFog` ON rendered in `12m49s`!).
- **Blender 5.3.1 API gotchas:** `sky_type="MULTIPLE_SCATTERING"` (not `NISHITA`, no `dust_density`); always `transform_apply(location=False, rotation=False, scale=True)`; bind bone-parented meshes in upright `REST` space via `tail_m = Matrix.Translation(b.tail_local) @ b.matrix_local.to_3x3().to_4x4()` before switching to `POSE`.
- **Character IK walk rule (saved in `farfiles-video/SKILL.md`):** never use `sin()` FK loops — use native 2-bone `IK` (`Shin.L/R`, `chain_count=2`), world-space planted foot targets (`0.000 mm` slip), **1 tread per alternating step** (`k_base = ((ph+1)//2)*2` for L, `(ph//2)*2+1` for R), auto-calibrated `pole_angle` (`0/90/180/-90` sweep), world-axis torso/head tilts, and a `~20s` `PROOF=1` close-up strip **before** every full render.
- **Installed lean `EL4CTEO/blender-skills` (~670 KB) in `~/.hermes/skills/`:**
  `blender-core`, `blender-character-rigging`, `blender-animation`, `blender-hardsurface-modeling`, `blender-pbr-materials`, `blender-lighting-lookdev`, `blender-weather-fx`, `blender-camera-framing`, `blender-rendering`, `blender-asset-qa` (runner: `~/.hermes/skills/blender-core/scripts/run_in_blender.py`).
- **Other active video/publishing skills in `~/.hermes/skills/`:** `ai-ledger-video`, `farfiles-video`, `social-reels-publisher`, `blind-video-qa`, `case-researcher`, `story-scriptwriter`, `character-studio`, `reels-thumbnail`, `2d-scene-animator`, `parallax-doc`, `bob-3d`, `explainer-video`.

---

## 4. Exact Episode Status & Schedule

### Published / Scheduled on YouTube Studio (Verified)
- **The AI Ledger (`@AI_Explained_Right`):**
  - `[Scheduled 30 Dec 2026]` *Local LLMs Passed Common Sense — Failed 1-Step...*
  - `[Scheduled 31 Dec 2026, 14:00 IST]` *Mistral Discovery: Open AI for Science* (`auto-20261229-0800`)
  - `[Public 29 Dec]` `6 views` — *Open Source AI Goes to War in Washington*
  - `[Public 28 Dec]` `67 views` — *We Tested 3 Local LLMs on an RTX 3060*
- **Farside Files (`@FarfilesHQ`):**
  - `[Public 29 Dec]` `0 views` — *Flannan Isles Lighthouse — Still Unexplained* (**EP 01** — note: currently Public)
  - **`[Scheduled 30 Dec 2026, 12:00 IST]`** — **EP 02:** *D. B. Cooper Was Never His Name (Flight 305, 1971) #Shorts*
    - Path: `~/hermes-workspace/video-factory/outputs/farfiles_ep02_db_cooper/farfiles-ep02-db-cooper-final.mp4` (`67.73s`, `31.62 MB`, `QA: PASS`, full `12.7s` **100% pure Blender 5.3.1 Cycles OptiX** `flight305_3d.mp4` with HUD overlay, zero Three.js bleed, natural 2-bone IK Cooper walk!)
    - Proof: `.../publish_proof/farfiles-ep02-db-cooper/youtube.png`
    - Reproducible scripts copied alongside: `cooper_blender_flight305.py`, `render_hud_overlay.py`, `publish_package.json`
  - **`[Scheduled 30 Dec 2026, 21:00 IST]`** — **EP 03:** *100 Miles of Hoof Prints in One Night? (Devon, 1855) #Shorts*
    - Path: `~/hermes-workspace/video-factory/outputs/farfiles_ep03_devils_footprints/farfiles-ep03-devils-footprints.mp4` (`57.47s`, `40.38 MB`, `QA: PASS`)
    - Proof: `.../publish_proof/farfiles-ep03-devils-footprints/youtube.png`

### Staged Draft-Only (Awaiting Owner Approval)
- `~/hermes-workspace/video-factory/queue_farfiles/dancing-plague-1518/` (`28.5 MB`, `56.67s`, `QA: WARN`, `freezes=[2.1]`)
- `~/hermes-workspace/video-factory/jobs_farfiles/` contains `isdal-woman` (finished MP4/thumb/qa/seo, exited `rc=1` earlier only due to old 35-turn cap, now bumped to 50).

### Baseline Analytics Snapshot (29 Dec 2026 · 22:25 IST)
- Saved at `~/hermes-workspace/video-factory/analytics/report_20261229_2224.json` + PNG screenshots (`TELEGRAM_SENT=True`).
- `The AI Ledger`: 28d `208 views`, `0.7h` watch time, `3` subs.
- `Farside Files`: 28d `1 view`, `0.0h` watch time, `0` subs.
- Review checkpoints: **+24h** (`31 Dec`), **+48–72h** (`1–2 Jan 2027` — verdict window comparing EP 02 **Blender Cycles 3D** vs EP 03 **snow-noir parallax**), **+7d**. Targets: **≥70% stayed to watch**, **≥75–90% avg % viewed**.

---

## 5. Immediate Next Steps for Manjaro `agy`

1. **Let nightly/morning timers run hands-free:**
   - `30 Dec 06:00 IST`: `farfiles-daily.timer` (new draft)
   - `30 Dec 08:00 IST`: `ai-ledger-daily.timer` (auto-schedules next `14:00 IST` slot)
   - `30 Dec 12:00 IST`: **EP 02** (*D. B. Cooper*) goes public on `Farfiles HQ`
   - `30 Dec 21:00 IST`: **EP 03** (*Devil's Footprints*) goes public on `Farfiles HQ`
   - `30 Dec 21:30 IST`: `yt-analytics.timer` sends daily Telegram digest for both channels
2. **Verify `farfiles-daily` & `ai-ledger-daily` succeed cleanly** after the `TimeoutStartSec=35min` + `--max-turns 50` upgrades (`journalctl --user -u farfiles-daily -n 40` and `-u ai-ledger-daily`).
3. **Review staged drafts** (`dancing-plague-1518` & `isdal-woman`) and ask owner for explicit approval before uploading/scheduling on `Farfiles HQ`.
4. **Watch disk space** (`/home` is at **92% / 23 GB free**) — clean old completed `jobs/` / intermediate PNGs if free space drops below `15 GB`.
5. **On 1–2 Jan 2027**, compare `report_*.json` snapshots (EP 02 3D Cycles vs EP 03 parallax, `12:00` vs `21:00 IST`) and tune hooks/pacing/visual mode for EP 04+.

### Quick Sanity Check Command
```bash
cd ~/hermes-workspace/video-factory
systemctl --user list-timers --no-pager
df -h /home
ls -la queue_farfiles/ analytics/
```
