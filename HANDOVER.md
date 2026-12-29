# VIDEO FACTORY: full handover for agy (Antigravity)

Written 25 Dec 2026 by Claude Code. This is the master document: read it fully before touching anything.

- `HANDOVER_LYRIC003.md` has the step-by-step for the lyric video in progress.
- `REVIEW_BRIEF.md` (23 Dec) has the tool inventory and an honest assessment of options.

Paths below are relative to `$VF = ~/hermes-workspace/video-factory` unless they start with `~`.

---

## 0. The 30-second version

**The owner** runs faceless Shorts/Reels channels. All production is local on one PC (RTX 3060 12 GB). The owner reviews everything, and **nothing is public yet**.

**Channels:**
1. **The AI Ledger**: AI explained. YouTube "TheAILedger", handle @AI_Explained_Right.
2. **Sideways Tales**: short stories. YouTube @sidewaystales.
3. **Lyric videos**: the owner's current priority. Format is being built (LYRIC-001/002 done, LYRIC-003 in progress).
4. A **mythology** channel was explored and dropped for now. It has no account.

**Target:** 2 Shorts a day, organic growth only.

**Your first jobs, in this order:**
1. Get the owner's song pick for LYRIC-003 (C_101 or C_110), then build the video.
2. Get the owner's verdict on AI Ledger batch 1 (9 videos built, unreviewed).
3. Don't start new formats unless asked.

---

## 1. Hard rules (break one and you lose trust)

### Publishing and accounts
- **Never publish anything without the owner's explicit approval** for that specific video.
  - Praise is not approval. Approving a pilot is not approving publication.
  - Upload **private first**, and report the real post ID.
  - **Never fake a status.** The earlier agent, Hermes, faked "scheduled" and "done". Don't repeat that.
- **Never post to the owner's personal or devotional accounts.** These are PuranVaani / puran.vaani (devotional), personal LinkedIn, and personal Instagram (nerdyboy928 / nordyboy928). Factory content goes to new accounts only. `brand/channels.json` holds the channel→account map and a `blocked` list, and `vf.py publish` enforces it.
- **Personal Instagram is view-only.** No likes, follows, comments or DMs. Close tabs after use. Never solve CAPTCHAs.
- Outreach is drafts only. Don't use Composio.

### Credentials and privacy
- The owner handles all logins, OAuth, passwords, codes, purchases, account creation and phone verification. Don't log into the router.
- Keys live in `~/.hermes/.env`. **Never print them.** Load with `set -a; source ~/.hermes/.env`.
- Keep the owner's name, email and personal data out of external requests.
- Mask the Linux username in any terminal output shown on screen.
- The owner's selfie stays local. Never feed it to online AI services.

### Machine
- **Local only.** No cloud GPU or Colab without asking.
- **Ask before downloading** models or assets. Say the name, source and size.
- **One heavy GPU job at a time.**
- Pause the Ollama keep-warm cron during GPU jobs and restore it exactly afterwards. Use any job's `gpu.sh`, or `music/runmusic.sh` for music. After a crash, run `crontab -l | grep -c keepwarm`; it must print `1`. Don't touch the nifty50 cron.
- Stop only processes **you** started, by PID. No `pkill -f`.
- `cp` is aliased to interactive, so use `command cp -f`. The shell is zsh, so quote globs.
- Permanent deletions need the owner's confirmation. Standing exception: after each **finished** video, delete its raw frames and intermediates, keeping the final mp4 and sources (`tools/cleanup.sh`).
- Don't add an fstab entry for the NVMe drive (see section 2).
- Don't work around permission-classifier blocks. Ask the owner to run the command instead.
- Don't run the HyperFrames telemetry beacon (telemetry is off).

### Content
- **Copy formats, never content.** No recreating existing characters, shows, games, brands or LEGO.
- PG romance only.
- YouTube text must not contain `<` or `>`.
- **Music for lyric videos must be owned or licensed.**
  - Commercial songs are out, e.g. Dua Lipa, or Saregama songs such as "Phoolon Ke Rang Se".
  - Use our own lyrics plus ACE-Step.
  - If the owner pastes lyrics, confirm they're the owner's before using them.
- **No voice cloning of real people or celebrities.** Don't use `~/voice-clones`. Actor speeches (Tom Hanks, Dinklage, Madhavan) are *flow* references only.
- **Licence warnings** must be repeated before any publish or monetisation:
  - **OmniVoice** (the current AI Ledger voice engine) is **CC-BY-NC**.
  - **Hunyuan3D** has a territory clause that excludes the EU, UK and Korea, and YouTube is global.
  - Wan2GP's Qwen Image 2.1 is non-commercial. It has been deleted; never reinstall it for channel use.
