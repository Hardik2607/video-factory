# Handover: LYRIC-003 "Tiny Town" lyric video (25 Dec 2026)

Hand-off for the Antigravity agent (agy). Read it all before you change anything.

## 1. Goal

Make a 20–25 s vertical (1080×1920) **story lyric video** for Instagram Reels and YouTube Shorts.

- **Look:** a **miniature model town** in the "Tiny People" style: small, realistic-proportioned people, a busy, detailed town, and tilt-shift blur.
- **Pacing:** the song sets the pace. **Each lyric line is one big visual event in the town**, and the words are part of the world (painted on the road, on umbrella tops, in a flower bed).
- **Reference:** the owner liked a voxel lyric video on Instagram, `instagram.com/p/DhUbwPHo29Q`. What carries over is a continuous camera journey with the lyrics built into the world.

The owner said: "we need to make the lyrical videos... like I have shared". Lyric videos are the priority now. Don't drift into tooling or physics experiments.

## 2. Hard rules (non-negotiable)

**Publishing and accounts**
- **Never publish or post anything.** Publishing happens only after the owner explicitly approves. Pilot approval is not publish approval, and praise is not approval.
- Never post to PuranVaani, puran.vaani, personal LinkedIn or personal Instagram.
- The owner's Instagram is **view-only**: no likes, follows, comments or DMs. Close tabs after use. Never solve CAPTCHAs.

**Rights and content**
- **Music must be owned or licensed.** No commercial songs.
- The current lyrics are original (written by Claude), and the music is generated locally with ACE-Step, which is fine for commercial use.
- Don't recreate existing characters, brands or games. No LEGO: the figures are our own design.

**Machine and resources**
- **Local only.** Use no cloud services without asking.
- Ask before downloading any model or asset. State its name, source and size.
- **One heavy GPU job at a time** (the GPU is an RTX 3060 12 GB). Always wrap GPU jobs in `gpu.sh` (see section 6).
- Stop only the processes you started, by PID. No `pkill -f`.
- Don't touch the nifty50 cron.

**Files and secrets**
- Never print keys. Keys live in `~/.hermes/.env`.
- `cp` is aliased to interactive, so use `command cp -f`. The shell is zsh, so quote globs.
- After a video is delivered, delete its render frames. Permanent deletions of anything else need the owner's yes.

**Working with the owner**
- The owner approves audio before it's mixed into video.
- Send the owner an approval question at the end of each step. Don't chain big steps unasked.
- **Rejected approaches (do not propose again):**
  - Keyframe stills turned into video clips with image-to-video.
  - Flat puppet characters.
  - Swapping between separate pose meshes. It caused figures to "rapidly shrink and grow". This has been fixed with shape keys.

## 3. Current state

| Step | Status |
|---|---|
| Character style | **Done.** The owner picked **C "Tiny People"** from 4 options (`world/styles/STYLE_SHEET.jpg`). |
| Detailed town | **Done.** Built by `world/styles/miniature.py`; stills in `world/styles/TINY_TOWN.jpg`. |
| Motion test | **Done.** Smooth shape-key walk, cars, cloth bunting in wind, rigid-body oranges and an HDRI sky (`world/styles/minianim.py`). A full-resolution clip exists only for the *old, rejected* walk (`MINI_TEST_3s.mp4`). The fixed walk was checked at low resolution only. |
| Song | **2 candidate takes sent to the owner. Waiting for the owner to pick C_101 or C_110.** |
| Lyric video | **Not started.** |

### Lyrics (original)

```
[Verse]   This little town goes grey without you
          Rain on the rooftops, cold and blue
[Chorus]  But when you smile the sun breaks through
          And every flower blooms for you
```

### Song takes

All files are in `jobs/lyric-003-tinytown/music/`.

- 32 takes have been generated: `A_*`, `B_*` and `C_*`, each with a `*_vox.wav` (vocals only) and a `*_words.json` (Whisper words).
- Only **C_101** and **C_110** sing all 4 lines in order.
- The previews `SONG_C_101.mp3` and `SONG_C_110.mp3` (in the job folder) are trimmed to start 8.5 s into the song and run 24 s.

Line start times (seconds in the full wav), from Whisper. Whisper tends to start each line too early, so refine them with the vocal-volume onset (threshold 0.12 of max).

