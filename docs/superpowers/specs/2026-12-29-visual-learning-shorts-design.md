# Visual Learning Shorts — Design Spec (Draft-Only Pilot)

**Date:** 2026-12-29  
**Status:** Draft — awaiting owner approval before building pilot  
**Workspace:** `/home/hardik/hermes-workspace/video-factory`

## 1. Intent & Why
Make school learning genuinely fun instead of boring — so even topics like **calculus** feel intuitive, visual, and exciting for kids and students. Rather than textbook lectures, every Short turns one intimidating concept into a fast, memorable visual *"oh, that's actually easy!"* moment.

## 2. Audience & Platform Rules
- **Target audience:** School/teen beginners (**13+, general/student-friendly — NOT "Made for Kids"**).
- **Why:** Keeps **comments, notifications, playlist saving, and normal discovery** enabled on YouTube, which is required for the series' core feedback loop: asking viewers in the outro/CTA which topic they want explained next.
- **Editorial rule:** All math formulas, diagrams, historical facts, and experiment setups must be **verified accurate** before rendering (no AI-generated garbled math text; formulas and geometry are drawn programmatically).

## 3. Core Format (One Cohesive Series Across Multiple Subjects)
Every episode shares the **same visual identity, pacing, and promise**, regardless of subject:
- **Visual look:** **Blackboard + Blueprint** (dark slate/blueprint grid, crisp chalk/neon-accent vector & 3D geometric lines, basic 3D shapes/curves/slices — no rigged characters).
- **Structure (40–55 seconds, 1080×1920 vertical Shorts):**
  1. **0–3s Visual Hook:** Start *mid-action* with an everyday analogy or puzzle (never *"Today we will learn..."*).
  2. **3–35s Step-by-Step Visual Reveal:** Animated Three.js geometry/graphs/blocks advancing every 3–4 seconds with tight, playful narration and zero dead air.
  3. **35–48s The "Aha!" Formula / Takeaway:** Connect the simple picture to the real theorem, equation, trick, experiment, historical insight, or poem structure.
  4. **48–55s Comment CTA:** *"Which topic made zero sense in class? Comment it below — we'll break it down next."*
- **Subject pillars (all framed through the same playful visual lens):**
  - **Core Launch Pillars:** Math theorems, calculus & equations, math tricks, physics/science experiments, story-driven history of ideas/discoveries.
  - **Optional Pillar (framed analytically):** Poems — structure, rhythm, and hidden meaning visualized (not moody standalone recitations, to avoid audience whiplash).

## 4. Goals, Non-Goals & Anti-Goals
- **Goals:**
  - Validate that code-driven **Three.js blackboard/blueprint** Shorts look crisp, feel fun, and explain hard concepts clearly in under 55 seconds.
  - Stay lightweight for `/home` (**23 GB free / 92% used** right now).
  - Use a comment-driven topic backlog once live.
- **Non-Goals (for now):**
  - No new YouTube account/channel created yet.
  - No new systemd timer, cron job, or automated publishing pipeline.
  - No uploads or scheduling (strictly **draft-only** until explicit owner approval).
  - No Blender / rigged character animation.
- **Anti-Goals:**
  - Static "AI voice + slideshow chalkboard" videos.
  - AI-image-generated equations or labels that misspell math.
  - Splitting focus or disk/GPU away from `@AI_Explained_Right` and `@FarfilesHQ` before the **1–2 Jan 2027** EP 02 vs EP 03 analytics verdict.

## 5. Technical Constraints & Existing Stack
We already have the exact rendering foundation installed in `video-factory`:
- **`vendor/explainer-video/`** (`three: ^0.170.0`, `playwright-core: ^1.50.0`, pure Three.js/Canvas renderer, `$0` AI image generation cost).
- Verified existing reference styles to inspect/borrow from (without modifying `vendor/`):
  - `algorithm-manim-canvas`
  - `intuitive-3d-physics`
  - `tool-stack-blueprint` / `kento-bento-blueprint`
  - `science-scale-journeys` / `crash-physics-3d`
  - `clean-vector-explainer` / `infographics-flat-motion`
  - `pharma-moa-whiteboard`
  - `oversimplified-history-stage` / `geohistory-map-chronicle` / `stick-qa-history`
- **Disk budget:** Output stays isolated in a dedicated draft folder (e.g., `queue_learn/` or `jobs_learn/`), cleaning raw frame dumps after MP4 muxing so each episode stays small (target `<25 MB`).

## 6. Approaches Considered
1. **Pure 2D SVG/HTML Motion (`hyperframes` / Manim-style):** Sharp equations and fast renders, tiny disk footprint, but lacks quick 3D perspective/slicing for geometric proofs, volume integrals, and physics experiments.
2. **Three.js Blackboard & Blueprint (Picked):** Pure Three.js + Canvas overlays via `vendor/explainer-video` using **basic geometric shapes, curves, slices, grids, and crisp typography** (no Blender, no rigged characters). Gives playful depth and motion at low render cost and tiny disk size, while keeping formulas razor-sharp and exact.
3. **Blender 3D Cycles (Rejected):** Too slow, too heavy on the **23 GB free** disk limit, and overkill since episodes use basic shapes rather than rigged characters.

**Selected:** **Approach 2 — Three.js Blackboard & Blueprint (No Blender).**

## 7. Pilot Scope (Phase 1 — Build Only After Approval)
- **Pilot #1 (Calculus stress test):** *"Calculus is secretly just slicing stuff"* (or *"Derivative = Speedometer, Integral = Pizza/Lego Bricks"*) — **~45s vertical Short**, 1080×1920, blackboard + blueprint visual theme, ending with the comment CTA.
- **Optional Pilot #2 (Second-subject check):** One quick **Math Trick** or **History of a Discovery** Short using the *exact same template* to prove multi-subject cohesion.
- **QA:** Run existing `blind-video-qa` checks (audio levels, zero black frames, zero unintended freezes, crisp readable mobile captions/formulas) + **visual inspection of contact sheet** before showing the final draft to the owner.
- **No publishing:** Deliverables stay local for owner review.

## 8. Left to the Implementation Plan
- Exact blackboard/blueprint color palette, font choices, and reusable Three.js scene template layout.
- Choice of narration voice/TTS already available in `video-factory` and playful SFX accents (chalk scratch, click, pop).
- Whether to build Pilot #1 directly using `vendor/explainer-video`'s render runner or a minimal standalone project folder referencing `vendor/explainer-video/node_modules`.
- Cleaning up temporary frame buffers immediately after FFmpeg muxing to protect `/home` disk space.
