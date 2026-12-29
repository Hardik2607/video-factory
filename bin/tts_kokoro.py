"""Kokoro-82M local TTS with word timestamps (same output contract as tts_edge.py).
Run: ~/.hermes/tools/kokoro/venv/bin/python tts_kokoro.py '<json [{"text","out"}]>' <voice> <speed>
voice e.g. am_michael, am_adam, am_puck, af_heart, bm_george.  speed e.g. 1.1
Writes each file as .mp3 (via ffmpeg) and prints JSON [{"out", "words": [[start_s, end_s, word], ...]}]."""
import json
import subprocess
import sys
import warnings

warnings.filterwarnings("ignore")
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
from kokoro import KPipeline  # noqa: E402

SR = 24000


def main():
    jobs, voice, speed = json.loads(sys.argv[1]), sys.argv[2], float(sys.argv[3])
    pipe = KPipeline(lang_code=voice[0], repo_id="hexgrad/Kokoro-82M")
    res = []
    for j in jobs:
        chunks, words, off = [], [], 0.0
        for r in pipe(j["text"], voice=voice, speed=speed):
            audio = r.audio.numpy() if hasattr(r.audio, "numpy") else np.asarray(r.audio)
            for tk in (r.tokens or []):
                txt = (tk.text or "").strip()
                if not txt:
                    continue
                if not any(c.isalnum() for c in txt):  # punctuation: glue to the previous word
                    if words:
                        words[-1][2] += txt
                    continue
                if tk.start_ts is None or tk.end_ts is None:
                    continue
                words.append([round(off + tk.start_ts, 3), round(off + tk.end_ts, 3), txt])
            chunks.append(audio)
            off += len(audio) / SR
        wav = j["out"].rsplit(".", 1)[0] + ".wav"
        sf.write(wav, np.concatenate(chunks) if chunks else np.zeros(1), SR)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-q:a", "2", j["out"]], check=True)
        res.append({"out": j["out"], "words": words})
    print(json.dumps(res))


main()
