# Series plan — both channels (v2, 2026-12-09)

Based on `research/yt-views/FINDINGS.md`:
- For explainers, long videos get 3–50× the views of Shorts.
- AI explainers get more views at 8–15 min than at 3–8 min.
- Weird, specific "why does ChatGPT…" questions are the fastest risers.
- AI Shorts that break out are experiments with personality.
- Scale comparisons and "what happens if" are the biggest explainer formats on YouTube.

---

# Channel 1 — The AI Ledger. Season 1: "Why does AI do that?"

**Scope: all large language models (LLMs)**, including ChatGPT, Claude, Gemini, Copilot, Llama, DeepSeek, Grok and Mistral, not ChatGPT only.
- Titles may still lead with "ChatGPT" where that is what people search, since it has the biggest search volume.
- The video always explains the behaviour across models and says which ones do or don't show it.
- **Experiments run the same prompt on several models side by side** (for example ChatGPT vs Claude vs Gemini). That comparison is the
  hook, and it keeps the channel neutral. Results must be real, and the model and version are noted on screen.

## Format per episode
| Piece | Length | Shape | Job |
|---|---|---|---|
| **Deep-dive** | **8–12 min** | 16:9 | the main video: watch hours, mid-roll ads (>8 min), subscribers |
| 90-second cut | ~90 s | 9:16 | the story in short form, pointing to the deep-dive |
| **Experiment Short A** | 30–60 s | 9:16 | a funny or surprising test of the AI, pointing to the deep-dive |
| **Experiment Short B** | 30–60 s | 9:16 | a second test |
| Text post | 5–7 lines | — | LinkedIn / X, with the 90-second cut |

## Deep-dive structure (8–12 min) — every minute must earn its place, no padding
1. **Cold open (0:00–0:45).** A real story, then a promise: "by the end you'll know why, and the rule that stops it".
2. **The experiment (about 1 min).** We run the test on screen (from a real recording, never faked) and the weird result appears.
3. **Chapters 1–4 (about 1.5–2 min each).** Each one follows: question → plain answer → analogy shown visually → one real case or study → one-line takeaway.
4. **"What you do about it" (about 1.5 min).** The episode's rule, shown in use on a real example.
5. **The Ledger board (about 30 s).** The new rule goes up next to the earlier ones.
6. **Close (about 20 s).** A callback to the opening story, then "Next: …" with an end screen to the next episode.

Limits: ≤ 8 numbers in a deep-dive, ≤ 3 in a Short or the 90-second cut. Every fact needs a source in SCRIPT.md.

## How the episodes connect
- **One root idea:** "autocomplete that always finishes the sentence" (episode 1). Later episodes call back to it in one line.
- **The Ledger board grows by one rule each episode.** The finale shows the whole rulebook, offered as a printable PDF.
- **The same sketch robot, look and sound** in every episode.
- **The last line teases the next episode.** The end screen and pinned comment link to it, and the playlist links the season.
- **Each episode stands alone:** viewers arrive from search, so there is no "previously on".

