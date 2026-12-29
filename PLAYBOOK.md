# Playbook — make it watched, shared and found
Read before writing any script. LEARNINGS.md (reviewer rules) still wins on conflict.

## 1. How Shorts get distributed (why these rules exist)
A new Short is shown to a small test audience, then pushed wider only if it holds up there.
Signals in rough order: **stayed vs swiped away** (decided in the first ~1–2 s) → **% of the video watched
and rewatches** → **shares** (strongest active signal) → comments/likes/subscribes.
Third-party benchmarks (not official, rough): aim for <30% swipe-away and ≥70% average viewed for 30–60 s Shorts.
→ Every rule below serves: stop the swipe, hold to the end, earn the share.

## 2. Stop the swipe (0–2 s)
- Frame 1 already shows the payoff visual + a claim. No logo intro, no "Hey guys", no slow fade in.
- Hook formulas that work for explainers:
  - **Shocking number:** "GPT-4o got 61% of these wrong."
  - **Contradiction:** "Bigger AI models lie *more* confidently."
  - **Open loop:** "There's one setting that stops most hallucinations — it's at the end."
  - **You-stakes:** "Your AI coding tool is quietly doing this."
- Say the main **search keyword** aloud within the first 3 s (helps search + tells the viewer what this is).
- On-screen hook text ≤ 7 words, huge, centred.

## 3. Hold to the end (retention)
- 35–50 s is the sweet spot; cut anything that doesn't advance the answer. Shorter + complete beats longer + abandoned.
- A visual change every 1.5–3 s (new number, card, zoom, character gesture). Never a static hold > 2 s.
- **Open loop → close it late:** promise the key answer early, deliver it in the last 20%.
- Escalate: each fact more surprising than the last; the best one goes second-to-last.
- **Loop ending:** the last line flows back into the first line/visual so a rewatch feels seamless.
- No outro card that invites a swipe. CTA is ≤ 2 s and rides on the takeaway.

## 4. Earn the share (STEPPS — Jonah Berger, *Contagious*)
Every video must hit at least **3** of these; name which ones in script.json `"share_hooks"`:
- **Social currency** — a fact that makes the sharer look smart/in-the-know ("most people don't know…").
- **Triggers** — tie it to something viewers see daily (ChatGPT, their IDE, their phone).
- **Emotion** — high-arousal: awe, surprise, amusement, indignation. Avoid sadness (shared *less*).
- **Public** — a quotable on-screen line people screenshot or repeat.
- **Practical value** — one thing the viewer can DO today (a prompt, a setting, a check).
- **Stories** — a tiny narrative arc: problem → twist → answer (the character helps here).
Plus: the takeaway line should be **send-to-a-friend shaped** ("Show this to whoever trusts ChatGPT blindly").

## 5. Topic selection (what to make)
Score candidate topics 1–5 on each; make only topics ≥ 18/25:
1. **Search demand** — `vf.py keywords "<seed>"` returns real autocomplete phrases (0 results = no demand → 1).
2. **Curiosity gap** — a "why/how" a smart non-expert can't answer in one sentence.
3. **Surprise** — has a counter-intuitive, sourced number or fact.
4. **Timeliness** — tied to a launch/paper/news from the last 30 days, OR evergreen with steady search.
5. **Visualisable** — there's a chart, comparison or mechanism we can animate (not just talking).

## 6. SEO (be findable) → write `seo.json`
```json
{"title": "...", "description": "...", "tags": ["..."], "hashtags": ["#Shorts", "..."],
 "keywords_used": ["..."], "pinned_comment": "..."}
```
- **Research first:** `vf.py keywords "<topic seed>"`; choose the primary keyword = most probes with best rank.
- **Title** 40–60 chars, primary keyword in the first 3–4 words, curiosity tail. No clickbait the video doesn't pay off.
  Good: "Why LLMs Hallucinate: 61% Wrong on Simple Facts". Bad: "You won't BELIEVE this AI 🤯".
- **Description** first line = primary keyword in a natural sentence (only this line is visible). Then 1–2 lines
  of value, then sources (full URLs), then 3–5 hashtags.
- **Hashtags** 3–5 total, in the description: `#Shorts` + 1 broad (#AI) + 2–3 niche (#LLM #ChatGPT). Never #fyp/#viral.
- **Tags** 8–15 YouTube tags: primary keyword, its autocomplete variants, 2–3 broad terms (total ≤ 500 chars).
- **On-screen text + spoken words** contain the primary keyword (YouTube reads both).
- **Captions file**: upload `captions.srt` with the video where the platform allows.
- **Pinned comment**: a question that invites answers ("Has an AI ever confidently lied to you? What did it say?").

## Sources
- YouTube Shorts distribution signals (third-party, consensus only): revid.ai/blog/youtube-shorts-algorithm, metricool.com/youtube-shorts-algorithm, socialync.io/blog/youtube-shorts-algorithm-2026
- Shorts SEO: miraflow.ai/blog/youtube-shorts-seo-2026-how-to-rank-in-search, clipspeed.ai/blog/youtube-shorts-seo-optimization-guide.html, hashtagtools.io/blog/youtube-shorts-hashtags-title-vs-description-2026
- STEPPS: Jonah Berger, *Contagious* (2013) — knowledge.wharton.upenn.edu/article/contagious-jonah-berger-on-why-things-catch-on
