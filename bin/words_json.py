#!/usr/bin/env python3
"""words.json for a job: Whisper (CPU) word times on vo.wav, mapped onto the script's own words.
usage: CUDA_VISIBLE_DEVICES= /usr/bin/python3 bin/words_json.py jobs/<slug> [more jobs...]"""
import json, re, sys, whisper
norm = lambda s: re.sub(r"[^a-z0-9']", "", s.lower().replace("’", "'"))
m = whisper.load_model("turbo", device="cpu")
for J in sys.argv[1:]:
    script = open(f"{J}/script.txt").read().split()
    r = m.transcribe(f"{J}/vo.wav", word_timestamps=True, language="en", fp16=False)
    ws = [w for s in r["segments"] for w in s["words"] if norm(w["word"])]
    out, j = [], 0
    for tok in script:
        target, acc, k = norm(tok), "", j
        while k < len(ws) and len(acc) < len(target):
            acc += norm(ws[k]["word"]); k += 1
        if acc != target: sys.exit(f"{J}: mismatch at {tok!r} (heard {acc!r})")
        out.append({"w": tok, "s": round(ws[j]["start"], 3), "e": round(ws[k - 1]["end"], 3)}); j = k
    json.dump(out, open(f"{J}/words.json", "w")); print(J, len(out), "words OK")