| Take | Line 1 | Line 2 | Line 3 | Line 4 |
|---|---|---|---|---|
| C_101 | 10.0 | 14.8 | 19.7 | 23.5 |
| C_110 | 10.4 | 14.8 | 21.1 | 26.5 |

For C_101, the vocals are active roughly 10.25–15.0 s, 15.5–24 s and 26–30 s. Always check the vocal envelope as well: Whisper has invented lines over silent parts before.

Song settings: ACE-Step 1.5 in Wan2GP, 96 bpm, 40 s. The style prompt is "sweet acoustic pop, ukulele, acoustic guitar, light hand claps, glockenspiel, soft female lead vocal...".

## 4. Planned video

About 23 s of video. Video time 0 = song time ~8.5 s, so the timeline starts 1.5 s before line 1.

| Line | Town event | Where the words go |
|---|---|---|
| 1. "This little town goes grey without you" | The town is desaturated and still, with overcast light and slow walkers. | Painted on the road like street markings, appearing word by word as the camera glides over. |
| 2. "Rain on the rooftops, cold and blue" | Rain particles fall, umbrellas pop open across the crowd, puddles form, and the light turns blue. | Each word on the top of an umbrella seen from above. |
| 3. "But when you smile the sun breaks through" | The clouds part and a sun shaft sweeps across the town. Colour floods back building by building (animate the materials from grey to colour), umbrellas close and the bunting lights up. | On rooftops or the plaza tiles, lit up as the light passes. |
| 4. "And every flower blooms for you" | Flowers burst everywhere (balcony boxes, planters, petals in the air), pigeons fly up and people look up. | Grown as a flower bed in the plaza. End on a rising camera with a warm fade. |

**Camera:** one continuous high-angle drift through the town, with tilt-shift depth of field and no hard cuts. If a cut is unavoidable, hide it inside a whip or a rise.

**Words:** sync each word to the song using the onset-refined times. Word-pop helpers already exist in `jobs/lyric-002-story/film.py` and can be reused: `word()`, `sign_words()`, `pop_in()`, `light_up()` and `glow()`.

## 5. Code map

All paths are relative to `~/hermes-workspace/video-factory/`.

| Path | What it is |
|---|---|
| `world/core.py` | Geometry and light helpers: `reset, mat, mesh, loft, tube, box, cyl, rock, group, place, world, sun, camera, setup, shoot`. Everything is built in code. |
| `world/props.py` | Street props (`street_lamp, bench, tree, car, delivery_van, cafe_table, chair, hydrant, mailbox, cat, dog`...), built in metres. Scale them by `M = 1/1.7` in our units. |
| `world/styles/charstyles.py` | The 4-style character test. The `tiny` style is the chosen one. |
| `world/styles/miniature.py` | **The town and the people.** Units: 1.0 = one person (~1.7 m). Key functions: `person()`, `walker()` (a smooth walk using one joined mesh plus a "stride" shape key), `mover()`, `shophouse()`, `dirtwall()`, `span()` (cloth bunting), `stall()`, `bike()`, `scooter()`, `fountain()`, `town()`, and `VIEWS` (wide, market, street). Running it directly renders stills. |
| `world/styles/miniature_v1_still.py` | A backup of the stills-only version. |
| `world/styles/minianim.py` | Animation test: HDRI lighting with a light-blue sky shown to the camera, keyframed movers, a cloth modifier with wind, rigid-body oranges, and a camera drift with a track-to target. Usage: `blender -b -P minianim.py -- FRAMEDIR [view] [frames]`. With `TEST=1` it renders at 35 % size and 6 samples. |
| `world/assets/hdri/sky_partly_cloudy_2k.hdr` | The sky image from Poly Haven (CC0), with `SOURCE.txt`. |
| `jobs/lyric-003-tinytown/` | This job: `music/` (takes plus `sep.py` for Demucs, `asr.py` for Whisper, `runmusic.sh`), `gpu.sh`, `assets/` (ArchivoBlack and Cormorant fonts). |
| `jobs/lyric-002-story/` | The previous lyric video ("Coming Home"): `film.py` (shot structure, word helpers, compositor glow) and `finish.sh` (frames to MP4, crossfades, song mix with loudnorm -14). **Copy its structure.** |

## 6. How to run things

