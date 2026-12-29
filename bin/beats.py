#!/usr/bin/env python3
"""Music/voice timing for edits (librosa). Usage: beats.py audio.wav [--json out.json]
Prints tempo, beat times, downbeats (every 4th beat), strong onsets and voice gaps (silences >= 0.35 s) so cuts,
pops and character moves land on the beat or in pauses. Output times in seconds."""
import sys, json, librosa, numpy as np
a = sys.argv[1]; y, sr = librosa.load(a, sr=22050, mono=True)
tempo, bt = librosa.beat.beat_track(y=y, sr=sr, units="time")
on_env = librosa.onset.onset_strength(y=y, sr=sr)
on = librosa.onset.onset_detect(onset_envelope=on_env, sr=sr, units="time")
strength = on_env[librosa.time_to_frames(on, sr=sr)] if len(on) else np.array([])
strong = [round(float(t), 3) for t, s in zip(on, strength) if s >= np.percentile(strength, 75)] if len(on) else []
iv = librosa.effects.split(y, top_db=35); gaps = []
for (s0, e0), (s1, _) in zip(iv[:-1], iv[1:]):
    g0, g1 = e0 / sr, s1 / sr
    if g1 - g0 >= 0.35: gaps.append([round(g0, 3), round(g1, 3)])
out = dict(file=a, duration=round(len(y) / sr, 3), tempo=round(float(np.atleast_1d(tempo)[0]), 1),
           beats=[round(float(t), 3) for t in bt], downbeats=[round(float(t), 3) for t in bt[::4]], strong_onsets=strong, gaps=gaps)
if "--json" in sys.argv: json.dump(out, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)
print(json.dumps({k: (v if not isinstance(v, list) or len(v) < 12 else v[:12] + ["..."]) for k, v in out.items()}, indent=1))
