#!/usr/bin/env python3
"""Natural-paced narration: one OmniVoice clone take PER SENTENCE, checked, joined with real pauses,
optionally with wider intonation (Praat PSOLA pitch-range expansion).

usage: python3 bin/vo_build.py script.txt out.wav [--speed 1.0] [--ref farfiles] [--animate 1.5] [--seed 2] [--expr 0.5]

- Sentences are split on . ? ! ; each is re-taken (seed+100, +200) if Whisper hears extra or missing words.
- Pauses: 0.40 s after a statement, 0.50 s after a question or "!", 0.25 s after a very short line,
  0.70 s before the LAST sentence (the payoff beat). Override per line with a trailing "[pause=0.8]".
- --animate 1.0 = untouched. 1.5 = 50% wider pitch swings around the speaker's median (same voice, more lively).
Needs: OmniVoice Studio on :3900; system python with whisper; .venv-audio with praat-parselmouth.
"""
import argparse, json, os, re, subprocess, sys, tempfile
import numpy as np

VF = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 24000
ap = argparse.ArgumentParser()
ap.add_argument("script"); ap.add_argument("out")
ap.add_argument("--speed", type=float, default=1.0); ap.add_argument("--animate", type=float, default=1.0)
ap.add_argument("--seed", type=int, default=2); ap.add_argument("--ref", default="farfiles", help="voice name in brand/voice: ledger | farfiles"); ap.add_argument("--expr", type=float, default=0.5)
a = ap.parse_args()
REF = f"{VF}/brand/voice/{a.ref}_ref.wav"; REF_TXT = open(f"{VF}/brand/voice/{a.ref}_ref.txt").read().strip()

text = re.sub(r"\s+", " ", open(a.script).read()).strip()
parts = re.findall(r"[^.?!]+[.?!]+(?:\s*\[pause=[0-9.]+\])?", text)
# Guard: a sentence-ending "." between digits (e.g. "3.5") is a decimal point, not a sentence end.
# Re-join those fragments so one spoken sentence stays one take.
if parts:
    _fixed = [parts[0]]
    for _p in parts[1:]:
        if re.search(r"\d\.$", _fixed[-1]) and re.match(r"^\d", _p):
            _fixed[-1] = _fixed[-1] + _p
        else:
            _fixed.append(_p)
    parts = _fixed
sents = []
for p in parts:
    m = re.search(r"\[pause=([0-9.]+)\]", p)
    sents.append((re.sub(r"\[pause=[0-9.]+\]", "", p).strip(), float(m.group(1)) if m else None))

tmp = tempfile.mkdtemp(prefix="vo_", dir=os.environ.get("TMPDIR") or None)
CHECK = r'''
import sys, json, re, whisper, numpy as np, librosa
m = whisper.load_model("turbo", device="cpu")
out = {}
for f, ref in json.load(open(sys.argv[1])):
    y, _ = librosa.load(f, sr=16000)
    t = m.transcribe(y.astype(np.float32), language="en", fp16=False)["text"]
    n = lambda s: re.findall(r"[a-z0-9']+", s.lower().replace("twenty", "20").replace("thirty", "30"))
    out[f] = [n(ref) == n(t), t.strip()]
json.dump(out, open(sys.argv[2], "w"))
'''
open(f"{tmp}/check.py", "w").write(CHECK)


def gen(sentence, seed, path):
    subprocess.run(["curl", "-s", "-m", "300", "-o", path, "-X", "POST", "localhost:3900/generate",
                    "--form-string", f"text={sentence}", "--form-string", "language=English",
                    "-F", f"ref_audio=@{REF}", "--form-string", f"ref_text={REF_TXT}",
                    "-F", "num_step=32", "-F", f"seed={seed}", "-F", f"class_temperature={a.expr}", "-F", f"speed={a.speed}"], check=True)


def check(pairs):
    json.dump(pairs, open(f"{tmp}/pairs.json", "w"))
    env = dict(os.environ, CUDA_VISIBLE_DEVICES="")
    subprocess.run(["/usr/bin/python3", f"{tmp}/check.py", f"{tmp}/pairs.json", f"{tmp}/res.json"], env=env, check=True,
                   stderr=subprocess.DEVNULL)
    return json.load(open(f"{tmp}/res.json"))


files = [f"{tmp}/s{i:02d}.wav" for i in range(len(sents))]
for i, (s, _) in enumerate(sents): gen(s, a.seed, files[i])
res = check([[f, s] for f, (s, _) in zip(files, sents)])
for tries in (100, 200):
    bad = [i for i, f in enumerate(files) if not res[f][0]]
    if not bad: break
    for i in bad:
        print(f"re-take sentence {i + 1} (heard: {res[files[i]][1]!r})", flush=True); gen(sents[i][0], a.seed + tries, files[i])
    res.update(check([[files[i], sents[i][0]] for i in bad]))
bad = [i + 1 for i, f in enumerate(files) if not res[f][0]]


def load(f):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    y = np.frombuffer(raw, np.float32).copy()
    # trim leading/trailing silence (keep 40 ms)
    e = np.convolve(np.abs(y), np.ones(240) / 240, "same"); idx = np.where(e > 0.01)[0]
    if len(idx): y = y[max(0, idx[0] - 960): idx[-1] + 960]
    return y


chunks, n = [], len(sents)
for i, (s, ov) in enumerate(sents):
    y = load(files[i]); f = np.ones_like(y); k = min(240, len(y) // 4); f[:k] = np.linspace(0, 1, k); f[-k:] = np.linspace(1, 0, k)
    chunks.append(y * f)
    if i < n - 1:
        p = ov if ov is not None else (0.70 if i == n - 2 else 0.25 if len(s.split()) <= 4 and s.endswith(".") else 0.50 if s[-1] in "?!" else 0.40)
        chunks.append(np.zeros(int(p * SR), np.float32))
y = np.concatenate(chunks)
raw = f"{tmp}/joined.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", raw], input=y.astype(np.float32).tobytes(), check=True)

if abs(a.animate - 1.0) > 1e-3:
    PS = r'''
import sys, parselmouth, numpy as np
from parselmouth.praat import call
snd = parselmouth.Sound(sys.argv[1]); k = float(sys.argv[3])
man = call(snd, "To Manipulation", 0.01, 75, 400)
tier = call(man, "Extract pitch tier")
pitch = snd.to_pitch(time_step=0.01, pitch_floor=75, pitch_ceiling=400)
f = pitch.selected_array["frequency"]; med = float(np.median(f[f > 0]))
call(tier, "Multiply frequencies", snd.xmin, snd.xmax, 1.0)
# expand around the median in semitones: f' = med * (f/med)^k
n = call(tier, "Get number of points")
pts = [(call(tier, "Get time from index", i), call(tier, "Get value at index", i)) for i in range(1, n + 1)]
call(tier, "Remove points between", snd.xmin, snd.xmax)
for t, v in pts: call(tier, "Add point", t, med * (v / med) ** k)
call([tier, man], "Replace pitch tier")
call(man, "Get resynthesis (overlap-add)").save(sys.argv[2], "WAV")
print("median", round(med), "Hz, expanded x", k)
'''
    open(f"{tmp}/ps.py", "w").write(PS)
    subprocess.run([f"{VF}/.venv-audio/bin/python", f"{tmp}/ps.py", raw, a.out, str(a.animate)], check=True)
else:
    import shutil; shutil.move(raw, a.out)
print(f"wrote {a.out}  sentences {n}  speed {a.speed}  animate {a.animate}" + (f"  WORD ERRORS in sentences {bad}" if bad else "  all sentences word-perfect"))