**Any GPU job: wrap it in `gpu.sh`**

```
cd ~/hermes-workspace/video-factory/jobs/lyric-003-tinytown
./gpu.sh blender -b -P <script.py> -- <args>
```

`gpu.sh` pauses the Ollama keep-warm cron and unloads the Ollama models, runs the command, then restores the crontab exactly and prints `CRON_RESTORED_EXACT`. After any crash, check that `crontab -l | grep -c keepwarm` prints `1`.

**Music**

```
bash music/runmusic.sh
```

This reads `music/tasks_music.json`. The outputs in `music/out/` are named in task order.

**Vocal checks**

```
python3 music/sep.py X.wav
~/vishal/Wan2GP/env_uv/bin/python music/asr.py X_vox.wav
```

`sep.py` runs Demucs on the system python3 and uses soundfile for audio files (torchaudio.load is broken here). `asr.py` runs Whisper turbo on the CPU.

**Rendering**

- Engine: Blender 5.3.1, at `/usr/bin/blender`, using EEVEE.
- Speed: about 8–13 s per full-resolution frame for the town at 32 samples with motion blur. A 23 s video (690 frames) is roughly 2–2.5 h.
- Render frames to the tmpfs scratch area (it saves SSD wear), then encode with ffmpeg: `libx264 -crf 18 -pix_fmt yuv420p`.

## 7. Gotchas (all learned the hard way)

**Miniature look and lighting**
- **Get the miniature look through the aperture, not the geometry.** Keep the town at full scale and use `fstop × 0.025`. Scaling the town down broke the physics.
- With only the HDRI, the sky looks dark navy and the plaza is overexposed. The fix is in `minianim.py`: light from the HDRI at 0.55, a separate light-blue background for camera rays (Light Path "Is Camera Ray"), and a sun at 3.0.

**Blender 5 API**
- To give an empty a wind field, use `bpy.ops.object.effector_add(type="WIND")`. Setting `obj.field` on a hand-made empty gives `None`.
- Use `bpy.context.temp_override(...)` for `rigidbody.object_add` and `object.join`.
- Rigid-body objects need their origin at their own centre. Build them at (0,0,0), then set `.location`.
- Before deleting objects inside a `group()` block, remove them from `CTX["made"]`. `drop()` does this. If you skip it, you get "StructRNA of type Object has been removed".
- Don't shade cylinders smooth when they have big flat caps: they render as domes.
- Fonts loaded with `bpy.data.fonts.load` must be reloaded after `reset()`.
- Compositor in Blender 5: `scene.compositing_node_group`. The Glare node's type value is "Fog Glow".

**Animation and physics**
- A neat stack of rigid bodies stays put. Spawn objects loosely, or tilt their support, if you want them to tumble.
- Walkers in the plaza use `clear_heading()` so their paths avoid the fountain. Do the same for any new obstacle.

**Tools**
- ffmpeg `drawtext` failed with label text in this shell. Use PIL for labels and contact sheets.

## 8. Next steps (in order)

1. **Get the owner's pick of C_101 or C_110.** Don't build before this.
2. Refine the word start times for the chosen take (vocal onset with Whisper words). Save them as `music/<take>_words_refined.json`.
3. Write `jobs/lyric-003-tinytown/film.py`. Import `miniature` for the town. Then add, by video time:
   - the grey-to-colour material animation,
   - rain (particles) and umbrellas opening,
   - the sun sweep,
   - flower bursts,
   - the 3D lyric words,
   - one continuous camera path.
4. Render a **low-res preview** first (`TEST=1`, every 2nd frame) and show it to the owner before the full render.
5. Do the full render. Then write `finish.sh` to mix the song, using `-ss 8.5` and loudnorm -14, and output `LYRIC-003_TinyTown.mp4` plus a phone copy.
6. Check the result: duration, loudness, freezedetect and a contact sheet. Then delete the frames and send the video to the owner. **Don't publish.**

## 9. Other open items (not urgent)

- The owner hasn't picked a town flavour: the current European style, or an Indian look (auto-rickshaws, a chai stall, Hindi signs). Ask before building more town assets.
- The close shots show tiny faceless figures. Simple faces could be added for close-ups.
- LYRIC-002 "Coming Home" is done and waiting for feedback. Its known flaw is that a street lamp overlaps the city signs.
