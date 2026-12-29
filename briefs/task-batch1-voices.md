TASK (from the user via Claude, 2026-12-18): AI Ledger batch 1, the 9 episodes after the approved pilot VID-002. STAGE 1 ONLY: script + sources + voice. Unattended run.

The pilot VID-002 is APPROVED (jobs/vid-002-v3, final v3d). It is the quality bar. The user's rule: the voice-only file must be approved by the user BEFORE any video is made. So this run stops after the voices.

HARD RULES (override the skill's auto-publish step 7b):
- DO NOT publish, schedule or upload anything. No `vf.py publish`, no Zernio.
- Do NOT build videos in this run. No HyperFrames render, no Blender, no FLUX.
- Do not download models/weights/assets. Do not stop or modify other processes or cron jobs. Do not touch jobs/study-ailution-limit.
- Never uppercase model names. Do not name private people. No `<` or `>` in any text meant for YouTube.

EPISODES (in this order): VID-006 GPUs, VID-010 agents vs chatbots, VID-016 token, VID-020 hallucinates, VID-024 context window, VID-030 MCP, VID-034 RAG, VID-038 quantization, VID-042 vibe coding.
Source material: jobs/ledger-60/scripts_batch1_fox_v2.md (facts, sources, validation) + briefs/AI_Ledger_Batch_1_Revision_Instructions.md (per-episode rows). The fox/room staging in those files is OBSOLETE; only the facts and sources carry over.

FOR EACH EPISODE, make jobs/vid-0NN-<short-slug>/ with:
1. script.txt in the PILOT STYLE (read jobs/vid-002-v3/script.txt and brand/LEDGER_TEMPLATE.md):
   - 60 to 80 words, 6 to 9 short sentences, plain spoken English, contractions.
   - Line 1: a curious QUESTION to the viewer, then a one-line tease, then "Let me show you!".
   - Middle: one concrete mechanism, one "Here's the clever part." twist.
   - Last line: a short STATEMENT callback (no question, no "right?"), so the video can loop.
2. SOURCES.md: URL, access date, the claim each source supports. Verify every claim; drop any claim you can't source.
3. vo.wav: `python3 bin/vo_build.py jobs/<dir>/script.txt jobs/<dir>/vo.wav` (Farfiles narrator is the default). It must print "all sentences word-perfect". If not, reword the failing sentence and run it again (do not just change seeds). OmniVoice must be up: `curl -s localhost:3900/health`; if down, `docker start omnivoice-studio-gpu`.
4. vo_listen.mp3: the same voice with the standard chain, for the user to listen to:
   ffmpeg -y -i vo.wav -af "aresample=48000,highpass=f=70,afftdn=nr=12:nf=-42:tn=1,lowpass=f=12000,equalizer=f=180:t=q:w=1:g=1.5,equalizer=f=3500:t=q:w=1.2:g=2.5,acompressor=threshold=-20dB:ratio=3:attack=5:release=90:makeup=2,loudnorm=I=-16:TP=-1.5" -c:a libmp3lame -b:a 192k vo_listen.mp3
5. STATUS.md: "awaiting voice approval", the duration, words/min and any problems.

Whisper must run on CPU (`CUDA_VISIBLE_DEVICES=`), the GPU is busy.

FINISH: write jobs/ledger-60/BATCH1_VOICES.md with a table: episode, folder, first line of the script, duration, word-perfect yes/no, blockers. Final status: "awaiting voice approval".
