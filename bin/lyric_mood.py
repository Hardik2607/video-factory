#!/usr/bin/env python3
"""Song mood analysis for lyric videos.

Usage: lyric_mood.py song.wav [--out mood.json] [--mood NAME]

Measures tempo, beats, energy curve, brightness and major/minor key (Krumhansl profiles),
maps them to arousal (calm..intense) and valence (sad..happy), and picks a mood preset.
The preset decides palette, fonts, motion and background effects in lyric_build.py.
--mood forces a preset (the analysis is still written).
"""
import sys, json, librosa, numpy as np

PRESETS = {
    # name: (valence centre, arousal centre)
    "euphoric":    (0.8, 0.8),   # happy + energetic: hot colours, 3D punch words, beat bursts
    "melancholic": (0.2, 0.25),  # sad + calm: cold blues, soft serif, rain, slow drift
    "dreamy":      (0.65, 0.3),  # happy + calm: pastel haze, floating words, bokeh
    "dark":        (0.2, 0.8),   # sad/tense + energetic: black/red, glitch, hard cuts
}
MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
NOTES = "C C# D D# E F F# G G# A A# B".split()


def key_of(chroma):
    c = chroma.mean(axis=1)
    best = max(((np.corrcoef(np.roll(p, k), c)[0, 1], k, m) for m, p in (("major", MAJOR), ("minor", MINOR))
                for k in range(12)), key=lambda x: x[0])
    return NOTES[best[1]], best[2], float(best[0])


def analyze(path):
    y, sr = librosa.load(path, sr=22050, mono=True)
    dur = len(y) / sr
    tempo, bt = librosa.beat.beat_track(y=y, sr=sr, units="time")
    tempo = float(np.atleast_1d(tempo)[0])
    rms = librosa.feature.rms(y=y)[0]
    hop_t = librosa.frames_to_time(np.arange(len(rms)), sr=sr)
    cent = float(np.median(librosa.feature.spectral_centroid(y=y, sr=sr)[0]))
    onset = librosa.onset.onset_strength(y=y, sr=sr)
    tonic, mode, conf = key_of(librosa.feature.chroma_cqt(y=y, sr=sr))
    rms_db = 20 * np.log10(np.mean(rms) + 1e-9)
    while tempo > 150: tempo /= 2          # beat trackers often double slow songs
    while tempo < 60: tempo *= 2
    ons = len(librosa.onset.onset_detect(onset_envelope=onset, sr=sr)) / dur
    perc = float(librosa.feature.rms(y=librosa.effects.percussive(y))[0].mean() / (np.mean(rms) + 1e-9))
    tn = np.clip((tempo - 65) / 75, 0, 1)                 # 65..140 bpm
    bn = np.clip((cent - 600) / 1400, 0, 1)               # dark..bright timbre
    # Arousal: tempo, percussion share, onset density. Valence: brightness, mode, tempo.
    a = float(np.clip(0.35 * tn + 0.4 * np.clip((perc - 0.15) / 0.3, 0, 1) + 0.25 * np.clip((ons - 1.5) / 2, 0, 1), 0, 1))
    v = float(np.clip(0.45 * bn + 0.3 * (1.0 if mode == "major" else 0.0) * conf + 0.25 * tn, 0, 1))
    mood = min(PRESETS, key=lambda k: (PRESETS[k][0] - v) ** 2 + (PRESETS[k][1] - a) ** 2)
    # Energy envelope (0..1) sampled at 10 Hz, for the background intensity.
    t10 = np.arange(0, dur, 0.1)
    env = np.interp(t10, hop_t, rms / (rms.max() + 1e-9))
    env = np.convolve(env, np.ones(5) / 5, mode="same")
    # Strong beats: beats whose onset strength is in the top third (for bursts/flashes).
    ob = onset[librosa.time_to_frames(bt, sr=sr).clip(0, len(onset) - 1)] if len(bt) else np.array([])
    strong = [round(float(t), 3) for t, s in zip(bt, ob) if len(ob) and s >= np.percentile(ob, 66)]
    return dict(file=path, duration=round(dur, 3), tempo=round(tempo, 1), key=f"{tonic} {mode}", key_conf=round(conf, 2),
                brightness_hz=round(cent), loudness_db=round(float(rms_db), 1), arousal=round(float(a), 2),
                valence=round(float(v), 2), mood=mood, beats=[round(float(t), 3) for t in bt], strong_beats=strong,
                energy10hz=[round(float(e), 3) for e in env])


if __name__ == "__main__":
    r = analyze(sys.argv[1])
    if "--mood" in sys.argv:
        r["mood_auto"], r["mood"] = r["mood"], sys.argv[sys.argv.index("--mood") + 1]
    if "--out" in sys.argv:
        json.dump(r, open(sys.argv[sys.argv.index("--out") + 1], "w"), indent=1)
    print(json.dumps({k: v for k, v in r.items() if k not in ("beats", "strong_beats", "energy10hz")}, indent=1))
