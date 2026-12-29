"""Procedural sound design (no downloads, no licensing): SFX + a soft music bed, mixed under the narration.

build_video.py calls  sfx(name, t)  while laying out scenes, then  mix(job_dir, proj_dir, total, seed)  which writes
project/assets/mix.wav = narration + music (ducked under the voice) + SFX.
Names: whoosh (scene change), pop (item appears), tick, thud (stamp/impact), ding (number lands / payoff).
"""
import hashlib
import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 48000
EVENTS = []


def sfx(name, t, gain=1.0):
    EVENTS.append((name, max(0.0, float(t)), gain))


def _env(n, a=0.005, r=None):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4))
    if r:
        e *= np.exp(-t / r)
    return e


def _lp(x, cut):
    a = np.exp(-2 * np.pi * cut / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):  # small buffers only
        acc = (1 - a) * v + a * acc
        y[i] = acc
    return y


def _noise(n, rng):
    return rng.standard_normal(n)


def make_sfx(rng):
    S = {}
    n = int(0.42 * SR)  # whoosh: noise through a sweeping band (approx: mix of lowpassed noises with moving balance)
    t = np.arange(n) / SR
    no = _noise(n, rng)
    lo, hi = _lp(no, 600), no - _lp(no, 2500)
    sweep = np.sin(np.pi * t / t[-1]) ** 2
    S["whoosh"] = (lo * (1 - t / t[-1]) + hi * (t / t[-1]) * 0.6) * sweep * 0.5
    n = int(0.09 * SR); t = np.arange(n) / SR
    f = 950 * np.exp(-t * 18) + 380
    S["pop"] = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, .002, .025) * 0.6
    n = int(0.03 * SR)
    S["tick"] = (_noise(n, rng) - _lp(_noise(n, rng), 3000)) * _env(n, .0005, .004) * 0.5
    n = int(0.45 * SR); t = np.arange(n) / SR
    S["thud"] = (np.sin(2 * np.pi * (62 + 50 * np.exp(-t * 25)) * t) * _env(n, .002, .12) + _lp(_noise(n, rng), 400) * _env(n, .001, .04) * 1.5) * 0.9
    n = int(1.1 * SR); t = np.arange(n) / SR
    S["ding"] = sum(np.sin(2 * np.pi * f * t) * w for f, w in ((1318.5, .5), (1975.5, .25), (2637, .12))) * _env(n, .002, .35) * 0.45
    n = int(0.55 * SR); t = np.arange(n) / SR  # scribble: pencil on paper — bright noise, jittery strokes
    no = _noise(n, rng); band = _lp(no, 6000) - _lp(no, 1800)
    strokes = np.abs(np.sin(2 * np.pi * 7.5 * t + 3 * np.sin(2 * np.pi * 1.3 * t))) ** 1.5
    S["scribble"] = band * strokes * _env(n, .01, .12) * 0.55
    return S


def music(total, seed):
    """Soft ambient bed: 92 BPM, pad chords + sub bass + quiet off-beat hats + soft kick. Key/progression vary by seed."""
    rng = np.random.default_rng(seed)
    n = int((total + 1) * SR)
    t = np.arange(n) / SR
    root = 220 * 2 ** (rng.integers(-3, 4) / 12)
    progs = [[0, 8, 3, 10], [0, 5, 8, 7], [0, 3, 8, 10], [0, 10, 8, 7]]
    prog = progs[rng.integers(len(progs))]
    beat = 60 / 92
    bar = beat * 4
    out = np.zeros(n)
    minor = [0, 3, 7, 10]
    for k in range(int(total / bar) + 2):
        st, en = int(k * bar * SR), min(n, int((k + 1) * bar * SR))
        if st >= n:
            break
        tt = t[st:en] - k * bar
        semi = prog[k % len(prog)]
        env = np.minimum(1, tt / 0.6) * np.minimum(1, (bar - tt) / 0.5)
        for iv in minor:
            f = root * 2 ** ((semi + iv) / 12)
            for det in (-0.12, 0.12):  # detuned soft triangle-ish pad
                ph = 2 * np.pi * f * (1 + det / 100) * tt
                out[st:en] += (np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.1 * np.sin(3 * ph)) * env * 0.05
        fb = root / 2 * 2 ** (semi / 12)
        out[st:en] += np.sin(2 * np.pi * fb * tt) * env * 0.16
        for b in range(4):  # kick on 1 and 3, hat on off-beats
            kt = int((k * bar + b * beat) * SR)
            if b in (0, 2) and kt < n:
                m = min(int(0.25 * SR), n - kt); tk = np.arange(m) / SR
                out[kt:kt + m] += np.sin(2 * np.pi * (50 + 60 * np.exp(-tk * 30)) * tk) * np.exp(-tk / 0.09) * 0.35
            ht = int((k * bar + (b + 0.5) * beat) * SR)
            if ht < n:
                m = min(int(0.04 * SR), n - ht)
                out[ht:ht + m] += rng.standard_normal(m) * np.exp(-np.arange(m) / SR / 0.008) * 0.035
    fade = np.minimum(1, t / 0.12) * np.clip((total - 0.05 - t) / 1.8, 0, 1) ** 1.5  # open on the downbeat, resolve to silence at the last frame
    return out * fade


def _write(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def mix(job_dir, proj_dir, total, seed_text, music_db=-12, sfx_db=-8):
    seed = int(hashlib.sha1(seed_text.encode()).hexdigest()[:8], 16)
    rng = np.random.default_rng(seed)
    S = make_sfx(rng)
    n = int((total + 1) * SR)
    track = np.zeros(n)
    for name, t, g in sorted(EVENTS, key=lambda x: x[1]):
        x = S[name] * g
        i = int(t * SR)
        if i < n:
            m = min(len(x), n - i)
            track[i:i + m] += x[:m]
    tmp = Path(proj_dir) / "assets"
    tmp.mkdir(parents=True, exist_ok=True)
    _write(tmp / "_sfx.wav", track * 0.9)
    _write(tmp / "_music.wav", music(total, seed) * 0.9)
    narr = Path(job_dir) / "narration.mp3"
    fc = (f"[1:a]volume={music_db}dB[m];[0:a]asplit=2[v][vk];"
          f"[m][vk]sidechaincompress=threshold=0.03:ratio=3:attack=30:release=500[md];"
          f"[2:a]volume={sfx_db}dB[s];[v][md][s]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[out]")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(narr), "-i", str(tmp / "_music.wav"), "-i", str(tmp / "_sfx.wav"),
                        "-filter_complex", fc, "-map", "[out]", "-ar", "48000", "-ac", "2", str(tmp / "mix.wav")], capture_output=True, text=True)
    for f in ("_sfx.wav", "_music.wav"):
        (tmp / f).unlink(missing_ok=True)
    if r.returncode:
        raise SystemExit("audio mix failed: " + r.stderr[-400:])
    EVENTS.clear()
    return "assets/mix.wav"
