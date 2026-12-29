# Publishing plan — both channels (v2, 2026-12-09)

## Before anything goes out (blockers)
1. The user creates **new** accounts for each channel on YouTube, Instagram, TikTok, LinkedIn (page) and X.
   No personal accounts; never PuranVaani.
2. The user connects them in Zernio, then the account ids go into `brand/channels.json` (`ai-ledger`, `zoom`).
3. Run a dry-run publish (`vf.py publish` refuses until ids exist). The user approves every video before it posts.
4. Set up the banner, avatar, About text and playlists (one per season).

## Launch order
- **Weeks 1–8:** The AI Ledger Season 1. Have 3 episodes finished before episode 1 goes live.
- **Channel 2 starts once the pilot plus 2 episodes are rendered** (3D render time is the bottleneck), then runs fortnightly.

## The AI Ledger — weekly rhythm
Times are US Eastern. These are starting points: after about 2 weeks of data, switch to Zernio `analytics_get_best_time_to_post`.

| Day | What | Where |
|---|---|---|
| Tue 11:00 | Deep-dive (8–12 min) | YouTube |
| Tue 12:00 | 90-second cut | YouTube Shorts, Reels, TikTok |
| Wed 09:00 | Text post + 90-second cut | LinkedIn, X |
| Thu 12:00 | Experiment Short A | Shorts, Reels, TikTok |
| Sat 11:00 | Experiment Short B | Shorts, Reels, TikTok |

## News lane (from the daily AI model radar, `research/radar/`)
- The `ai-model-radar` Hermes skill recommends **what to make next**: a news Short, a comparison deep-dive, folding the story
  into a Season episode, or skipping it.
- **News Shorts:** Mon or Fri 12:00 ET, or within 48 h of a big release. Big releases get "<new model> vs <rival>, tested" deep-dives,
  which replace a Season episode that week.
- Nothing is produced until the user says go, and nothing is published until the user approves the finished video.

## Channel 2 — fortnightly rhythm
| Day | What | Where |
|---|---|---|
| Sun 10:00 (week 1) | 3D deep-dive (8–12 min) | YouTube |
| Sun 12:00 (week 1) | 90-second cut | Shorts, Reels, TikTok |
| Wed / Sat / next Wed | Comparison Shorts 1–3 | Shorts, Reels, TikTok |

## Linking (so Shorts feed the long videos)
- YouTube Shorts: set the deep-dive as the "related video".
- Reels/TikTok: the caption says "Full video on YouTube: <channel>", with the link in bio.
- Deep-dives: end screen to the next episode, a pinned comment, and the season playlist in the description.

## What to measure (via Zernio analytics), reviewed in weeks 2, 4 and 8
- **Deep-dive:** thumbnail click-through rate, average view duration, % still watching at 30 s, end-screen clicks.
- **Shorts:** % who keep watching past 3 s, average % watched, shares, clicks to the related video.
- **Series:** returning viewers, and watch hours toward 4,000.
- Log what worked and what flopped in LEARNINGS.md. The next episode's hook and title follow the data.

## Per-episode checklist
- [ ] SCRIPT.md with a source for every fact; AUDIT.md passes
- [ ] experiments recorded for real (screen or API log kept in the job folder)
- [ ] deep-dive + 90-second cut + 2–3 Shorts rendered and checked; `cleanup.sh` run
- [ ] SEO.md: title, description with chapters, tags, hashtags, pinned comment, thumbnail text
- [ ] thumbnail 1280×720: 3–4 words plus one big object
- [ ] user approved
- [ ] scheduled through `vf.py publish` only (real post ids logged; never faked)
