#!/usr/bin/env python3
"""Video-factory helper: the deterministic glue around Hermes' creative work.

  vf.py new [--topic "..."]      take next "- [ ]" topic from topics.md (or the given one) -> jobs/<slug>/
  vf.py narrate <slug>           script.json -> per-shot edge-tts -> narration.mp3 + timings.json + captions.srt
  vf.py verify <slug>            check out.mp4 (video+audio, duration) + contact.png
  vf.py set <slug> <status> [--score N] [--note "..."]
  vf.py list [--status S]
  vf.py feedback <slug> "text"   record reviewer feedback (job + global FEEDBACK_LOG.md) -> needs-revision
  vf.py keywords "<seed>" [--deep]  YouTube autocomplete demand: what people actually search (SEO + topic validation)
  vf.py lipsync <slug>           narration.mp3 -> mouth.json (Rhubarb visemes A-H,X with times) for the narrator character
  vf.py demand "<seed1>" "<seed2>" ...   fast parallel demand score 1-5 for many topic seeds
  vf.py publish <slug> [--dry-run]  schedule on YouTube in the next free slot (needs score>=85 or approved); the ONLY way to reach 'scheduled'
  vf.py slot [--claim <slug>]    next free YouTube release slot (2/day: 10:00 & 19:00 Asia/Kolkata); --claim reserves it for a job
  vf.py approve <slug>           human approval gate -> approved (publishing allowed after this only)

Statuses: researching scripted built rendered review needs-revision approved scheduled published rejected failed
"""
import argparse, datetime as dt, json, os, re, shutil, socket, subprocess, sys
from pathlib import Path

# this host's IPv6 route is dead: every IPv6-first connect stalls ~13 s. Force IPv4.
_gai = socket.getaddrinfo
socket.getaddrinfo = lambda host, port, family=0, *a, **k: _gai(host, port, socket.AF_INET, *a, **k)

ROOT = Path(__file__).resolve().parent.parent
JOBS = ROOT / "jobs"
TOPICS = ROOT / "topics.md"
FEEDBACK_LOG = ROOT / "FEEDBACK_LOG.md"
VOICE = "am_puck"  # Kokoro (user pick 2026-12-08); edge voices like en-US-AndrewNeural still work
GAP = 0.35  # seconds of air between shots
LEAD = 0.45  # silence before the first word
TAIL = 2.0  # end card after the last word (must match build_video.TAIL)


def now():
    return dt.datetime.now().isoformat(timespec="seconds")


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:48] or "video"


def job(slug):
    d = JOBS / slug
    if not d.is_dir():
        sys.exit(f"no such job: {slug}")
    return d


def load_status(d):
    p = d / "status.json"
    return json.loads(p.read_text()) if p.exists() else {}


def save_status(d, **kw):
    st = load_status(d)
    hist = st.setdefault("history", [])
    if "status" in kw and kw["status"] != st.get("status"):
        hist.append({"at": now(), "status": kw["status"], **({"note": kw["note"]} if kw.get("note") else {})})
    st.update({k: v for k, v in kw.items() if v is not None})
    st["updated"] = now()
    (d / "status.json").write_text(json.dumps(st, indent=2))
    return st


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def duration(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)])
    return float(r.stdout.strip() or 0)


def cmd_new(a):
    JOBS.mkdir(parents=True, exist_ok=True)
    topic = a.topic
    if not topic:
        lines = TOPICS.read_text().splitlines() if TOPICS.exists() else []
        for i, ln in enumerate(lines):
            m = re.match(r"\s*- \[ \]\s+(.+)", ln)
            if m:
                topic = m.group(1).strip()
                break
        else:
            print("NO_TOPICS")
            return 0
    slug, n = slugify(topic), 2
    base = slug
    while (JOBS / slug).exists():
        slug, n = f"{base}-{n}", n + 1
    d = JOBS / slug
    d.mkdir(parents=True)
    save_status(d, topic=topic, slug=slug, created=now(), status="researching")
    if not a.topic:
        lines[i] = re.sub(r"- \[ \]", "- [~]", lines[i], count=1) + f"  → jobs/{slug}"
        TOPICS.write_text("\n".join(lines) + "\n")
    print(json.dumps({"slug": slug, "dir": str(d), "topic": topic}))


