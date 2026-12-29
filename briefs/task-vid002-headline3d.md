TASK (from the user via Claude, 2026-12-17): produce ONE AI Ledger Short — VID-002 Diffusion — in the HEADLINE-3D format. Unattended run.

HARD RULES (override the skill's auto-publish step 7b):
- DO NOT publish, schedule or upload anything. No `vf.py publish`, no Zernio. Stop at "awaiting review".
- Do not touch jobs/study-ailution-limit (private study copy) except to READ it as the technical reference.
- Do not download models/weights/assets. Use what is installed. If something is missing, write it as a blocker and continue with a labelled alternative.
- One heavy GPU job at a time. Do not stop or modify other processes or cron jobs.

READ FIRST:
1. briefs/AI_Ledger_Batch_1_Revision_Instructions.md — VID-002 row (script facts, validation, labels) and section 4 (verification, source log). Its timeline section 3 (fox room) is REPLACED by the headline-3D format below; the user chose this format today.
2. LEARNINGS.md — especially the 2026-12-17 lines (voice tool, statement endings, headline-3D format).
3. jobs/study-ailution-limit/ README.md, beats.json, scene.py, post.py — the working Blender + post pipeline to adapt (do not copy its content, only the technique).

FORMAT (headline-3D, 25–35 s, 1080x1920, 30 fps, H.264 + AAC):
- Second 0–1: big bold headline hook on screen immediately (2-colour Roboto Black, like post.py), e.g. "This static becomes an AI picture."
- A clean 3D motion graphic in Blender/EEVEE: dark floor, one accent colour, hard camera cut on every narration beat, a new visual every 2–4 s. No mascot, no fox, no human face, no camera wobble, no typing sounds.
- Visual idea: a screen/tile of pure noise that denoises in stages into a simple picture. Use REAL denoising intermediates if you can produce them locally with installed tools (record model, seed and step count in the source log); otherwise label the stages "illustrative". Label step counts "illustrative, not universal" as the brief says.
- Headline text changes with each sentence; captions orange active-word, synced to the final audio word timestamps; keep text inside Shorts safe margins.
- End on the punchline "Very organized static." then subtle "AI Ledger" branding.

VOICE: `python3 bin/tts_omnivoice.py jobs/<slug>/script.txt jobs/<slug>/vo.wav --check` (start the server with `docker start omnivoice-studio-gpu` if /health fails; it should already be running). One continuous narration, conversational, every line ending as a statement. Re-take (--seed 2, 3) if match < 0.95, a product name is wrong, or the ending pitch RISES. Word timings from Whisper on the final take.

FACTS: verify every claim against the brief's sources (Hugging Face diffusion course etc.), write jobs/<slug>/SOURCES.md (URL, access date, claim supported). Avoid "every AI picture". Never invent results.

OUTPUT: jobs/vid-002-diffusion/ with script.txt, vo.wav, words.json, scene/post scripts, final.mp4, a phone copy final_phone.mp4 (crf 23–24, under 8 MB), cover.jpg, SOURCES.md, and REPORT.md (what you did, checks run: freezedetect, Whisper caption match, resolution/duration, blockers). Watch frames at phone size before finishing. Keep frames until the user approves (don't delete).

Finish with a short report and the status "awaiting review".
