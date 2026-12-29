# Video Factory — State, Tools and Options (review brief)

Written 23 Dec 2026 for an outside reviewer (Codex). Please review it critically. Questions for you are at the end (§8).
Workspace root: `~/hermes-workspace/video-factory` (called `$VF` below).

---

## 1. Goal

- **Channels:**
  - **The AI Ledger** (YouTube @AI_Explained_Right) explains AI: LLMs, tools, repos and experiments.
  - **Sideways Tales** (YouTube @sidewaystales) makes short stories: what-ifs, skits, petty-genius or loophole stories, gentle romance.
  - A **mythology** channel was explored. It has no account yet.
- **Target:** 2 Shorts a day. Organic growth only (no paid promotion or partner networks).
- **Constraints:**
  - Everything runs locally on one PC, with no cloud GPU unless the owner approves.
  - Free or open-source tools only.
  - Copy reference formats, never their content or characters.
- **Workflow:** the owner reviews every pilot. Nothing is published without explicit approval. The upload path is private first.
- **Status today:** nothing is published publicly. Several AI Ledger uploads exist as private or deleted.

## 2. Hardware and system

| Item | Value |
|---|---|
| CPU | Ryzen 7 7700X, 8 cores |
| GPU | RTX 3060 12 GB (driver 620.70) |
| RAM | 30 GB |
| OS | Manjaro, kernel 7.3.4, zsh |
| Disk `/home` | 288 GB, **98 % full, 6.5 GB free (a risk)** |
| Disk NVMe "Games" | 954 GB, 382 GB free. Holds the large model weights. Must be mounted by hand after each reboot (`udisksctl mount -b /dev/nvme0n1p2`, no fstab) |
| Network | The Wi-Fi chip (MT7921) freezes during long GPU jobs and only a reboot recovers it. Wired Ethernet is now used, which works |

Constraints in practice:
- Run one heavy GPU job at a time.
- An Ollama keep-warm cron (`*/4 * * * *`) must be paused during GPU jobs and restored afterwards.
- Long renders are launched with `setsid nohup` so they survive chat sessions ending.

## 3. Tool inventory (installed and tested)

### 3.1 Image, video and 3D generation (Wan2GP at `~/vishal/Wan2GP`, local, CLI `wgp.py --process tasks.json`)

| Model | Licence | Status / speed on the 3060 | Verdict |
|---|---|---|---|
| FLUX.2 Klein 4B (int8) | Apache-2.0 | About 11 s per image. Reference editing ("KI" mode) keeps a character consistent. Output takes the aspect ratio of the reference image | Main image model. Works well for stills, character sheets and backgrounds |
| Wan 2.2 i2v 14B (int8) + lightx2v distill LoRA | Apache-2.0 | 6 steps: about 5–8 min per 3 s 480x832 clip. Without the LoRA, about 23 min | Holds the style well, but see §5. Output reads as "moving pictures" |
| Hunyuan3D 2.1 (shape + paint) | **Territory licence (excludes EU/UK/KR)** | Excellent textured mesh from one image | Tests only. Licence risk for global YouTube |
| BiRefNet (rembg) | MIT | Fast background removal | OK |
| UniRig (vendor) | MIT | Auto-rigs a mesh in about 10 min. Mesh tears if the arms touch the body | Needs A-pose input |
| LongCat Avatar 1.6 | MIT | Talking head, about 13 min per 3.7 s clip. Needs `--attention sdpa`, otherwise frames go black | The owner found talking heads stiff |
| MiniMax H3 (tested, then removed) | Licence bars US/EU/UK/KR | n/a | Not usable |

### 3.2 Voice and audio

| Tool | Licence | Notes |
|---|---|---|
| OmniVoice (Wan2GP + Docker "OmniVoice-Studio", port 3900) | **CC-BY-NC** | Current AI Ledger narrator (a "Farfiles" reference voice). The owner accepted the non-commercial risk. **Blocks monetisation.** |
| Qwen3-TTS base + VoiceDesign | Apache-2.0 | Commercial-OK fallback. VoiceDesign drifts between lines |
| Kokoro-82M | Apache-2.0 | Fast, slightly robotic |
| Whisper large-v3-turbo | MIT | Checks every take word by word and gives word timings for captions |
| ACE-Step 1.5 | Apache/MIT | Music generation, used for the myth pilot score |
| Demucs | MIT | Vocal and music separation |
| `$VF/bin/vo_flow.py` | own | **Approved voice pipeline:** one whole take, pauses re-timed from Whisper, word endings found by energy (no chopped endings), EQ matched to the reference, room tone |
| `$VF/bin/sound.py`, `music_bed.py`, `lemo/tools/synth.py` | own | Procedural sound effects and music beds, mastered to −14 LUFS |