def cmd_narrate(a):
    d = job(a.slug)
    spec = json.loads((d / "script.json").read_text())
    voice = spec.get("voice", VOICE)
    rate = spec.get("rate", "+5%")
    vo_dir = d / "vo"
    shutil.rmtree(vo_dir, ignore_errors=True)
    vo_dir.mkdir()
    silence = vo_dir / "gap.mp3"
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", str(GAP), "-q:a", "9", str(silence)])
    lead = vo_dir / "lead.mp3"  # opening beat: first scene builds before the voice comes in
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", str(LEAD), "-q:a", "9", str(lead)])
    shots, t, parts = [], LEAD, [lead]
    reqs = [{"text": s["vo"].strip(), "out": str(vo_dir / f"{i:02d}.mp3")} for i, s in enumerate(spec["shots"], 1)]
    if re.match(r"^[abjzefhip][mf]_", voice):  # Kokoro voice ids look like am_michael / af_heart / bm_george
        kpy = Path.home() / ".hermes/tools/kokoro/venv/bin/python"
        r = run([str(kpy), str(Path(__file__).with_name("tts_kokoro.py")), json.dumps(reqs), voice, str(spec.get("speed", 1.1))], timeout=900)
    else:
        r = run(["uv", "run", "-q", "--with", "edge-tts", "python", str(Path(__file__).with_name("tts_edge.py")), json.dumps(reqs), voice, rate], timeout=300)
    if r.returncode:
        sys.exit(f"tts failed ({voice}): {r.stderr[-300:]}")
    res = json.loads(r.stdout)
    words = []
    for i, (s, rr) in enumerate(zip(spec["shots"], res), 1):
        out = Path(rr["out"])
        dur = duration(out)
        shots.append({"id": s.get("id", i), "start": round(t, 3), "duration": round(dur + GAP, 3), "vo": reqs[i - 1]["text"]})
        words += [[round(t + a0, 3), round(t + a1, 3), w, s.get("id", i)] for a0, a1, w in rr["words"]]
        parts += [out, silence]
        t += dur + GAP
    (d / "words.json").write_text(json.dumps(words))
    lst = vo_dir / "list.txt"
    lst.write_text("".join(f"file '{p.name}'\n" for p in parts))
    r = run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-ar", "48000", "-ac", "2", str(d / "narration.mp3")], cwd=vo_dir)
    if r.returncode:
        sys.exit("concat failed: " + r.stderr[-300:])
    total = round(t, 3)
    (d / "timings.json").write_text(json.dumps({"voice": voice, "total": total, "shots": shots}, indent=2))

    def ts(x):
        ms = int(round(x * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    (d / "captions.srt").write_text("".join(
        f"{k}\n{ts(s['start'])} --> {ts(s['start'] + s['duration'] - GAP)}\n{s['vo']}\n\n" for k, s in enumerate(shots, 1)))
    print(json.dumps({"total_seconds": total, "shots": len(shots), "files": ["narration.mp3", "timings.json", "captions.srt"]}))


def cmd_verify(a):
    d = job(a.slug)
    mp4 = d / "out.mp4"
    problems = []
    if not mp4.exists() or mp4.stat().st_size < 50_000:
        problems.append("out.mp4 missing or tiny")
    else:
        r = run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height", "-of", "json", str(mp4)])
        streams = json.loads(r.stdout or "{}").get("streams", [])
        kinds = {s["codec_type"] for s in streams}
        if "video" not in kinds:
            problems.append("no video stream")
        if "audio" not in kinds:
            problems.append("no audio stream (narration not mixed in)")
        vid = next((s for s in streams if s["codec_type"] == "video"), {})
        dur = duration(mp4)
        tim = d / "timings.json"
        if tim.exists():
            want = json.loads(tim.read_text())["total"] + TAIL
            if abs(dur - want) > 1.5:
                problems.append(f"duration {dur:.1f}s != narration {want:.1f}s")
        run(["ffmpeg", "-y", "-i", str(mp4), "-vf", "fps=1/3,scale=270:-1,tile=5x3", "-frames:v", "1", str(d / "contact.png")])
        # pacing gate (LEARNINGS: screen never still >1.5 s; total still time < 10% of runtime)
        fz = run(["ffmpeg", "-hide_banner", "-i", str(mp4), "-vf", "scale=320:-1,freezedetect=n=0.003:d=1.5", "-map", "0:v", "-f", "null", "-"])
        still = sum(float(x) for x in re.findall(r"freeze_duration: ([0-9.]+)", (fz.stdout or "") + (fz.stderr or "")))
        still_pct = round(100 * still / dur, 1) if dur else 0
        if still_pct >= 10:
            problems.append(f"too slow: screen still {still:.0f}s ({still_pct}%) of {dur:.0f}s, limit 10% (add camera drift, mascot motion, scene changes)")
    res = {"ok": not problems, "problems": problems, "still_pct": locals().get("still_pct"),
           "duration": round(duration(mp4), 2) if mp4.exists() else 0,
           "size": f"{vid.get('width')}x{vid.get('height')}" if mp4.exists() and not problems[:1] == ["out.mp4 missing or tiny"] else None,
           "contact_sheet": str(d / "contact.png")}
    (d / "verify.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res))
    return 0 if res["ok"] else 1


def cmd_set(a):
    if a.status in ("scheduled", "published"):
        sys.exit("refused: only `vf.py publish <slug>` may set scheduled/published (it needs a real post id from Zernio)")
    st = save_status(job(a.slug), status=a.status, score=a.score, note=a.note)
    print(json.dumps({k: st.get(k) for k in ("slug", "status", "score")}))


def cmd_list(a):
    rows = []
    for d in sorted(JOBS.glob("*/")) if JOBS.exists() else []:
        st = load_status(d)
        if a.status and st.get("status") != a.status:
            continue
        rows.append((st.get("status", "?"), st.get("score", ""), d.name, st.get("updated", "")[:16]))
    if not rows:
        print("(no jobs)")
    for r in rows:
        print(f"{r[0]:15} {str(r[1]):>4}  {r[2]:50} {r[3]}")


def cmd_feedback(a):
    d = job(a.slug)
    with open(d / "feedback.md", "a") as f:
        f.write(f"\n## {now()}\n{a.text}\n")
    with open(FEEDBACK_LOG, "a") as f:
        f.write(f"\n- {now()[:10]} [{a.slug}] {a.text}")
    save_status(d, status="needs-revision", note="reviewer feedback")
    print("recorded; status=needs-revision. Now distill a rule into LEARNINGS.md.")


def suggest(q):
    import urllib.parse, urllib.request
    u = "https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&q=" + urllib.parse.quote(q)
    try:
        raw = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=6).read()
        return json.loads(raw.decode("utf-8", "replace"))[1]
    except Exception:
        return []


def cmd_keywords(a):
    """Rank YouTube autocomplete phrases: a phrase that appears for many probes = real search demand."""
    import time
    seed = a.seed.strip().lower()
    probes = [seed] + [f"{w} {seed}" for w in ("why", "how", "what is", "best")] + [f"{seed} {w}" for w in ("vs", "explained", "for beginners", "2026")]
    if a.deep:
        probes += [f"{seed} {c}" for c in "abcdefghijklmnoprstuvw"]
    hits = {}
    for i, q in enumerate(probes):
        for rank, phrase in enumerate(suggest(q)):
            h = hits.setdefault(phrase, {"phrase": phrase, "probes": 0, "best_rank": 99})
            h["probes"] += 1
            h["best_rank"] = min(h["best_rank"], rank)
        time.sleep(0.25)
    ranked = sorted(hits.values(), key=lambda h: (-h["probes"], h["best_rank"]))
    print(json.dumps({"seed": seed, "has_demand": bool(ranked), "keywords": ranked[:25]}, indent=1))


RHUBARB = Path.home() / ".hermes/tools/rhubarb/rhubarb"


def cmd_lipsync(a):
    d = job(a.slug)
    if not RHUBARB.exists():
        sys.exit(f"rhubarb not installed at {RHUBARB}")
    wav = d / "vo" / "narration16k.wav"
    run(["ffmpeg", "-y", "-i", str(d / "narration.mp3"), "-ac", "1", "-ar", "16000", str(wav)])
    script = d / "vo" / "dialog.txt"
    script.write_text(" ".join(s["vo"] for s in json.loads((d / "timings.json").read_text())["shots"]))
    r = run([str(RHUBARB), "-q", "-r", "phonetic", "-f", "json", "--extendedShapes", "GHX",
             "-d", str(script), str(wav)], timeout=900)
    if r.returncode:
        sys.exit("rhubarb failed: " + r.stderr[-300:])
    cues = json.loads(r.stdout)["mouthCues"]
    (d / "mouth.json").write_text(json.dumps({"shapes": "A=closed(M,B,P) B=slightly open C=open(E) D=wide(A) E=round(O) F=puckered(U,W) G=F/V teeth H=L tongue X=rest",
                                             "cues": cues}, indent=0))
    print(json.dumps({"cues": len(cues), "file": "mouth.json"}))


def cmd_demand(a):
    """Fast demand check for MANY seeds at once (topic hunting): 3 probes per seed, run in parallel."""
    from concurrent.futures import ThreadPoolExecutor
    def one(seed):
        seed = seed.strip().lower()
        phrases = []
        for q in (seed, f"why {seed}", f"{seed} explained"):
            phrases += [p for p in suggest(q) if p not in phrases]
        return {"seed": seed, "demand": min(5, 1 + len(phrases) // 3) if phrases else 1, "top_phrases": phrases[:5]}
    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(one, a.seeds))
    print(json.dumps(sorted(res, key=lambda r: -r["demand"]), indent=1))


SLOTS = ("10:00", "19:00")  # local release times, Asia/Kolkata
AUTO_PUBLISH_MIN = 85


def cmd_slot(a):
    """Next release slot not already claimed by any job (status.json 'scheduled_for')."""
    taken = set()
    for d in JOBS.glob("*/"):
        sf = load_status(d).get("scheduled_for")
        if sf:
            taken.add(sf)
    day = dt.date.today()
    now_s = dt.datetime.now().strftime("%Y-%m-%dT%H:%M")
    while True:
        for hm in SLOTS:
            cand = f"{day.isoformat()}T{hm}:00"
            if cand[:16] > now_s and cand not in taken:
                if a.claim:
                    d = job(a.claim)
                    st = load_status(d)
                    if st.get("scheduled_for"):
                        print(json.dumps({"slot": st["scheduled_for"], "tz": "Asia/Kolkata", "note": "already claimed"}))
                        return 0
                    save_status(d, scheduled_for=cand)
                print(json.dumps({"slot": cand, "tz": "Asia/Kolkata"}))
                return 0
        day += dt.timedelta(days=1)


def _free_slot():
    taken = {load_status(d).get("scheduled_for") for d in JOBS.glob("*/")}
    day, now_s = dt.date.today(), dt.datetime.now().strftime("%Y-%m-%dT%H:%M")
    while True:
        for hm in SLOTS:
            cand = f"{day.isoformat()}T{hm}:00"
            if cand[:16] > now_s and cand not in taken:
                return cand
        day += dt.timedelta(days=1)


def cmd_publish(a):
    """Schedule a finished video on YouTube via Zernio. Sets 'scheduled' ONLY with a real post id."""
    import subprocess
    d = job(a.slug)
    st = load_status(d)
    v = json.loads((d / "verify.json").read_text()) if (d / "verify.json").exists() else {}
    if not v.get("ok"):
        sys.exit("refused: verify.json missing or not ok")
    if st.get("status") in ("scheduled", "published"):
        sys.exit(f"refused: already {st['status']} ({st.get('note')})")
    if st.get("status") != "approved" and (st.get("score") or 0) < AUTO_PUBLISH_MIN:
        sys.exit(f"refused: score {st.get('score')} < {AUTO_PUBLISH_MIN} and not approved by the human")
    chans = json.loads((ROOT / "brand/channels.json").read_text())
    spec = json.loads((d / "script.json").read_text()) if (d / "script.json").exists() else {}
    chan = spec.get("channel", "ai-ledger")
    accts = (chans["channels"].get(chan) or {}).get("accounts") or {}
    if not accts:
        sys.exit(f"refused: channel {chan!r} has no accounts in brand/channels.json (never falls back to other accounts)")
    seo = json.loads((d / "seo.json").read_text())
    slot = _free_slot()
    tags = ",".join(seo.get("tags", []))
    content = seo.get("description", "") + ("\n\n" + " ".join(seo.get("hashtags", [])) if seo.get("hashtags") else "")
    env = dict(os.environ)
    envf = Path.home() / ".hermes/.env"
    for line in envf.read_text().splitlines() if envf.exists() else []:
        if line.startswith("ZERNIO_API_KEY="):
            env["ZERNIO_API_KEY"] = line.split("=", 1)[1].strip().strip('"').strip("'")
    cmd = ["python3", str(Path.home() / ".hermes/skills/publish/scripts/publish_zernio.py"), "--file", str(d / "out.mp4"), "--type", "video",
           "--platforms", ",".join(accts), "--accounts", ",".join(f"{k}:{v}" for k, v in accts.items()),
           "--block", ",".join(chans.get("blocked", [])), "--title", seo["title"], "--content", content, "--tags", tags, "--schedule", slot, "--tz", "Asia/Kolkata"]
    thumb = next((d / f for f in ("thumb-A.jpg", "thumb-A.png") if (d / f).exists()), None)
    if thumb:
        cmd += ["--thumbnail", str(thumb)]
    subs = d / "captions.en.srt"
    if subs.exists():
        cmd += ["--subtitles", str(subs)]
    cmd += ["--yt-category", str(seo.get("category_id", "28"))]
    if seo.get("pinned_comment"):
        cmd += ["--first-comment", seo["pinned_comment"]]
    if seo.get("playlist_id"):
        cmd += ["--playlist", seo["playlist_id"]]
    if seo.get("synthetic"):
        cmd.append("--synthetic")
    if a.dry_run:
        cmd.append("--dry-run")
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=900)
    out = r.stdout + r.stderr
    m = re.search(r'"_id"\s*:\s*"([0-9a-zA-Z_-]{8,})"', out)
    if a.dry_run:
        print(out[-1500:])
        return 0
    if r.returncode or not m:
        err = (re.findall(r"HTTP Error[^\n]*|Error[^\n]*", out) or [out.strip()[-200:]])[-1]
        save_status(d, status="review", note=f"auto-publish failed: {err[:180]}")
        print(json.dumps({"ok": False, "error": err[:300]}))
        return 1
    save_status(d, status="scheduled", scheduled_for=slot, post_id=m.group(1), note=f"youtube post {m.group(1)} @ {slot} IST")
    print(json.dumps({"ok": True, "post_id": m.group(1), "slot": slot, "tz": "Asia/Kolkata"}))
    return 0


def cmd_icons(a):
    """Search the line-art icon set used by `doodle` scenes."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import doodle
    for q in a.query:
        print(json.dumps({"query": q, "icons": doodle.search(q, 10)}))


def cmd_approve(a):
    d = job(a.slug)
    st = load_status(d)
    if st.get("status") not in ("review", "needs-revision"):
        sys.exit(f"cannot approve from status {st.get('status')!r}; must be 'review'")
    save_status(d, status="approved", approved_at=now(), note="approved by human reviewer")
    print("approved")


def main():
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    n = sp.add_parser("new"); n.add_argument("--topic")
    for name in ("narrate", "verify", "approve", "lipsync"):
        sp.add_parser(name).add_argument("slug")
    s = sp.add_parser("set"); s.add_argument("slug"); s.add_argument("status")
    s.add_argument("--score", type=int); s.add_argument("--note")
    l = sp.add_parser("list"); l.add_argument("--status")
    k = sp.add_parser("keywords"); k.add_argument("seed"); k.add_argument("--deep", action="store_true")
    dm = sp.add_parser("demand"); dm.add_argument("seeds", nargs="+")
    ic = sp.add_parser("icons"); ic.add_argument("query", nargs="+", help="one search per argument, e.g. \"data center\" robot")
    pb = sp.add_parser("publish"); pb.add_argument("slug"); pb.add_argument("--dry-run", action="store_true")
    sl = sp.add_parser("slot"); sl.add_argument("--claim")
    f = sp.add_parser("feedback"); f.add_argument("slug"); f.add_argument("text")
    a = p.parse_args()
    return globals()["cmd_" + a.cmd](a) or 0


if __name__ == "__main__":
    sys.exit(main())