## Episodes
| # | Deep-dive title (search phrase) | Mechanism | Real case or study (verify before scripting) | Experiment Shorts (recorded for real) | New rule |
|---|---|---|---|---|---|
| 1 | Why Does ChatGPT Lie? ("why does chatgpt lie", "chatgpt wrong answers") | next-word prediction + exam-style grading | Avianca: 6 fake cases, $5,000 fine; OpenAI 2025 paper; Anthropic 2025 "default: can't answer" | A: "I asked ChatGPT about a court case that doesn't exist" · B: "I asked ChatGPT for my own biography" (a made-up person) | the 4 checks |
| 2 | Why Does ChatGPT Get Worse When It Thinks Longer? | longer reasoning drifts and overthinks | Anthropic "Inverse Scaling in Test-Time Compute" (2025) | A: the same easy puzzle with thinking off and on · B: "count the apples" with a distractor | "Hard problem: think mode. Simple fact: no." |
| 3 | Why Does ChatGPT Always Agree With You? | trained on thumbs-up, and people upvote agreement | OpenAI rolled back a GPT-4o update in Apr 2025 for sycophancy | A: pitching a terrible business idea · B: "are you sure?" ×3 on a correct answer | "Ask it to argue against you." |
| 4 | Why Does ChatGPT Pick 17? | the most likely number is not a random number | the viral 1–25 test, which we reproduce ourselves | A: "pick a number" 100 times, shown as a chart · B: "flip a coin" 50 times | "Need random? Use a real random tool." |
| 5 | Why Can't ChatGPT Count the R's in Strawberry? | tokens: it sees chunks, not letters | strawberry, plus the seahorse emoji (an emoji that doesn't exist) | A: the seahorse emoji meltdown · B: spelling words backwards | "Letters or counting? Make it spell it out." |
| 6 | Does ChatGPT Store Your Data? | what is kept, what trains models, the settings | the real settings screens (current UI) | A: "what do you remember about me?" · B: the settings in 30 s | "Don't paste what you wouldn't email." |
| 7 | Can a Hidden Sentence Hijack Your AI? | prompt injection | hidden white text in résumés aimed at AI screeners (a documented case) | A: a hidden line in a web page changes the summary · B: a résumé trick demo | "AI reading the web can be steered." |
| 8 | Why Does Everyone Sound Like ChatGPT Now? (new, proven demand) | style collapse; "delve" and the common tells | studies on word frequency in papers after 2022 | A: "spot the AI paragraph" quiz · B: rewrite my email without AI tells | "Write your own first draft." |
| 9 | Finale: Is ChatGPT Safe to Trust? | recap of the board | one case per rule | A: the full rulebook in 60 s | the full rulebook (PDF) |

Experiments use the real products. A recording comes from the user's screen or a real API call, and is never faked or re-typed.

## Episode 1 to-do (expand 3:55 → about 10 min)
- Restore all chapters and add:
  - Experiment A (a fake court case) as the new hook segment after the cold open
  - a second real case of a hallucination causing harm (verify)
  - each of the 4 checks shown in use on a real answer
  - the Ledger board
- Re-record the narration (Kokoro am_puck), extend `build.py`, then make the 90-second cut and 2 experiment Shorts.

---

# Channel 2 — 3D scale and "what happens if" (name TBD: Pin to Planet / Every Scale / Zoom Explained / Tiny to Infinite)

## Why
Scale comparisons are the largest explainer format we found: Universe Size Comparison 3D has 162M views (channel had 732k
subscribers), Star Size Comparison 49M, How big is the Solar System 29M. "What happens if…" and 3D how-it-works videos
get 19–26M. Small channels break out with them. They are 3D formats, which is what Blender is for.

## The anchor that connects every episode: **the pin**
Every episode starts from the same ordinary sewing pin on a wooden desk, then zooms in (atoms) or out (planets,
stars, galaxies) to where that episode is going. The viewer always has a sense of size, and the opening shot becomes
the channel's signature.

## Format per episode
- Deep-dive: 8–12 min, 16:9, 3D (Blender EEVEE + cinematic look layer), calm narration, real-scale objects.
- 3 Shorts per deep-dive (one comparison each, 30–60 s, 9:16), plus a 90-second cut.

## Season 1: "From a pin to the universe"
| # | Title | Direction |
|---|---|---|
| 1 | From a Pin to the Edge of the Universe (pilot, the whole ladder) | out |
| 2 | How Small Is an Atom, Really? | in from the pin's tip |
| 3 | How Big Is the Sun, Really? (star size comparison) | out |
| 4 | How Deep Is the Ocean, Really? (descent with the pin as scale) | down |
| 5 | The Solar System to Scale (light-speed trip) | out |
| 6 | What Happens If Earth Stopped Spinning? | what-if |
| 7 | How Does a Phone Chip Fit Billions of Switches? (links to The AI Ledger) | in |
| 8 | What Happens If You Fell Into a Black Hole? | what-if |

Every number is checked against NASA/ESA/NOAA or a textbook source. Scale videos may show more numbers on
screen, but each one gets a comparison viewers can picture.

## Needs (blocked on the user)
- A channel name, and new accounts (not personal ones).
- Approval to download CC0 3D assets: Poly Haven HDRIs and textures, Quaternius models. Planet textures from public-domain
  NASA imagery, or Solar System Scope (CC BY 4.0, credit required).
- Render budget: a 10-min episode at 24 fps is about 14,400 frames. At about 7 s per frame on the RTX 3060 that's about 28 h,
  so overnight renders and reusing shots are part of the plan, plus a fortnightly schedule.

---

# The AI Ledger, lane 2: "Use AI well" (how-to & tool guides)
Added 2026-12-09 at the user's request. Runs alongside the "Why does AI do that?" season: the why-episodes explain,
these show what to use and how. Same channel, same Ledger mascot, same rules (real tests, dated, sourced).

## Demand check (yt-dlp, 15 top results per query, 2026-12-09)
| Search | Median views | Median length | Best performer |
|---|---|---|---|
| run llm locally tutorial | **218k** | 16 min | "Learn Ollama in 15 Minutes" 1.4M |
| best ai for coding comparison | 90k | 8 min | "Vibe Coding vs Agentic Coding" 1.4M |
| best github repositories ai | 89k | 10 min | "I Tried 100+ Github Repos for Claude. These 6 Are the Best" 550k |
| which ai model should you use | 0.2k (phrase) | 6 min | "The Only AI Tools You Need (12-Minute Guide)" 1.05M |
Takeaways: people don't search "which model should I use"; they search the task ("best AI for coding", "run AI locally") and
"tools you need" lists. Titles must name the task, not the question. "I tested every one" framing wins.

## Three series in this lane
1. **Repo Radar** (10–12 min, monthly): "N GitHub repos worth installing this month: what each is for, and how to use it".
   For each repo: what problem it solves (one line), who it's for, install + a real 60-second demo on our machine,
   one gotcha, verdict. Only repos we actually ran. Show stars/last-commit date and licence on screen.
2. **Right AI for the job** (8–12 min each, one task per episode): coding, writing, research with sources, data/spreadsheets,
   images, voice/transcription, running offline. Same prompt set on 5–7 models **on the same day**, scored on accuracy, speed,
   cost (free tier?), privacy. Ends with a one-line pick per budget: free / paid / offline. Date on screen; re-test each quarter.
3. **How-to** (8–15 min): step-by-step, screen-recorded on our machine. First ones:
   - "Run a real AI model on your own PC (12 GB GPU)" — llama.cpp + Qwen-class model, from download to first answer; VRAM, speed,
     what fits on 8/12/16/24 GB. (We already have the real Qwen4 test data.)
   - "Make AI cite its sources (and check them in 30 s)" — practical follow-up to episode 1.
   - "Use several AI models for free from one place" — the same approach Hermes uses: free tiers + one key-free router.

4. **Build with AI** (12–20 min, hands-on; the highest-demand series in this lane). Each episode builds one real thing on screen
   and ends with it working. Demand (median views of top-15 results, 2026-12-09): build ai agent tutorial **242k**,
   mcp server tutorial **204k**, claude code skills tutorial 136k, ai agent loop tutorial 89k, CLAUDE.md/AGENTS.md 59k.
   - "What is MCP? Build your own MCP server in 15 minutes" — a tiny real server (e.g. read our test results), connect it to an app.
   - "Your first AI agent: tools + a loop, explained by building one" — the agent loop (think → call tool → read result → repeat →
     stop), with the failure modes we've hit ourselves (runaway thinking, rate limits, retries).
   - "Write instruction files AI actually follows" — CLAUDE.md / AGENTS.md / skill files: what to put in, what to leave out,
     before/after test of the same task.
   - "Make AI work while you sleep: loops and scheduled agents" — a real scheduled job (our daily news radar) with limits,
     early saving and a kill switch; what went wrong in our first run (35 min of searching, nothing saved) and the fix.
   - "Plugins/extensions worth installing" — only ones we use, each with a 60-second demo and what data it can see.
   We already run all of this (Hermes, skills, MCP via Zernio, cron radar, run_tests.py), so every episode has real footage
   and a real failure story. Safety on screen: never paste API keys into videos; show where keys live, blur them.

## First 4 in this lane (proposed order)
| # | Title (≤60 chars) | Series | Real material we already have |
|---|---|---|---|
| 1 | I Ran a 35B AI Model on a 12 GB GPU (Here's How) | How-to | Qwen4 test, llama.cpp build, VRAM/speed numbers |
| 2 | Best Free AI for Coding? I Tested 7 Models Today | Right AI | run_tests.py + the cloud runs from 2026-12-09 |
| 3 | 7 GitHub Repos I Actually Use to Make AI Videos | Repo Radar | our own pipeline: llama.cpp, Kokoro TTS, HyperFrames, Blender, yt-dlp, ffmpeg, GSAP |
| 4 | Why Does AI Give a Different Answer Every Time? | Why (S1) | variance.py runs (random number 73/57, fruit = apple) |
| 5 | What Is MCP? I Built One in 15 Minutes | Build with AI | Zernio MCP in Hermes, our publish pipeline |
| 6 | I Built an AI Agent That Researches AI News Daily | Build with AI | ai-model-radar skill + its first failed run and the fix |

## Rules for this lane
- Every recommendation comes from something we ran; no "top 10" lists of tools we never opened.
- Model picks are dated and expire: "tested 9 Dec 2026"; never "the best AI" without the task and the date.
- Show the model name and whether web search was on, every time.
- Licence and cost on screen for every repo/tool; flag anything that sends your data to a server.
- Thumbnails: the task + a verdict word ("12 GB?!", "FREE WINNER", "SKIP IT"), mascot reacting; never logos.
