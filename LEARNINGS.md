# Learnings (read before EVERY video; obey every rule)
Rules distilled from reviewer feedback. Newest at the bottom. Each rule is one imperative line + the slug it came from.
Hermes: when feedback arrives, add/merge a rule here; never delete a rule unless the reviewer says so.

## Content
- Never compare a 2023 model with a 2026 model as if it were the same thing: models change every few months. Old incidents (e.g. the 2023 Avianca fake cases) are the story/hook only, never a data point. Compare only models tested on the same day with the same prompts, and put the test date on screen ("tested 9 Dec 2026"). (from qwen-comparison, 2026-12-09)
- Test with fresh questions the models can't have read about: famous examples (Varghese, strawberry) are now in their training data and on the web, so they test memory, not behaviour. Verify invented names really don't exist before using them. (from qwen-comparison)
- Always say whether an answer came from the model alone or from an app with web search on; they are different things and the difference is often the real story. (from qwen-comparison)
- Go deeper than the 3-min pilot: every chapter needs at least one concrete detail the viewer didn't know (a number with its context, a named study or case, a real example shown on screen, or a live test result), not just the general idea. Prefer 8–12 min with a real experiment over a short overview. (from why-does-chatgpt-lie, 2026-12-09: "introduce more details")

## Visuals
- AI Ledger videos use the directed-card template (brand/LEDGER_TEMPLATE.md, bin/ledger_build.py). Direction rules: eased motion with anticipation/follow-through, ONE bright focal glow, ONE slow camera push-in, a sound on every big move. The payoff must be a REAL picture (FLUX.2-klein-4B), never a blob. Blender headline-3D was rejected 18 Dec as amateur. (from vid-002)
- Hook = a curious question to the viewer + "Let me show you!", in a natural, excited tone; only the last line must be a statement. The user rejected a plain statement opening and audible hiss/static (18 Dec, vid-002).
- Audio must not feel flat: lively voice (tts_omnivoice.py --expr 0.5, the default), presence EQ + compression, and an original music bed (bin/music_bed.py) ducked under the voice with its drop on the payoff (18 Dec, vid-002 v3).
- Default AI Ledger voice = Farfiles narrator (bin/vo_build.py, --ref farfiles). The teen clone at 186 wpm felt flat and too fast. Narrate one sentence per take with real pauses, and get the user's OK on the voice-only file BEFORE making the video (18 Dec).
- Audio must not feel flat: lively voice (`--expr 0.5`), presence EQ + compression, and an original music bed ducked under the voice with its drop on the payoff (18 Dec, vid-002 v3).
- Source labels must be human-readable and specific to the fact on screen: "<who> <what> · <year>" (e.g. "OpenAI SimpleQA study · 2024", "Anthropic research · 2025"). Never a bare domain like "arxiv.org"; full URLs go in the caption, not on screen. (from why-do-llms-hallucinate)

## Audio / pacing
- (2026-12-17, user) AI Ledger VOICE = OmniVoice clone of brand/voice/ledger_ref.wav (designed "male, teenager, moderate pitch, indian accent", seed 1504). Make narration ONLY with `python3 $VF/bin/tts_omnivoice.py script.txt out.wav --check` (needs docker container omnivoice-studio-gpu running: `docker start omnivoice-studio-gpu`). Do not use Kokoro/edge-tts/Qwen3/Chatterbox for AI Ledger any more. Licence: OmniVoice model is CC-BY-NC; the user knows and chose it — still flag it in the approval message before any publish.
- (2026-12-17, user) Lines must END AS STATEMENTS. The user rejected a take because the last line "But what if... it jumps to the next one?" sounded like a question: OmniVoice raises pitch on "?" and trailing "...". Use firm endings ("This tool fixes that. When one runs dry, it simply jumps to the next one."). `--check` prints whether the ending pitch falls; re-take or rewrite if it RISES.
- (2026-12-17) Generate the WHOLE narration as one text (natural flow), conversational wording (contractions, "Okay, so..."). Whisper-check product names: one take said "clode code" for Claude Code. Re-take below 0.95 match; try --seed 2, 3 for alternatives.
- The screen must never be still for more than 1.5 s: keep a slow camera drift/push on every scene, an idle-moving mascot, and a new visual beat every 2–3 s. Ep1 was still for 105 of 235 s (45%) and the reviewer called it "very slow-paced" even though the narration was 169 wpm. (from why-does-chatgpt-lie, 2026-12-09)
- Use real scene changes (new page, camera move to a new area, cut) every 5–8 s; never draw a whole chapter on one static page. Ep1 had 0 hard scene changes in 3:55. (from why-does-chatgpt-lie)
- Drawing/writing animations max 0.6 s; punch-in zooms on the key word of each sentence; chapter gaps 0.6 s, not 1.6 s. (from why-does-chatgpt-lie)
- Check before review: `ffmpeg -vf freezedetect=n=0.003:d=1.5` must report under 10% of runtime still. (from why-does-chatgpt-lie)
- No camera wobble, sway, constant drift or punch-in zooms: the reviewer found them distracting (35b-on-12gb, 2026-12-10). Keep the frame steady; get movement from content instead (new drawings, text, bars, terminal lines every 2–3 s, mascot idle/lipsync, real scene cuts). If freezedetect is over 10% with a steady camera, add content beats, never camera motion. This overrides the "slow camera drift/push" and "punch-in zooms" advice above. (from 35b-on-12gb)

- (2026-12-17, research on reels the user shared) The AI reels that get views (e.g. 144k) have NO mascot: a big headline hook in the first second + a clean 3D motion graphic (dark floor, one accent colour, hard camera cut every beat, bold 2-colour headline that changes with each sentence). Reference build (PRIVATE study copy, NEVER publish): jobs/study-ailution-limit/ (beats.json → Blender scene.py → post.py). The fox format looked "meh"/stiff to the user. Ask the user which format a new video uses if the job does not say.

## Publishing

## Text & labels
- Never uppercase model names: write GPT-4o, o1, o3 exactly as their makers do (uppercased "GPT-4O" reads as "GPT-40"). Write `onscreen`/labels in the case you want shown; the template no longer forces uppercase. (from why-do-llms-hallucinate)
- Mascot = the blue robot "Ledger" at brand/mascot/svg (36 expression×pose drawings). NEVER use brand/character/ledger-buddy.svg or bub.svg (old, rejected characters). 35b-on-12gb v1/v2 wrongly used ledger-buddy.svg and the reviewer caught it. (2026-12-10)
- Typing foley (key clicks per character) is annoying: no key-click sounds on terminal typing. Keep foley quiet under the narration. (35b-on-12gb, 2026-12-10)
- Real screenshots/footage must stay on screen ≥4 s; a streamed chat answer needs ~8–10 s to be readable. Cut detail rather than rush the real footage; viewers found the 7-min detailed cut boring. (35b-on-12gb, 2026-12-10)
- (2026-12-10, why-ai-gives-different-answers) Reviewer: "video pace is slow" at Kokoro speed 1.0 with 1.4–2.6 s gaps. Default now: speed 1.12, lead 0.5, gaps 0.3 within a chapter / 1.0 before a chapter card, ~1.2 s only after a real-result hold. Keep real screens ≥ 4 s by scene length, not by long silences.
- 19 Dec: voice v2 approved (VID-010 "take I"). Per-sentence takes sounded like reading lines; the old chain sounded harsh (7-8 dB too much at 2.5-8 kHz); cutting at Whisper word ends chopped every last word. Use bin/vo_flow.py: one whole take, Hanks-style pauses, energy-based word ends + room tone, matched EQ.
