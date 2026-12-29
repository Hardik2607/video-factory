TASK (from the user via Claude, 2026-12-19): AI Ledger batch 1, STAGE 2: build the 9 videos. Unattended run.

The user APPROVED all 9 voices (19 Dec). Each job folder already has the final voice: vo.wav (48 kHz, finished), vo_listen.mp3, vo_flow.json. Do NOT regenerate, re-time, speed up or re-process any voice. Do NOT edit script.txt (the voice matches it word for word).

QUALITY BAR: jobs/vid-002-v4/ (approved pilot visuals + new voice). Read brand/LEDGER_TEMPLATE.md and jobs/vid-002-v4/build_v3.py first. Each episode needs the same level: a hook visual that shows the question in the first second, one clear mechanism visual, the "Here's the clever part." twist beat, a real payoff picture, music bed with its drop on the payoff, captions, end card. Each episode must look different (its own visuals for its topic), not the pilot re-skinned.

EPISODES (in this order): vid-006-gpus, vid-010-agents, vid-016-token, vid-020-hallucinates, vid-024-context, vid-030-mcp, vid-034-rag, vid-038-quantization, vid-042-vibe-coding.

FOR EACH EPISODE:
1. words.json from vo.wav (Whisper on CPU, snippet in jobs/vid-002-directed/README.md). Voice timing includes real pauses; key every beat to words.json.
2. Visual assets. Payoff picture: FLUX.2-klein-4B via the gen/run.sh pattern (4 options, pick the one that reads at phone size). Diagrams/charts as PNG. Label anything simulated "ILLUSTRATIVE". Numbers on screen must match the narration and appear exactly when spoken.
3. Build with bin/ledger_build.py (video.json), or a per-episode build script copied from jobs/vid-002-v4/build_v3.py when the episode needs custom motion. The voice is mixed with ONLY aresample (no denoise, gate, EQ, presence boost).
4. LOOK at sheet.jpg/contact frames around every beat change. Fix overlaps, text outside margins, unreadable images, caption/visual timing.
5. Checks: Whisper on final_phone.mp4 matches script.txt >= 0.95; final_phone.mp4 < 8 MB; loudness about -14 LUFS.
6. STATUS.md: "awaiting video review", duration, checks, any problems.

HARD RULES:
- DO NOT publish, schedule or upload anything. No `vf.py publish`, no Zernio. Final status is "awaiting video review".
- No camera wobble, no typing sounds, no static/hiss noise. Start the video ON the question.
- Never uppercase model names. Do not name private people (VID-020: never name the lawyers). No `<` or `>` in any text meant for YouTube.
- Do not download models/weights/assets. Do not stop or modify other processes or cron jobs. Do not touch jobs/study-ailution-limit.
- One heavy GPU job at a time (FLUX, renders). Whisper on CPU (`CUDA_VISIBLE_DEVICES=`).
- If an episode is blocked, write the blocker in its STATUS.md and move to the next.

FINISH: write jobs/ledger-60/BATCH1_VIDEOS.md: a table with episode, folder, duration, Whisper match, size, problems. Final status: "awaiting video review".
