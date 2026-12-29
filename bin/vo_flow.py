#!/usr/bin/env python3
"""Approved AI Ledger narration pipeline (19 Dec, user picked "take I").

usage: /usr/bin/python3 bin/vo_flow.py script.txt out_dir [--seeds 2,3,5,7] [--speed 0.95] [--tag vo]

1. ONE whole-script OmniVoice take (Farfiles clone), speed 0.95: prosody flows across sentences.
2. Whisper (CPU) word check: must match the script exactly, else next seed.
3. Actor-rhythm retime (Hanks-style): lengthen pauses at punctuation, never shorten natural ones.
   Word endings are found by ENERGY (Whisper end marks are 40-260 ms early -> chopped words),
   +90 ms natural decay, soft fade into the take's own room tone (never digital silence).
4. Warm chain: EQ matched to the Farfiles vocals (cuts the 2.5-8 kHz harshness), de-esser,
   gentle compression, loudnorm -16 LUFS. No presence boost, no afftdn.
Writes out_dir/{tag}_raw.wav (retimed 24 kHz), {tag}.wav (48 kHz final), {tag}_listen.mp3, {tag}_flow.json.
Needs OmniVoice on :3900 and the GPU free (unload Ollama first).
"""
import argparse, json, os, re, subprocess, sys, tempfile
import numpy as np, librosa, soundfile as sf, whisper

VF = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = f"{VF}/brand/voice/farfiles_ref.wav"
REF_TXT = open(f"{VF}/brand/voice/farfiles_ref.txt").read().strip()
EQ = ("entry(100,1.0);entry(160,-1.7);entry(250,-1.2);entry(400,1.6);entry(630,4.6);entry(1000,4.2);"
      "entry(1600,2.6);entry(2500,-3.7);entry(3150,-8.7);entry(4000,-8.7);entry(5000,-9.9);entry(6300,-9.0);"
      "entry(8000,-8.7);entry(10000,-10.1);entry(12500,-8.8)")
CHAIN = (f"aresample=48000,highpass=f=70,firequalizer=gain_entry='{EQ}',deesser=i=0.4,"
         "acompressor=threshold=-22dB:ratio=2.5:attack=8:release=160:makeup=1.5,loudnorm=I=-16:TP=-1.5")
# pause targets (seconds of room tone after the word); lengthen only
P = dict(sentence=0.42, question=0.5, exclaim=0.6, comma=0.12, before_pivot=0.85, after_pivot=0.4, before_short=0.28)
PIVOTS = ("here's", "but here's", "the catch", "the twist", "plot twist", "here is")
SR, HOP, DECAY, PRE = 24000, 120, 0.09, 0.06

ap = argparse.ArgumentParser()
ap.add_argument("script"); ap.add_argument("out_dir")
ap.add_argument("--seeds", default="2,3,5,7"); ap.add_argument("--speed", type=float, default=0.95)
ap.add_argument("--tag", default="vo")
a = ap.parse_args()
os.makedirs(a.out_dir, exist_ok=True)
text = re.sub(r"\s+", " ", open(a.script).read()).strip()
words = [p for w in text.split() for p in re.sub(r"(?<=[A-Za-z0-9])-(?=[A-Za-z0-9])", "- ", w).split()]  # "likely-sounding" -> 2 words, like Whisper
norm = lambda s: re.sub(r"[^a-z0-9']", "", s.lower().replace("’", "'"))


def plan():
    """word index -> pause target, from punctuation + sentence shape."""
    sents, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        if w[-1] in ".?!" and not re.search(r"\d\.$", w): sents.append(cur); cur = []
    if cur: sents.append(cur)
    at = {}
    for i, w in enumerate(words[:-1]):
        at[i] = (P["question"] if w[-1] == "?" else P["exclaim"] if w[-1] == "!" else
                 P["sentence"] if w[-1] == "." else P["comma"] if w[-1] in ",;:" else None)
    for k, s in enumerate(sents[1:], 1):
        prev_end, first = sents[k - 1][-1], " ".join(words[j] for j in s).lower()
        if first.startswith(PIVOTS) and len(s) <= 6 and k < len(sents) - 1:
            at[prev_end] = P["before_pivot"]; at[s[-1]] = P["after_pivot"]
        elif len(s) <= 4 and k < len(sents) - 1:
            at[prev_end] = min(at[prev_end] or 1, P["before_short"])
    return {i: v for i, v in at.items() if v}


def gen(seed, path):
    subprocess.run(["curl", "-s", "-m", "900", "-o", path, "-X", "POST", "localhost:3900/generate",
                    "--form-string", f"text={text}", "--form-string", "language=English", "-F", f"ref_audio=@{REF}",
                    "--form-string", f"ref_text={REF_TXT}", "-F", "num_step=32", "-F", f"seed={seed}",
                    "-F", "class_temperature=0.5", "-F", f"speed={a.speed}"], check=True)


