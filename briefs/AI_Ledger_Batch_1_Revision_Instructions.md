# AI Ledger — Batch 1 revision and production instructions
(Local copy of the user's Drive file 1wnQ61mVXYAabZP1IcmBtjV994dhfex_t, copied 2026-12-17. The Drive file is the source of truth and is read-only.)

> OVERRIDES since this brief was written (user decisions, 2026-12-17) — these win over the text below:
> - Voice: NOT "Fox Voice B" any more. Use bin/tts_omnivoice.py (OmniVoice clone of brand/voice/ledger_ref.wav,
>   designed as "male, teenager, moderate pitch, indian accent"). See LEARNINGS.md → Audio.
> - Lines must end as statements (no rising "what if...?" endings) unless a real question is intended.
> - Format for the next video: see the job's own instructions (fox room format vs headline-first 3D) — ask if unclear.

**For Claude | 10 fox explainer episodes | Revision brief**

## 1. Objective and scope

Read the existing Google Doc "AI Ledger – fox scripts batch 1 (10 episodes)" (https://docs.google.com/document/d/1HmsbyvH5w-xyxQ8AxysRSLvWyIE3W6Zswy_QKMB_uXY/edit) and apply the changes below. Preserve the episode IDs, topic order, character identity, and original punchlines where they remain accurate. This is a revision brief, not a request to redesign the studio. Keep the source document and existing production assets intact; save revised scripts as a new version and record changes by episode ID.

Use the approved `fox-explainer-v3` structure, Fox Voice B, and the existing study room. Inspect the existing `fox-explainer-v4-intro-outro.mp4` reference before deciding whether to reuse its intro/outro; it is present in the folder but this brief does not establish that it is approved or visually verified. No Nia/robot dialogue or human face in this batch. Do not introduce a new character, room, or voice.

## 2. Episode-specific script and visual changes

| Episode | Required script revision | Blender / HyperFrames direction | Validation |
|---|---|---|---|
| VID-002 — Diffusion | Hook: "This static can turn into an AI picture. Watch how." Say "Diffusion models like Stable Diffusion can start from random noise. The model learns to remove noise in stages, guided by your prompt." End with "Very organized static." Avoid "every AI picture." | Fox points at noisy monitor; push into a progressive denoising sequence of a fox in a scarf. Label 30 steps as illustrative, not universal. If using real intermediate renders, preserve the seed and actual step count. | https://huggingface.co/learn/diffusion-course/unit1/1 ; distinguish text-to-image diffusion from other image generation approaches. |
| VID-006 — GPUs | "A CPU has a few powerful general-purpose cores. A GPU can perform many operations in parallel. That makes GPUs useful for the huge matrix calculations behind AI." Keep cashier analogy and gamer punchline. | Begin with a brief 3D exploded GPU reveal, then compare checkout lanes and animate matrix multiplication. Avoid claiming CPU processing is exclusively serial or a universal GPU speedup. | https://www.nvidia.com/en-us/glossary/graphics-processing-unit/ ; label lane counters "illustrative, not a benchmark." |
| VID-010 — Agents | Hook: "A chatbot can tell you how to book a trip. An agent can help do it." Explain goal → plan → tool → check → repeat, with permissions and stop conditions. Keep map/driver punchline. | Show a mock itinerary search, tool response, and explicit user approval gate before booking. Use existing v3 loop graphic; label mock interaction "simulation." No actual purchase or booking. | Distinguish typical chatbot and agent workflows rather than absolute categories; a chatbot can also use tools. |
| VID-016 — Tokens | Use "Language models usually process chunks called tokens." State the English estimate as a rough rule, not an exact conversion. | Run a real tokenizer on "Foxes love unbelievable snacks" and animate its actual output; display tokenizer/model name. Animate next-token prediction. If tokenizer is unavailable, mark the split illustrative. | https://platform.openai.com/tokenizer and https://help.openai.com/en/articles/4936856-what-are-tokens-and-how-to-count-them ; verify the actual split before render. |
| VID-020 — Hallucinations | "In 2023, lawyers submitted court documents citing cases that did not exist. A judge imposed sanctions." Explain that likely-sounding text is not necessarily true; use "predicts likely next tokens," not "always writes the most likely words." Keep "Confidence is not a citation." | Document mockup stamped "case not found"; show a source-opening and verification checklist. Avoid lawyer names and fabricated court images. | Confirm Mata v. Avianca, No. 22-cv-1461, June 22, 2023 sanctions order. If a dollar figure is shown, verify $5,000 and its context against the order. |
| VID-024 — Context window | "A model can process only a limited amount of information at once. That is its context window. Apps may trim or summarize older messages." Distinguish context from separate saved memory/retrieval. | Reuse desk analogy. Include prompt, chat, retrieved content and replies as cards; show app-managed trimming or summarizing, not automatic memory loss for every app. | Avoid model-specific capacities unless sourced. Some systems process multimodal tokens as well as text. |
| VID-030 — MCP | Define Model Context Protocol as an open standard introduced by Anthropic in November 2024. Explain client/server connection and tools exposed by a server. "Access depends on the host's permissions and configuration." | Capture a real read-only or harmless Claude-to-Blender MCP demo (e.g. inspect a scene or create a cube in a disposable scene). Use a 3D plug animation followed by authentic screen evidence. Do not show secrets or personal file paths. | https://modelcontextprotocol.io/ and https://www.anthropic.com/news/model-context-protocol ; do not imply every tool is supported or always requires a per-call approval prompt. |
| VID-034 — RAG | Keep open-book analogy. "Retrieve relevant passages, put them into the model's context, then generate an answer. The app can include source references, but retrieval does not guarantee correctness." | Use a small synthetic document with a known fact. Show query, retrieved excerpt, answer and a verifiable source marker. Reuse desk from VID-024. Label actual demo vs mock. | https://arxiv.org/abs/2005.11401 ; verify that RAG means retrieval-augmented generation and that the demo answer matches the source. |
| VID-038 — Quantization | "A seven-billion-parameter model needs roughly 14 GB for 16-bit weights. Four-bit weights are roughly 3.5 GB before overhead; many formats are around 4 GB or more. Lower precision may affect quality." Keep suitcase punchline. | Exploded memory blocks compress from 16 bits to 4. Label "weights only; approximate decimal GB." Show runtime memory separately (cache, activations, overhead); avoid guaranteeing a fit on a 12 GB GPU. | Compute 7e9 × 2 = 14e9 bytes and 7e9 × 0.5 = 3.5e9 bytes. Verify any named model/format before using a real size. |
| VID-042 — Vibe coding | Retain term attribution to Andrej Karpathy in February 2025, after verifying the original post. Explain that quick prototypes still need tests, code review and security checks before deployment. Keep "Vibes to start. Verification… always." | Build a tiny local app (e.g. unit converter) with a real prompt, show one failing edge-case test and the fix. Use recorded evidence and label actual results. No productivity claims or deployment. | Verify original Karpathy post; if inaccessible, omit precise attribution/date rather than invent a source. |

All replacement lines are suggested wording; may be tightened for natural speech while preserving technical meaning. For every episode, save exact verified source URLs, access date, claims supported, and any unresolved facts in a source log. The links above are starting references, not proof. If verification fails, omit or qualify the claim before approval.

## 3. Shared timeline and visual language

Target 25–35 seconds, using final spoken audio as the timing authority. Aim for approximately 60–80 words initially, then fit to measured voice delivery with natural pauses. Do not force a word count or speed up speech unnaturally. A shorter clean episode is better than a rushed one.

- 0–3 s — ROOM: immediate curiosity hook, purposeful fox gesture, concise animated title in the first two seconds. No long logo intro.
- 3–5 s — TRANSITION: camera pushes into monitor; align perspective, color and screen framing so the composition feels continuous.
- 5–27 s — SCREEN: show the concept through a new episode-specific diagram, 3D render or real tool demonstration. Keep the fox in picture-in-picture when it does not obstruct details. A meaningful visual change every 2–4 seconds, not arbitrary flashes.
- 27–35 s — ROOM: camera pulls out, fox reacts or grins, delivers punchline, then subtle AI Ledger branding. End cleanly; optional short CTA only when time allows.

Keep room and fox assets reusable; vary gestures, gaze, framing and insert graphics. Use Blender only where depth, lighting, material or motion communicates the concept better than a flat graphic. HyperFrames for typography, diagrams, transitions and compositing. Avoid gratuitous effects and repeated identical shots. Verify local integrations and rendering commands before execution.

High-contrast typography and orange active-word captions, synced to the final audio timestamps. Keep essential text and face within Shorts safe margins; verify on a phone-size preview. Avoid overlapping PIP, captions and labels. Music below narration; licensed/original audio, graphics and assets only.

## 4. Production and automation contract

1. Inspect local project structure, fox rig, voice configuration, Blender integration, HyperFrames version, render settings and reusable template. Do not overwrite existing files. Do not assume unverified commands or APIs work.
2. Revise the ten scripts and attach per-episode timecoded shot instructions, narration, graphics, source links, and demo requirements, in a structured manifest keyed by VID IDs.
3. Generate voice takes (up to three when useful), choose by transcript match, pronunciation, naturalness, consistent voice and timing. Assemble final narration first; generate timestamps from that audio; re-time graphics, gestures and captions to it.
4. Real demos: sandbox or synthetic data; record actual output. No unreviewed third-party code, no credentials, no purchases, no changes to the user's production files. Label simulations. If a tool is unavailable, mark the demo blocked or use a labelled conceptual alternative; never invent results.
5. Blender shots + HyperFrames compositions → final video with synced audio and subtitles. 1080 × 1920, 30 fps, H.264 MP4 + AAC. Keep editable project files; reuse shared assets.
6. Produce one full pilot, VID-002, plus a phone-size review preview. STOP for approval before rendering the rest. After approval: queue the other nine with resumable per-episode jobs, render logs, bounded retries and explicit failure states. Do not silently substitute missing assets.
7. Per episode: factual title, concise description with source links, 3–5 hashtags, cover frame, publication-ready MP4. Publication stays DISABLED until the user approves. Do not claim monetization eligibility.

Manifest fields: episode_id, topic, title, script_version, voice_id, narration_lines, shots, blender_assets, hyperframes_composition, demo_evidence, sources, caption_timestamps, target_duration_sec, actual_duration_sec, output_path, qa_status, approval_status, publish_status.

Acceptance: revised scripts (new version) + change log with all ten IDs; source log and real demo evidence; pilot MP4 + editable files, voice track, captions, thumbnail frame; after approval ten MP4s + titles/descriptions/hashtags + manifest with per-episode status. Each video checked for factual claims, timing, audible speech, lip sync, caption accuracy and safe placement, consistent character, no black frames, correct resolution/duration — watched and listened to before marking approved.

## 5. Publishing strategy

Evergreen explainers → evening slot. Morning slot: fresh AI announcements, model releases, tools and repos from primary sources (release notes, model cards, READMEs); verify dates, licences, hardware needs and real demo results; evergreen backup if nothing suitable. Never create unverified news to fill a slot. Keep the morning workflow separate.

## 6. First response

Report accessible files and integrations, the ten planned changes, blockers, and the pilot output location. Ask for approval of the pilot before the other nine renders or any publishing.