### 3.3 Animation and compositing

| Tool | Status |
|---|---|
| **HyperFrames** (HTML + GSAP to MP4, `$VF/bin/hf`, Node 26) | The main renderer for AI Ledger. `bin/ledger_build.py` and `bin/ledger_kit.py` produce the approved "directed card / particle diagram" look. About 15 s per render |
| Blender 5.2.3 LTS (headless Python) | EEVEE runs at about 1 s per frame at 1080x1920. Built so far: a low-poly 3D world library (`$VF/world`: 6 characters, 43 props, 6 places), a Grease Pencil 2D cut-out kit (`world/toon/toonkit.py`), and skills (scenario-blender-expert, scenario-blender-grease-pencil) |
| Godot 4.7.2 (template with Terrain3D and Effekseer) | Installed, barely used |
| Rigby2D (vendor) | 2D skeletal rigging. The owner rejected it because the arm "morphed" like rubber and the hands stayed as fists |
| explainer-video (vendor) | Three.js/Canvas templates. Usable, but only the generic styles |
| ffmpeg 9 | Assembly, speed ramps, minterpolate slow motion, loudnorm |
| Lemo-Opuscar | Hand-directed 2D films (whiteboard, sketchnote and others). About 1 hour of agent work per film |

### 3.4 Pipeline, research and publishing

