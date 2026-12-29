#!/usr/bin/env python3
"""Original, licence-free music bed for Shorts (synthesised, deterministic).

usage: python3 bin/music_bed.py out.wav --dur 25.8 --drop 21.3 [--build 10.5] [--bpm 100] [--key a]

Sections: intro (pad + soft pluck) -> build (adds hats + bass) -> drop at --drop (kick, full pluck, brighter pad)
-> resolves on the tonic and fades at the end. The drop is aligned to a bar line by shifting the grid.
Mix it UNDER the voice with sidechain ducking (see ledger_build.py / build_v3.py).
"""
import argparse, wave
import numpy as np
from scipy.signal import butter, lfilter

SR = 48000
ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("--dur", type=float, required=True); ap.add_argument("--drop", type=float, required=True)
ap.add_argument("--build", type=float, default=None); ap.add_argument("--bpm", type=float, default=100); ap.add_argument("--key", default="a")
ap.add_argument("--seed", type=int, default=5)
a = ap.parse_args()
rng = np.random.default_rng(a.seed)
N = int((a.dur + 0.5) * SR)
mixL, mixR = np.zeros(N), np.zeros(N)
beat = 60 / a.bpm; bar = 4 * beat
off = a.drop % bar                      # grid offset so a bar starts exactly on the drop
build = a.build if a.build is not None else max(0.0, a.drop - 2 * bar)
ROOT = {"a": 57, "c": 60, "d": 62, "e": 52, "g": 55}[a.key]
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
# i - VI - III - VII (minor, uplifting)
PROG = [[0, 3, 7], [-4, 0, 3], [3, 7, 10], [-2, 2, 5]]


def lp(x, fc, order=2):
    b, aa = butter(order, min(fc, SR / 2 - 100) / (SR / 2)); return lfilter(b, aa, x)


def hp(x, fc):
    b, aa = butter(2, fc / (SR / 2), "high"); return lfilter(b, aa, x)


def put(sig, t, gain, pan=0.0):
    i = int(t * SR)
    if i >= N or i + len(sig) <= 0: return
    if i < 0: sig = sig[-i:]; i = 0
    j = min(N, i + len(sig)); s = sig[: j - i] * gain
    mixL[i:j] += s * (1 - pan) ** 0.5; mixR[i:j] += s * (1 + pan) ** 0.5


def saw(f, d, det=0.0):
    t = np.arange(int(d * SR)) / SR
    return sum(2 * ((t * f * (1 + k * det)) % 1) - 1 for k in (-1, 0, 1)) / 3


def env(d, a_=0.005, r=0.3):
    n = int(d * SR); t = np.arange(n) / SR
    return np.minimum(1, t / a_) * np.exp(-t / r)


bars = int((a.dur - off) // bar) + 2
for b in range(-1, bars):
    t0 = off + b * bar
    if t0 > a.dur: break
    if t0 + bar < 0: continue
    ch = PROG[b % 4]
    post = t0 >= a.drop - 1e-6
    inbuild = t0 >= build - 1e-6
    # pad: detuned saws, slow attack, filter opens after the drop
    for k, iv in enumerate(ch):
        f = hz(ROOT - 12 + iv + (12 if k == 0 else 0))
        s = saw(f, bar + 0.4, 0.004)
        n = len(s); tt = np.arange(n) / SR
        e = np.minimum(1, tt / 0.6) * np.minimum(1, np.maximum(0, (bar + 0.4 - tt) / 0.5))
        put(lp(s * e, 2400 if post else 900), t0, 0.05, pan=(-0.4, 0.0, 0.4)[k])
    # pluck arpeggio: 8ths before the build, 16ths after the drop
    step = beat / (4 if post else 2)
    notes = [ch[0], ch[1], ch[2], ch[1] + 12, ch[2], ch[1]]
    for q in range(int(bar / step)):
        tq = t0 + q * step
        if tq < 0 or tq > a.dur: continue
        f = hz(ROOT + notes[q % len(notes)])
        d = 0.35
        s = lp(saw(f, d, 0.002) * env(d, 0.002, 0.11 if post else 0.16), 3200 if post else 1800)
        put(s, tq, 0.07 if post else 0.05, pan=0.3 * np.sin(q))
    # bass: root on each beat after the build
    if inbuild:
        for q in range(4):
            tq = t0 + q * beat
            f = hz(ROOT - 24 + ch[0]); d = beat * 0.9; tt = np.arange(int(d * SR)) / SR
            s = np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(4 * np.pi * f * tt)
            put(s * np.minimum(1, tt / 0.01) * np.exp(-tt / 0.35), tq, 0.16 if post else 0.10)
    # hats: offbeat 8ths after the build
    if inbuild:
        for q in range(8):
            if q % 2 == 0 and not post: continue
            tq = t0 + q * beat / 2
            s = hp(rng.normal(0, 1, int(0.05 * SR)), 7000) * env(0.05, 0.001, 0.018)
            put(s, tq, 0.05 if q % 2 else 0.03, pan=0.25)
    # kick: four on the floor after the drop
    if post:
        for q in range(4):
            tq = t0 + q * beat; tt = np.arange(int(0.35 * SR)) / SR
            f = 45 + 90 * np.exp(-tt * 30)
            s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 9)
            put(s, tq, 0.35)
# final tonic hit + fade
tt = np.arange(int(3 * SR)) / SR
for iv in (0, 7, 12, 15):
    put(lp(saw(hz(ROOT + iv), 3, 0.004), 2000) * np.exp(-tt * 1.2), a.dur - 1.2, 0.04)
fade = np.ones(N); fs = int((a.dur - 0.6) * SR); fade[fs:] = np.linspace(1, 0, N - fs) ** 2
fi = int(0.8 * SR); fade[:fi] *= np.linspace(0, 1, fi)
L, R = mixL * fade, mixR * fade
peak = max(np.abs(L).max(), np.abs(R).max()); L, R = L / peak * 0.7, R / peak * 0.7
st = np.stack([L, R], 1)[: int(a.dur * SR)]
with wave.open(a.out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype("<i2").tobytes())
print("wrote", a.out, "drop at", a.drop, "grid offset", round(off, 3))