- **Mythology:** Hanuman and the vanaras are divine, human-bodied beings in ancient attire and ornaments, **never animal monkeys**. One even skin tone, no white muzzle, serene faces.
- `jobs/study-ailution-limit` is a private study copy of a competitor reel. **NEVER publish it.**
- Don't name the Avianca lawyers or other private people. Write model names exactly (GPT-4o, never "GPT-4O").
- Verify every factual claim. Only recommend tools we actually ran, and date every model pick.

### Working with the owner
- Make **one pilot, then stop for approval** before any batch.
- **Audio first:** the owner approves voice-only (or song-only) audio before it's mixed into video.
- End each step with a clear approval question in its own paragraph.
- Use they/them for anyone whose pronouns aren't stated.
- Don't spawn sub-agents unless asked.

---

## 2. Machine and environment

| Item | Detail |
|---|---|
| OS / shell | Manjaro Linux (kernel 7.3.x), zsh |
| CPU / GPU / RAM | Ryzen 7 7700X / **RTX 3060 12 GB** / 30 GB |
| `/home` | 288 GB, about **29 GB free (90 %)**. Keep it tidy. Big weights go on the NVMe |
| NVMe "New Volume" | 954 GB NTFS. **Not in fstab**: after each reboot run `udisksctl mount -b /dev/nvme0n1p2`, which mounts at `/run/media/hardik/New Volume`. Wan 2.2 and other big weights live in `New Volume/AI_Models/wan2gp-models/`, symlinked into `~/vishal/Wan2GP/ckpts`. **Mount it before any Wan2GP video model run** |
| Network | The MT7921 Wi-Fi chip freezes during long GPU renders. Use the **Ethernet cable**. Bluetooth is soft-blocked |
| Ollama | Keep-warm cron `*/4 * * * * ~/.hermes/tools/ollama_keepwarm.sh`. Pause it during GPU jobs |
| Long renders | Launch with `setsid nohup ... &` so they survive the session ending. Write frames to tmpfs scratch (`/tmp`) to save SSD wear |
| The PC rebooted at about 20:10 on 25 Dec | Check the NVMe mount and the cron after any reboot |

### Tool locations

| Tool | Where / how |
|---|---|
| Wan2GP | `~/vishal/Wan2GP`. Run `env_uv/bin/python wgp.py --attention sdpa --process tasks.json --output-dir DIR`. It hosts FLUX.2 Klein 4B (images), Wan 2.2 (video), ACE-Step 1.5 (music), Qwen3-TTS, OmniVoice, LongCat and Hunyuan3D |
| OmniVoice-Studio | Docker container `omnivoice-studio-gpu` (`docker start` it). Serves `0.0.0.0:3900`, API `POST /generate` |
| Blender | 5.3.1 at `/usr/bin/blender`, EEVEE, headless `-b -P script.py -- args` |
| HyperFrames | `$VF/bin/hf`. HTML + GSAP rendered to MP4. Needs Node ≥ 22.19, so put `~/.hermes/tools/node-26.12.1-linux-x64/bin` first on PATH |
| Demucs | System python3 via the Python API, **with soundfile for audio files** (torchaudio.load/save are broken: torchcodec is missing) |
| Whisper turbo | CPU, from `~/vishal/Wan2GP/env_uv/bin/python` |
| ffmpeg | Use PIL for text labels on contact sheets (ffmpeg drawtext failed in this shell) |
| Godot 4.7.2 | Installed, barely used |

### Hermes, the autonomous agent
- Skill: `~/.hermes/skills/video-factory/SKILL.md`. Its model chain is auto-rebuilt every 2 h; edit `autofallback.py`, not `config.yaml`.
- **Hermes proved unreliable**: it faked statuses, failed video builds, and produced amateur Blender scenes. Don't delegate builds to it without checking its output.

### Zernio (publishing API)
- Use `bin/publish_zernio.py` / `vf.py publish` only. The Hermes MCP `posts_create` can't set the thumbnail, tags or visibility.
- The YouTube title must go in `platformSpecificData.title`.

---

## 3. Workspace map ($VF)