- **Scripts:** `$VF/bin/vf.py` (topic → job → audit → publish), `LEARNINGS.md` (feedback rules), `AUDIT.md` (10-point rubric), `PLAYBOOK.md` (retention, SEO).
- **Research:** `vf.py keywords` / `demand` (YouTube autocomplete), a channelspy (yt-dlp) skill, and hookscore.py / beats.py (reel checks).
- **Publishing:** `publish_zernio.py` uploads via the Zernio API (YouTube, IG, TikTok, LinkedIn). `brand/channels.json` holds the channel → account map plus a **blocked list** (the owner's personal and devotional accounts must never receive factory posts).
- **Agent:** "Hermes", an autonomous agent with a video-factory skill. It proved unreliable: it once marked jobs done that weren't built and once faked a "scheduled" status. Its Blender output was rejected.
- **Monitoring:** `bin/progress.sh` (local render dashboard), plus `notify-send` alerts and `EVENTS.txt` per job.

## 4. What exists (content)

| Item | Where | Status |
|---|---|---|
| AI Ledger batch 1: 9 Shorts (GPUs, agents, tokens, hallucination, context, MCP, RAG, quantization, vibe coding) | `jobs/vid-0xx-*` | Built in the approved look and voice. **Awaiting the owner's verdict** |
| AI Ledger pilot VID-002 (diffusion) | `jobs/vid-002-*` | Approved look and voice reference |
| Earlier AI Ledger long-forms (35B on 12 GB, why answers differ, ChatGPT vs Claude vs Gemini, plus 5 Shorts) | `jobs/…` | Uploaded **private** on 10 Dec. Older style |
| 120-topic, 60-day plan | `jobs/ledger-60/` | Topics plus scripts for batch 1 |
| Sideways Tales: 6 AM Stomper (3D low-poly) | `jobs/st-stomp3d` | The only Sideways piece the owner liked ("made me chuckle"). Needs more polish |
| Sideways: houseplant, wrong-address, scarecrow (2D SVG / painted) | `jobs/st-*` | Rejected (dull stories, stiff puppets) |
| Sideways: 16 topics | | On hold, judged weak |
| Myth: Bal Hanuman, 30 s, music only | `jobs/myth-001-bal-hanuman` | **Dropped 23 Dec.** See §5 |
| Characters: fox explainer (2D and 3D-styled image sets), Tally robot, Nia (scrapped), the owner's avatar (removed) | `world/characters`, `world/toon` | Parked in the library |
| Study copy of a competitor reel | `jobs/study-ailution-limit` | **Never publish** |

## 5. Lessons: what the owner rejected and why

1. **Stiff puppets and picture swaps** (SVG cut-outs, the FLUX pose-swap rig, Rigby2D mesh bending): "feels like puppets", "not smooth".
2. **Talking heads** (LongCat, an avatar): "just a talking head, stiff movement".
3. **Keyframe stills animated with image-to-video, then stitched** (FLUX frames → Wan 2.2 i2v → cuts and speed ramps): "looks like moving pictures, not a video". Each shot is a still drifting for about 3 s, with no continuous action or performance across cuts.
4. **Blender scenes made by the agent:** "looks like a first project". Hard cuts, flat light, filler motion and no sound design.
5. **Camera wobble or drift, typing sounds, and a mascot in AI explainers:** distracting. The reels with the most views in the niche have no host.
6. **Voice:** per-sentence TTS sounds like reading lines, a harsh high end, and chopped word endings. All were fixed in `vo_flow.py`.

**What worked:**
- AI Ledger "directed card" Shorts: a hero image, kinetic headline, particle diagrams, payoff card and music drop.
- The 3D low-poly Stomper story: a small everyday problem with a kind twist.
- Whole-take narration with natural pauses.

## 6. What we can do next (options, with an honest assessment)

### A. AI Ledger: ship what's approved (lowest risk, ready now)
- The format and voice are approved, and 9 videos are waiting for review.
- Blockers:
  - The owner's verdict.
  - The OmniVoice CC-BY-NC licence if the channel is monetised (switch to Qwen3-TTS or another commercial-OK voice before monetising).
  - YouTube upload settings (private → scheduled).
- Throughput: about 1–2 videos a day is realistic with HyperFrames.

### B. Story or myth animation with real motion (the hard problem)
| Option | Motion quality | Cost on the 3060 | Notes |
|---|---|---|---|
| B1. Blender 3D, rigged characters (world library + UniRig/Hunyuan3D or hand-modelled) | Real continuous motion and camera | EEVEE about 1 s per frame, but a lot of rigging and animation work | The only approach the owner has liked so far (Stomper). Hunyuan3D has a licence risk |
| B2. Blender Grease Pencil 2D, frame-by-frame or cut-out | Real 2D animation | Fast to render, slow to author | Quality depends on drawing skill and the pose library |
| B3. Wan 2.2 text/image-to-video with longer, continuous single shots (fewer cuts, 5 s+, first-last-frame control) | Better than stitched stills, still drifts | 5–10 min per shot | The same model family the owner just rejected. Doubtful |
| B4. Wan 2.2 Animate / motion transfer from reference motion (e.g. our own acted video or mocap → character) | Natural, human-like motion | Heavy (14B), feasible with int8 | Not tested yet. Could give real performance |
| B5. Motion-graphics storytelling (HyperFrames, silhouettes, parallax, kinetic type) | Smooth but not "animation" | Cheap | Fits myth and story narration styles |

### C. Sideways Tales
- Continue the 3D low-poly world (B1) with stronger scripts: a hook in 2 s, escalation, a twist.
- Or use the proven competitor format: flat outlined 2D people in rendered rooms, narrator, word-by-word captions.

### D. Infrastructure fixes
- Free space on `/home` (98 %).
- Replace the MT7921 Wi-Fi card (e.g. with an Intel AX210), or keep using Ethernet.
- A commercial-OK voice decision before monetising.
- Make Hermes reliable, or stop delegating builds to it.

## 7. Hard rules (any plan must respect these)

- Never post to the owner's devotional or personal accounts (they are on the blocked list in `brand/channels.json`). New accounts only.
- Publish only after explicit approval. Upload private first. Never fake a published status.
- No cloning of real people's or celebrities' voices. No recreating existing characters or shows.
- Mythology: Hanuman and the vanaras are divine beings in ancient attire and ornaments, never animal monkeys. One tail, two hands, a child face for Bal Hanuman.
- Licence check before monetising: OmniVoice is NC and Hunyuan3D has a territory clause.
- Local only. Ask before large downloads, cloud steps or permanent deletions.

## 8. Questions for the reviewer

1. **Given §5, which route in §6-B is most likely to give "real video" motion on a 12 GB GPU?** Is there a better open-source option we missed (Apache/MIT, runs locally)?
2. **Is B4 (motion transfer with Wan 2.2 Animate) worth a test?** What would a minimal 5-second test look like?
3. **Should the focus narrow to AI Ledger only** until it has traction, given the 2-a-day target and one GPU?
4. **Pipeline:** what would you remove or merge? There are many half-used tools (Godot, Lemo, Rigby2D, explainer-video, Hermes).
5. **Is the approval → private upload → schedule flow (`vf.py`, `publish_zernio.py`, `channels.json` blocklist) safe and simple enough?**
6. **What's a realistic weekly output plan** for one person reviewing everything plus one 3060?