def retime(y, ws, at):
    db = 20 * np.log10(librosa.feature.rms(y=y, frame_length=480, hop_length=HOP)[0] + 1e-9)
    quiet = np.percentile(db, 95) - 42

    def real_end(t0, t1):
        j, b = int(t0 * SR / HOP), int(t1 * SR / HOP)
        while j < b and not all(db[j:j + 6] < quiet): j += 1
        return j * HOP / SR

    def real_start(t0, t1):
        aa, j = int(t0 * SR / HOP), int(t1 * SR / HOP)
        while j > aa and not all(db[max(aa, j - 6):j] < quiet): j -= 1
        return j * HOP / SR

    fr = int(0.3 * SR)
    best = min(range(0, len(y) - fr, HOP * 4),
               key=lambda i: np.sqrt(np.mean(y[i:i + fr] ** 2)) + (1 if np.max(np.abs(y[i:i + fr])) < 1e-6 else 0))
    tone = y[best:best + fr].copy()

    def room(n):
        reps = int(np.ceil(n / len(tone))) + 1
        return np.concatenate([tone[::(1 if k % 2 == 0 else -1)] for k in range(reps)])[:n].astype(np.float32)

    y = y.copy(); pieces, cur = [], 0
    for i, w in enumerate(ws[:-1]):
        target = at.get(i)
        if not target: continue
        e = min(real_end(w["end"], ws[i + 1]["start"]) + DECAY, ws[i + 1]["start"])
        s = max(real_start(w["end"], ws[i + 1]["start"]) - PRE, e)
        if target <= s - e: continue  # never shorten a natural pause
        ia, ib = int(e * SR), int(s * SR)
        seg = y[cur:ia].copy(); k = min(int(0.06 * SR), len(seg))
        seg[-k:] *= np.cos(np.linspace(0, np.pi / 2, k)) ** 2 * 0.85 + 0.15
        pieces += [seg, room(int(target * SR))]; cur = ib
        nk = int(0.03 * SR); y[ib:ib + nk] *= np.linspace(0.6, 1, len(y[ib:ib + nk]))
    pieces += [y[cur:], room(int(0.4 * SR))]
    return np.concatenate(pieces)


at = plan()
model = whisper.load_model("turbo", device="cpu")
tmp = tempfile.mkdtemp(prefix="voflow_")
report = {"script": a.script, "speed": a.speed, "plan": at, "tries": []}
for seed in [int(x) for x in a.seeds.split(",")]:
    take = f"{tmp}/take_s{seed}.wav"; gen(seed, take)
    if open(take, "rb").read(4) != b"RIFF": sys.exit("OmniVoice error: " + open(take, errors="ignore").read()[:300])
    y, _ = librosa.load(take, sr=SR)
    r = model.transcribe(librosa.resample(y, orig_sr=SR, target_sr=16000), language="en", fp16=False,
                         word_timestamps=True)
    ws = []
    for w in (w for s in r["segments"] for w in s["words"]):
        parts = re.sub(r"(?<=[A-Za-z0-9])-(?=[A-Za-z0-9])", "- ", w["word"].strip()).split()
        ws += [dict(w, word=p) for p in parts]  # hyphen pieces share timing; pauses only follow the last piece
    ws = [w for w in ws if norm(w["word"])]
    # merge Whisper pieces that make up one script word (e.g. "3" + ".5" -> "3.5")
    merged, j, ok = [], 0, True
    for w in words:
        target, acc, k = norm(w), "", j
        while k < len(ws) and len(acc) < len(target):
            acc += norm(ws[k]["word"]); k += 1
        if acc != target or k == j: ok = False; break
        merged.append(dict(ws[j], end=ws[k - 1]["end"])); j = k
    ok = ok and j == len(ws)
    if ok: ws = merged
    report["tries"].append({"seed": seed, "ok": ok, "heard": r["text"].strip()})
    print(f"seed {seed}: {'OK' if ok else 'DIFF ' + r['text'].strip()[:150]}", flush=True)
    if not ok: continue
    z = retime(y, ws, at)
    raw = f"{a.out_dir}/{a.tag}_raw.wav"; sf.write(raw, z, SR)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", CHAIN, "-ar", "48000",
                    f"{a.out_dir}/{a.tag}.wav"], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{a.out_dir}/{a.tag}.wav", "-b:a", "192k",
                    f"{a.out_dir}/{a.tag}_listen.mp3"], check=True)
    dur = len(z) / SR
    report.update(seed=seed, take_s=round(len(y) / SR, 2), final_s=round(dur, 2), wpm=round(len(words) * 60 / dur))
    json.dump(report, open(f"{a.out_dir}/{a.tag}_flow.json", "w"), indent=1)
    print(f"DONE seed {seed}: {report['take_s']}s -> {report['final_s']}s, {report['wpm']} wpm", flush=True)
    sys.exit(0)
json.dump(report, open(f"{a.out_dir}/{a.tag}_flow.json", "w"), indent=1)
print("FAILED: no seed matched the script word for word"); sys.exit(2)