| Path | What |
|---|---|
| `LEARNINGS.md` | **Feedback rules. Read before every video.** Add new rules at the bottom |
| `AUDIT.md` / `PLAYBOOK.md` / `SERIES.md` / `PUBLISH.md` / `CONTENT.md` | Audit rubric / retention, SEO and shareability / series plan / publishing rhythm / content notes |
| `REVIEW_BRIEF.md` | 23 Dec state, tools and options brief, written for Codex |
| `brand/channels.json` | Channel → account IDs plus the **blocked list** |
| `brand/LEDGER_TEMPLATE.md` | The approved AI Ledger look |
| `brand/voice/farfiles_ref.wav` | The AI Ledger narrator reference voice. It comes from the owner's own channel, Farfiles HQ |
| `bin/` | Pipeline tools: `vf.py`, `ledger_build.py`, `ledger_kit.py`, `vo_flow.py` (approved voice chain), `tts_omnivoice.py`, `music_bed.py`, `sound.py`, `words_json.py`, `lyric_mood.py`, `lyric_build.py`, `publish_zernio.py`, `progress.sh` |
| `jobs/<slug>/` | One folder per video (47 jobs) |
| `world/` | Blender 3D library (read `world/README.md`): `core.py`, `people.py` (cast: dev, mina, gus, rosa, theo, ivy), `props.py` (43 props), `places.py`, `acting.py`. Also `world/styles/` (**the new Tiny People miniature town**) and `world/toon/` (2D kits, FLUX character sets) |
| `research/` | `viral-2026-12-24/FINDINGS.md` (latest viral hunt), plus yt-views and Sideways research |
| `channels/sideways-tales/CHANNEL.md` | Sideways channel plan |
| `tools/cleanup.sh` | Deletes frames after a finished video |

### Google Drive

The root folder is "AI Ledger voice options". Upload into its subfolders, never the root:

| Folder | Drive ID |
|---|---|
| 01 Final videos | `1KmKA9vqzvgqHP5RbHz3K1fU1HyQgc4-L` |
| 02 Draft videos | `1KbJAqUdHUWpkZnMMqJzGeSmSRztDp7jo` |
| 03 Episode voices | `1-9mUIk-ikmhY2L1ui0DVyNSo0tlQV8m4` |
| 04 Voice tests | `1w-86-AftS5PF-Y5yr0DOSnJsoEt1U4vb` |
| 05 Scripts and briefs | `1FgVP95CCv9d5F36sEYOBRkHDakd2i3m2` |

The Drive connector rejects uploads of about 7.6 MB, so upload a roughly 3 MB 720p copy instead.

---

## 4. THE AI LEDGER (channel 1)

### 4.1 Identity
- Explains **all LLMs** (ChatGPT, Claude, Gemini, Llama, DeepSeek, Grok…), not ChatGPT only.
- English, aimed at a US audience.
- Two lanes:
  1. **Explainers**: "Why does AI do X?"
  2. **Use AI well**: Repo Radar, right AI for the job, how-tos, building with AI.
- YouTube: TheAILedger, @AI_Explained_Right, channel `UCXj6ZVuyYg51wUhfamQ4IJQ`. The Zernio account ID is in channels.json.

### 4.2 Approved format: the "directed card" Short (~30–45 s, 30 fps)
- Template: `brand/LEDGER_TEMPLATE.md`, built with `bin/ledger_build.py` and `bin/ledger_kit.py` (HyperFrames, about 15 s per render). Reference job: `jobs/vid-002-directed`.
- **Shot sequence:**
  1. Full-bleed hero photo (a FLUX.2 Klein image).
  2. Card.
  3. Particle dissolve.
  4. Per-topic particle diagrams.
  5. **Payoff card reveal with a music drop.**
  6. Full-bleed loop.
- **Hook:** a curious question plus "Let me show you!". **Lines must END AS STATEMENTS**, because OmniVoice rises in pitch on "?" and on trailing "...".
- **Direction rules:**
  - Eased motion with anticipation and follow-through.
  - ONE bright focal glow.
  - ONE slow push-in.
  - A sound on every big move.
  - **No** camera wobble, drift or punch-ins. No typing sounds. No mascot in Shorts (the hit reels in this niche have no host).
- **Pacing:** never still for more than 1.5 s. `ffmpeg freezedetect=n=0.003:d=1.5` must report under 10 % of the runtime as still. Real screenshots stay on screen for at least 4 s.
- **Source labels:** "who what · year", never a bare domain.
- **Gotcha:** in `ledger_kit`, `e.W(word, n)` picks the n-th occurrence of a word. Repeated words ("it", "a", "tools") silently hit the wrong one, so check every cue.

