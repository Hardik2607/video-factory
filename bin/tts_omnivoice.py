#!/usr/bin/env python3
"""AI Ledger narration via the local OmniVoice Studio server (docker container omnivoice-studio-gpu, port 3900).

Locked voice (user, 2026-12-17): designed as "male, teenager, moderate pitch, indian accent" seed 1504, then
frozen as a clone reference brand/voice/ledger_ref.wav (+ .txt). Seed-only voice design does NOT carry over
to new text (it produced garbage), so every script is cloned from that reference.

usage: tts_omnivoice.py SCRIPT.txt OUT.wav [--seed 1] [--check]
  --check  Whisper word check + falling-pitch check on the last 2 s (needs system python with whisper+librosa).

Rules: write the WHOLE narration as one text (it flows better than joined lines). End lines with firm
statements: "?" and trailing "..." make the voice rise like a question. Spell numbers as words.
If the server is down: `docker start omnivoice-studio-gpu` (wait ~60 s for /health).
"""
import argparse, json, subprocess, sys, urllib.request

URL = "http://127.0.0.1:3900"
import os
VF = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(VF, "brand/voice/farfiles_ref.wav")  # default narrator since 18 Dec 2026 (was ledger_ref)
REF_TEXT = open(os.path.join(VF, "brand/voice/farfiles_ref.txt")).read().strip()

ap = argparse.ArgumentParser()
ap.add_argument("script"); ap.add_argument("out")
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--steps", type=int, default=32)
ap.add_argument("--check", action="store_true")
ap.add_argument("--expr", type=float, default=0.5, help="class_temperature: 0 = flat/monotone, 0.5 = lively (default, 18 Dec), >0.7 risks wrong words")
a = ap.parse_args()

text = open(a.script).read().strip()
try:
    urllib.request.urlopen(URL + "/health", timeout=10).read()
except Exception:
    sys.exit("OmniVoice Studio is not running: docker start omnivoice-studio-gpu")

cmd = ["curl", "-sf", "--max-time", "600", "-o", a.out, URL + "/generate",
       "--form-string", "text=" + text, "--form-string", "language=English",
       "-F", "ref_audio=@" + REF, "--form-string", "ref_text=" + REF_TEXT, "-F", f"num_step={a.steps}", "-F", f"seed={a.seed}", "-F", f"class_temperature={a.expr}"]
if subprocess.call(cmd) != 0:
    sys.exit("generation failed")
print("wrote", a.out)

if a.check:
    chk = r'''
import sys, re, difflib, numpy as np, librosa, whisper
ref, wav = open(sys.argv[1]).read(), sys.argv[2]
y, sr = librosa.load(wav, sr=16000)
r = whisper.load_model("turbo", device="cpu").transcribe(y.astype(np.float32), language="en", fp16=False, word_timestamps=True)
n = lambda t: re.sub(r"[^a-z0-9' ]", " ", t.lower()).split()
print("transcript:", r["text"].strip())
print("match: %.2f (re-take below 0.95; check product names by ear)" % difflib.SequenceMatcher(None, n(ref), n(r["text"])).ratio())
num = {"twenty": "20", "thirty": "30", "ten": "10", "two": "2", "four": "4"}
a_, b_ = [num.get(w, w) for w in n(ref)], [num.get(w, w) for w in n(r["text"]).__iter__()]
extra = [b_[j] for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a_, b_).get_opcodes() if op in ("insert", "replace") for j in range(j1, j2)]
missing = [a_[i] for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a_, b_).get_opcodes() if op in ("delete", "replace") for i in range(i1, i2)]
print("words: script %d, heard %d%s%s" % (len(a_), len(b_), ("  EXTRA: " + " ".join(extra)) if extra else "", ("  MISSING: " + " ".join(missing)) if missing else ""))
if extra or missing: print("RE-TAKE: repeated, extra or dropped words (check by ear if it is only a number/spelling difference)")
end = max(w["end"] for s in r["segments"] for w in s["words"])
f0 = librosa.pyin(y[max(0, int((end - 2) * sr)):int(end * sr)], fmin=60, fmax=400, sr=sr)[0]; f0 = f0[~np.isnan(f0)]
h = len(f0) // 2
if h > 5:
    a0, a1 = np.median(f0[:h]), np.median(f0[h:])
    print("ending pitch %.0f -> %.0f Hz: %s" % (a0, a1, "falls (statement) OK" if a1 <= a0 else "RISES (sounds like a question) - rewrite/re-take"))
'''
    subprocess.call(["/usr/bin/python", "-c", chk, a.script, a.out])
