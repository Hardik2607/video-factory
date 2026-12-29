# Ledger — The AI Ledger mascot
An original hand-drawn blue robot (our own drawing, not a stock icon). It appears in every AI Ledger video, the channel art and thumbnails.

- `svg/<expression>-<pose>.svg`: 6 expressions (neutral, happy, confused, shocked, thinking, sly) × 6 poses
  (idle, wave, point, shrug, chin, note) = 36 drawings. Regenerate with `python3 mascot.py`.
- Every line has `pathLength="1"`, so the sketch draw-on effect works (set dasharray "1 2", dashoffset 1 → 0).
- `ledger-sheet.png`: the character sheet.

Personality: curious, confident, a little too sure of itself, which is exactly the AI behaviour the channel explains.
Use it when the AI is "speaking" or reacting:
- confused → it doesn't know
- sly → it's bluffing
- shocked → the reveal
- happy-note → a new rule goes on the Ledger board

Rules:
- Always blue (#2b59c3) on paper.
- Never redraw it in a different style.
- Never give it a name tag that says ChatGPT, or any other brand.