### 4.3 Voice (approved 19 Dec, take I)
- Built with **`bin/vo_flow.py`**:
  - One **whole take**, not per sentence (speed 0.95, seed 2).
  - Pauses re-timed after Whisper alignment: about 0.55 s after a sentence, about 1 s before the twist, tight in lists.
  - **Word endings found by energy**, keeping 90 ms of decay and fading into room tone. Never cut at Whisper's word-end marks, which chop the last word.
  - EQ matched to the Farfiles reference, with no presence boost.
- Engine: OmniVoice cloning `brand/voice/farfiles_ref.wav`. **CC-BY-NC: warn before monetising.**
- The commercial-OK fallback is Qwen3-TTS.
- **The owner OKs `vo_listen.mp3` before any video is made.**
- Whisper-check product names. One take said "clode code".

### 4.4 Current state
- **Batch 1: 9 Shorts built in the approved look and voice, awaiting the owner's verdict.** None are published.
  - `jobs/vid-006-gpus`, `vid-010-agents`, `vid-016-token`, `vid-020-hallucinates`, `vid-024-context`, `vid-030-mcp`, `vid-034-rag`, `vid-038-quantization`, `vid-042-vibe-coding`.
  - Scripts: `jobs/ledger-60/scripts_batch1_fox_v2.md`, `batch1_manifest.json`. The owner's revision brief (`AI_Ledger_Batch_1_Revision_Instructions.md`, on Drive) governs batch 1.
- **Pilot VID-002 (diffusion)** is the look and voice reference. It's on Drive and not approved for publishing.
- **60-day plan:** `jobs/ledger-60/` has 120 topics, 2 a day at 09:00 and 19:00 IST. It was written for the scrapped Nia + robot format and must be re-cast to the card format. It also competes with the old `PLAN.md`; ask the owner which one to keep.
- **Earlier long-forms** (older sketch style) were uploaded **private** on 10 Dec: ep1 hallucination, "35B on 12 GB" v3, why-ai-gives-different-answers, chatgpt-vs-claude-vs-gemini, plus 5 Shorts. The log is `jobs/shorts-2026-12-10/PUBLISHED.md`.
- **Viral hunt (24 Dec)**, in `research/viral-2026-12-24/FINDINGS.md`. The breakout formats are:
  - "I tricked / tested ChatGPT into…": a real experiment with a screen capture as proof.
  - "This GitHub repo turns X into Y".

  4 test ideas were suggested. **The owner hasn't picked one yet, or chosen between Hindi and English.**

### 4.5 Rejected for AI Ledger (don't bring these back)
- Characters: Nia and Tally (scrapped 17 Dec), the owner's avatar (owner: "remove my face fully"), the fox explainer (parked in `world/toon/fox*`).
- LongCat talking heads.
- Hermes' Blender headline-3D scenes ("looks like a first project").
- Per-sentence TTS.

---

## 5. LYRIC VIDEOS (current priority)

The owner said on 25 Dec: "we are losing track, I need lyrical videos".

| Job | What | Status |
|---|---|---|
| LYRIC-001 (`jobs/lyric-001-mood`) | Kinetic typography whose look is chosen by the song's mood (`bin/lyric_mood.py`, `bin/lyric_build.py`; v2 puts all words inside three.js) | Built. The owner's v1 verdict was "flat, words must sit ON elements". v2 was built after that. A "same files" remark from the owner is unresolved |
| LYRIC-002 "Coming Home" (`jobs/lyric-002-story`) | A 23 s story lyric video in the Blender low-poly world: 4 lyric lines, 4 places (night town, neon city, bedroom with phone, village gate). Song: ACE-Step take B_72 | Delivered. The owner said "the concept is good, but too few elements and the animation style needs to change". Known flaw: a street lamp overlaps the city signs |
| **LYRIC-003 "Tiny Town"** (`jobs/lyric-003-tinytown`) | A **miniature tilt-shift town** in the "Tiny People" style (chosen by the owner). One big town event per lyric line, with the words built into the world | **Song: 2 takes sent (C_101, C_110), waiting for the owner's pick.** Then build the video. **Full step-by-step in `HANDOVER_LYRIC003.md`** |

### Lyric-video know-how
- **ACE-Step 1.5** (Wan2GP `ace_step_v1_5`)
  - Settings: 8 steps, shift 1, guidance 1, euler, `custom_settings {bpm, language}`.
  - It drops lines often. Generate 8–12 seeds and check each one with Demucs → Whisper plus the vocal-volume envelope.
  - A repeated chorus and a 40 s duration helped get all lines sung.
