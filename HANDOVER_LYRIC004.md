# Session Handover — 26 Dec 2026 (00:41 IST)

> Resume point for tomorrow's session covering both Mac (`ig-reel-skill-curator`) and Manjaro (`~/hermes-workspace/video-factory`).

## 1. Current State Summary

### Completed Today
- **Step 3 — 10 existing AI Ledger Shorts loudness-polished** (originals untouched):
  - Manjaro: `~/hermes-workspace/video-factory/jobs/mac-explainers/ai-ledger-loud/*_loud.mp4` (`-c:v copy`, `loudnorm=I=-14.5:TP=-1.5:LRA=11`, now `-18.0` to `-18.4 dB`).
  - Note: OmniVoice used in those 10 Shorts is **CC-BY-NC** — swap to commercial-OK voice (Kokoro `am_fenrir` or Qwen3-TTS) before monetizing/publishing.
- **Step 1 — 2 Mac explainer demos pulled, re-voiced (click-free), & branded for THE AI LEDGER (`@AI_Explained_Right`):**
  - Manjaro: `~/hermes-workspace/video-factory/jobs/mac-explainers/branded/13-DX6trnatY3f-demo_AI_Ledger.mp4` (`66.9s`, 30 fps, 14 MB)
  - Manjaro: `~/hermes-workspace/video-factory/jobs/mac-explainers/branded/07-DM10t_LyZta-mcp-demo_AI_Ledger.mp4` (`68.7s`, 30 fps, 14 MB)
  - Typing click SFX removed via clean Kokoro `am_fenrir` WAVs.
- **Step 2 — Original Hindi song generation (ACE-Step 1.5, copyright-safe):**
  - 6 retro 1970s Bollywood-style Hindi takes (`seeds 201–206`, 94 BPM, 38s) in `~/hermes-workspace/video-factory/jobs/lyric-004-voxel/music/out/`.
  - Best 2 copied to Mac:
    - `outputs/lyric_songs/SONG_HI_202.mp3` (`छत पे बैठे तारे गिने · तेरा हाथ मेरे हाथ में · रंगों का ये मेला सजे फूलों सा एहसास हो`)
    - `outputs/lyric_songs/SONG_HI_203.mp3` (`तेरा हाथ मेरे हाथ में · रंगों का ये मेला सजे · हर ख़ुशी तेरे साथ में · तेरा मेरा ये प्यारा जहाँ · फूलों सा एहसास हो`)
- **Step 2 — `LYRIC-004` test render built & inspected (REJECTED as bland):**
  - Pipeline proven end-to-end: `sculta 0.4.6` (9 watertight `.glb` assets in ~15 ms each) → Blender 5.3.1 EEVEE (640 frames @ `720×1280`, 24 fps, 1m53s on RTX 3060 under `gpu.sh`) → FFmpeg xfade + `SONG_HI_203`.
  - Output:
    - Mac: `outputs/lyric_songs/LYRIC-004_TeraMeraPyaar.mp4` (`5.0 MB`, `25.5s`, `-15.8 dB` mean / `-1.5 dB` max)
    - Manjaro: `~/hermes-workspace/video-factory/jobs/lyric-004-voxel/LYRIC-004_TeraMeraPyaar.mp4` (`5.1 MB`)
  - **System health verified:** `keepwarm_count=1`, `/tmp/lyric004_frames` cleaned up, `/home` has `29G` free (`90%`).

## 2. Critical Owner Feedback on `LYRIC-004`
> **"save this state and we can carry tomorrow but the video is blend and not engaging at all"**

### Honest Diagnosis (Why It Felt Bland — Don't Just Tweak Exposure!)
Simple exposure/scale tweaks alone will **NOT** fix engagement. Comparing `LYRIC-004` against the target viral benchmark (`https://www.instagram.com/p/DhUbwPHo29Q/`, `@dramakadosa`, 2.3M views, 265K likes, 80.4s):
1. **No cinematic lighting, shadows, or atmosphere:** Flat unlit emission washes everything into pastel pink/beige/olive with zero dramatic contrast, rim lighting, depth of field, bloom/glare, volumetric haze, or dynamic light shifts on beats.
2. **Primitive Minecraft-flat blocks & sparse empty worlds:** Almost empty flat checkered planes (`s3` is a bare slab + 2 characters, `s4` is a flat heart floating in blank pink fog, `s5` is just green checker + floating blocky crosses). No rich layered architecture, props, foliage density, vehicles, reflections, particles, foreground/midground/background parallax, or visual storytelling.
3. **Stiff characters & low acting emotion:** Rigid box figures standing straight with simple vertical bounce (`abs(sin)`), barely moving arms/heads/bodies, no real choreography, camera drama, or story beat tied to every lyric phrase.
4. **Slow camera & flat pacing:** Gentle linear pans over 4–6 seconds per shot with no beat-synced cuts, whip-pans, macro close-ups, dolly-ins, emotional reveals, or dynamic 3D lyric entrance/exit synced to vocal syllables.
5. **Giant flat unstyled text slapped behind objects:** Single blocky word floating high in the frame (overlapping Ferris wheel in `s2`, blocked by lanterns in `s3`, clipped edges in `s1`/`s5`, zero beveled 3D material/shadow/glow).

