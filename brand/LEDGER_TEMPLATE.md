# AI Ledger "directed card" template (default format since 18 Dec 2026)

Reference video: `jobs/vid-002-directed/` (approved quality bar: copy its files as the starting point).
**Approved quality bar (19 Dec): `jobs/vid-002-v4/` (pilot v3d visuals + flowing voice). Its `build_v3.py` shows the full recipe: custom hook visual, music bed with the drop on the payoff, sidechain ducking, captions from words.json.**
**Batch builds (19 Dec): use `bin/ledger_kit.py` with a per-episode `jobs/<slug>/build.py` (see jobs/vid-006-gpus/build.py). Word timings: `bin/words_json.py`.**
Builder: `python3 bin/ledger_build.py jobs/<slug>`, which writes `final.mp4`, `final_phone.mp4` (< 8 MB) and `sheet.jpg`.
Render takes ~15 s. Never hand-edit `jobs/<slug>/hf/index.html`; it is regenerated on every build. Change `video.json` instead.

## Why it looks good (do not break these)
The builder bakes in the four direction rules:
1. Eased motion with anticipation and follow-through.
2. ONE bright focal glow behind the card.
3. ONE slow camera push-in for the whole video.
4. A sound on every big move (whoosh, pop, ticks, riser + impact, chime; all synthesised, no licences).

You only write content. Do not add extra spinning rings, filler motion, hard 3D cuts or typing sounds.

## Steps (per video)
1. `script.txt`: 5–7 short spoken sentences, ~22–30 s.
   - Line 1 is the hook: a curious QUESTION to the viewer about something they have seen ("Ever wondered what's happening behind that loading screen, when you ask AI for an image?").
   - Line 2 is a short excited promise ("Let me show you!").
   - A `?` is fine in the hook. Only the LAST line must end as a statement (no `?`, no `...`).
   - Use natural, spoken words ("clean that noise away", "just static"), not textbook phrasing.
   - Avoid a sentence ending right before a word that starts with a vowel sound of a similar word (e.g. "picture. Image" was heard as "picture dodge").
2. Voice: `/usr/bin/python3 bin/vo_flow.py jobs/<slug>/script.txt jobs/<slug>` (see "Default narrator voice" below). Never atempo, never re-process vo.wav. The user approves vo_listen.mp3 before any video.
3. `words.json`: Whisper word timings on CPU. Copy the snippet from `jobs/vid-002-directed/README.md`.
4. Visual assets in the job folder:
   - **The payoff picture is a REAL image**, made with FLUX.2-klein-4B (commercial OK). Copy `jobs/vid-002-directed/gen/` (`run.sh` + `tasks_img.json`), change the prompt and seeds, generate 4 options, and pick the one that reads at phone size.
   - Optional image sequence (e.g. a process from rough to finished): write a small `make_*.py` like `jobs/vid-002-directed/make_steps.py` that outputs numbered frames.
   - Any other stills (charts, diagrams, screenshots you are allowed to use): PNG/JPG, square-ish, at least 820 px.
5. `video.json`: one beat per narration sentence. `t` = start time of that sentence's first word in `words.json`.
6. Build, then LOOK at `sheet.jpg` and at frames around every beat change before reporting.