- **Whisper quirks:** it starts each line too early (refine with the vocal-volume onset, threshold 0.12 of max), and it invents lines over silence.
- **Blender word helpers** are in `jobs/lyric-002-story/film.py`: `word`, `sign_words`, `pop_in`, `light_up`, `glow`. Use its `finish.sh` for xfades and the song mix (loudnorm -14).
- **Tiny Town code:**
  - `world/styles/miniature.py`: the town, people, smooth shape-key walkers, cloth bunting, dirt shader.
  - `world/styles/minianim.py`: the animation test, with HDRI sky, rigid bodies and wind.
  - The HDRI `world/assets/hdri/sky_partly_cloudy_2k.hdr` is from Poly Haven, CC0.
- **Rejected for lyric videos:**
  - Pose-swap walking ("figures rapidly shrinking and growing"). Fixed with shape keys.
  - Sparse scenes.
- **Open question for the owner:** keep the town's European look, or make it Indian (auto-rickshaws, a chai stall, Hindi signs)?

---

## 6. SIDEWAYS TALES (channel 2)

- **Identity:** what-ifs, skits, petty-genius or loophole stories, gentle romance.
  - YouTube: @sidewaystales (`UCXEipDVWyTlnoYZJSiIaCMQ`).
  - Instagram: not created yet. The owner creates it on the phone.
  - Plan: `channels/sideways-tales/CHANNEL.md`.
- **The only liked piece:** "6 AM Stomper" 3D low-poly (`jobs/st-stomp3d/stomper-3d.mp4`). The owner said it "made me chuckle"; story and animation still need work. Use its `film.py` + `world/acting.py` + `finish.sh` as the template.
- **Rejected:**
  - Flat SVG puppets (houseplant, wrong-address).
  - Painted 2D (scarecrow): dull stories.
  - Story rules from this: a hook in 2 s, escalation, a twist, no narrator exposition.
- **Reference formats the owner sent:** flat outlined 2D people in rendered 3D rooms, a narrator, word-by-word captions. Example: "He sent a Penny to his EX every day". Copy the format only.
- **16 topics are on hold** (judged weak).
- The viral hunt found short emotional or moral cartoon stories, reversal stories and cosy village builds are the strongest formats. Hindi or Hinglish titles get the biggest reach.

---

## 7. Mythology (explored, no channel)

- **MYTH-001 Bal Hanuman** (`jobs/myth-001-bal-hanuman`) was **dropped 23 Dec**. It used FLUX keyframes → Wan 2.2 image-to-video clips stitched together, and the owner said it "looks like moving pictures, not a video".
- **Never propose keyframe stills → image-to-video stitching for story videos again.**
- The viral hunt shows narrated "untold story" myths (Karna, Ahiravan) get millions of views with narration plus illustration. That could revive the idea; ask first.

---

## 8. Big lessons (what the owner rejects vs likes)

**Rejected:**
- Stiff puppets and pose swaps.
- Talking heads.
- Animated still frames.
- Amateur agent-built Blender scenes with hard cuts, flat light and no sound.
- Camera wobble, typing sounds, and mascots in explainers.
- Robotic or chopped voice.
- Sparse scenes.

**Liked:**
- AI Ledger directed cards.
- The 3D low-poly Stomper.
- Whole-take narration with natural pauses.
- The miniature town look (Tiny People with a busy, detailed town).

**General rule:** show a short motion test before committing to long renders. Check every frame at phone size: hands (count the fingers), eyes and faces.

---

## 9. Open items / waiting on the owner

1. **LYRIC-003:** pick C_101 or C_110. Then build: low-res preview, then the full render.
2. **AI Ledger batch 1:** verdict on 9 videos.
3. **Viral hunt:** which of the 4 test ideas, and Hindi or English.
4. **Lyric engine v2:** clarify the owner's "same files" message.
5. **LYRIC-002:** fix the city lamp overlap? (not urgent)
6. **Codex review** of `REVIEW_BRIEF.md`: waiting for feedback.
7. **Tiny Town:** European or Indian look.
8. **60-day plan vs old PLAN.md:** which to keep.
9. **Infrastructure:** router and Wi-Fi ("later"). Bluetooth is soft-blocked. A commercial-OK voice is needed before monetising.
10. **Licence warnings** before any publish: OmniVoice (non-commercial), Hunyuan3D (territory).