## 3. Tomorrow's Recommended Direction (Pick One Before Rendering!)
1. **First re-study `DhUbwPHo29Q` frame-by-frame** (already downloaded in Mac scratch dir `/Users/hardikpanchal/.gemini/antigravity-cli/brain/0facb641-84ac-4e05-9b29-2bfec3f2b19f/scratch/` — inspect framing, camera speed, lighting contrast, scene density, prop count, lyric-to-action choreography, cut rhythm).
2. **Dramatically raise visual bar (prototype 1 killer 5-second hero shot FIRST, do NOT batch 5 empty scenes):**
   - Option A: **Stylized Cinematic Blender 3D / Voxel-Diorama v2** — rich multi-layered Indian street/rooftop/monsoon/train/bazaar sets (dense props, wet reflective streets, neon/warm practical lights, depth-of-field, compositor Glare/Bloom, animated articulated characters, beat-synced camera cuts every 1.2–2.2s, full-line stylized 3D Hindi lyric choreography).
   - Option B: **Wan2GP / AI Video-to-Video or I2V keyframe pipeline** on RTX 3060 (check VRAM/speed) paired with crisp kinetic Devanagari lyrics in HyperFrames/Remotion — far more emotional/cinematic acting than hand-coded cube rigs.
   - Option C: **Hybrid Cinema** — rich stylized 3D/AI backgrounds + kinetic 3D/typography lyric acting + beat-reactive camera/glow/particle cuts.
3. **Also revisit song energy & catchiness:** Listen to `SONG_HI_202.mp3` & `SONG_HI_203.mp3` — decide whether to generate a punchier, more memorable hook/chorus before committing to a full lyrical video.

## 4. Key Paths & Environment Rules
- **Remote host:** `hardik@manjaro.local` (`RTX 3060 12GB`, `/home` 29G free — always render frames to `/tmp` and clean up).
- **Cron safety:** Wrap every GPU job in `gpu.sh` or `music/runmusic.sh`; verify `crontab -l | grep -c keepwarm` prints `1` after exit.
- **No-publish / No-copyright rules:** Never publish without explicit owner approval per video; never touch blocked accounts (`PuranVaani`, personal LinkedIn, personal IG `nerdyboy928`/`nordyboy928`); never use `~/Music` commercial Bollywood MP3s for public uploads.
- **Mac artifacts:**
  - `outputs/lyric_songs/LYRIC-004_TeraMeraPyaar.mp4`
  - `outputs/lyric_songs/SONG_HI_202.mp3`, `SONG_HI_203.mp3`
  - `outputs/lyric_songs/HANDOVER_LYRIC004.md` (this file)
  - Inspection frames in `/Users/hardikpanchal/.gemini/antigravity-cli/brain/0facb641-84ac-4e05-9b29-2bfec3f2b19f/scratch/lyric004_inspect/`
- **Remote artifacts:**
  - `~/hermes-workspace/video-factory/HANDOVER_LYRIC004.md` (synced copy)
  - `~/hermes-workspace/video-factory/jobs/lyric-004-voxel/` (`build_lyric004_sculta.py`, `render_lyric004.py`, `sculta_scenes/`, `music/out/`, `LYRIC-004_TeraMeraPyaar.mp4`)
  - `~/hermes-workspace/video-factory/jobs/mac-explainers/{ai-ledger-loud,branded,projects,scripts,videos}/`
  - Prior handovers: `HANDOVER.md`, `HANDOVER_LYRIC003.md`
- **Other open follow-ups:**
  - Swap OmniVoice (`CC-BY-NC`) to commercial-OK voice before monetizing the 10 existing AI Ledger Shorts.
  - Fix the 2 minor `hyperframes check` errors (`1e/0w`) on Mac Top-20 reels `07-DM10t_LyZta` and `20-DT-x2eeiMJt` if revisiting that batch.