## video.json schema
```json
{
  "accent": "#37e0a0",                      // brand green; keep
  "vo": "vo.wav", "words": "words.json",
  "lead": 0.35, "tail": 1.8,                // silence before the voice / end-card time after it
  "seq": {"dir": "steps", "pattern": "step_{:02d}.jpg", "count": 31,
          "shimmer": "noise_{}.jpg", "shimmer_count": 6},   // optional image sequence + animated "static"
  "beats": [
    {"t": 0.0,
     "head": ["White line", "green line"],  // headline, max ~18 chars per line, changes every beat
     "card": {"shimmer": true}              // card content, ONE of:
                                            //   {"shimmer": true}  moving static from seq.shimmer
                                            //   {"shimmer": true, "loading": {"text": "Generating image...", "to": 37}}
                                            //       fake loading screen over the card; it lifts like a curtain on the next beat (great for hooks)
                                            //   {"seq": [from, to], "over": [t0, t1], "ease": "power2.inOut"}
                                            //   {"img": "file.png", "pixelated": false, "zoom": 1.12}
     ,"glow": 0.25,                         // 0..1 focal glow; rise it toward the payoff
     "chip": "Stable Diffusion",            // optional pill (product name, key number), pops with a sound
     "typed": {"label": "PROMPT", "text": "..."},           // optional typed pill (silent)
     "counter": {"label": "STEP", "from": 10, "to": 24, "of": 30, "note": "ILLUSTRATIVE - ..."},  // optional counter + bar + ticks
     "reveal": 21.75                        // optional: flash + glow bloom + riser/impact at this voice time (the payoff word)
    }
  ],
  "end": {"text": "THE AI LEDGER", "sub": "Follow for more"}
}
```
Rules:
- Exactly one beat has `reveal`, on the punchline word.
- Glow rises across the video.
- Don't put a `chip`, `typed` and `counter` in the same beat.
- Label anything simulated "ILLUSTRATIVE".
- Captions are automatic: groups of up to 4 words, with the active word in green.

## Audio
vo.wav from vo_flow.py is FINAL: the builder leaves it untouched when vo_flow.json exists (a denoise/gate would chop word endings again). Any custom build script must mix the voice with only `aresample=48000` (see jobs/vid-002-v4/build_v3.py). Keep SFX quiet; do not raise SFX gains.

## Checks before "awaiting review"
- `sheet.jpg` + frames around each beat change: no overlaps, text inside margins, the picture readable at phone size.
- Whisper on `final_phone.mp4` matches the script at 0.95 or better. Loudness is about -14 LUFS (the builder does this).
- `final_phone.mp4` is under 8 MB.
- Never publish. Status is "awaiting review".

## Comparison format (split screen)
Reference: `jobs/cmp-001-directed-vs-described/build_split.py`. Top = better version, bottom = worse version, trimmed clips lined up with the narration, red/green chips on the spoken faults/fixes, vertical side labels revealed on their words, centre caption band, CTA pill.
- Be honest about what differs. Never claim "same model" unless it was.
- Element ids must be unique: chips and caption groups once clashed and showed old captions.
- If the CTA promises something ("I will break down the 4 rules"), add that follow-up video to topics.md the same day.

## Audio energy (18 Dec, user said V3 audio felt flat)
- Voice: `bin/tts_omnivoice.py` now uses class_temperature 0.5 by default (`--expr`). This gives about 2x the pitch movement (14 vs 6.5 semitones) with the same timbre and correct words. Above 0.7 it starts getting words wrong.
- (OBSOLETE 19 Dec: the old denoise + 3.5 kHz presence chain sounded harsh. vo_flow.py's matched EQ replaces it.)
- Music: `bin/music_bed.py out.wav --dur D --drop T --build B`. Original synthesised bed; its drop lands on the payoff. Mix at volume 0.30 with sidechain ducking under the voice (see jobs/vid-002-v3/build_v3.py). Never use unlicensed music.

## Default narrator voice (18 Dec 2026)
- The Farfiles HQ narrator (the user's own channel; the user says the voice came from a free open-source voice library). Clean ref: `brand/voice/farfiles_ref.wav` + `.txt` (music removed with Demucs).
- Build: `/usr/bin/python3 bin/vo_flow.py script.txt <job dir>` -> vo.wav (48 kHz final), vo_listen.mp3, vo_flow.json. One whole take at speed 0.95, actor-rhythm pauses (sentence 0.42 s, question 0.5, "!" 0.6, comma 0.12, long 0.85 s beat before "Here's the clever part"), full word endings, room tone, EQ matched to the Farfiles narrator. About 145 words/min. bin/vo_build.py is retired.
- Send the voice-only file for approval before mixing. Licence: OmniVoice output is CC-BY-NC; warn before monetising.
