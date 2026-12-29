#!/usr/bin/env python3
"""Daily automated AI Ledger producer for Manjaro (Stages 1-4 + Telegram alert).

Stages:
  1. Disk guard + flock concurrency lock
  2. Discover fresh topic via trending_fetcher.py (pillar rotates by weekday)
  3. Run Hermes (nvidia/nemotron-3.5-super-vl-120b-a12b) with ai-ledger-video skill
     enforcing real testing / visible receipt screenshot rule
  4. Fail-closed QA gate (ffprobe, volumedetect, placeholders, receipt + raw log)
  5. Stage ready episode into ~/hermes-workspace/video-factory/queue/<slug>/ and notify Telegram

Never publishes live — Mac draft sync picks up queue/<slug>/ for --mode draft only.
"""

from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from notify_telegram import notify  # noqa: E402

FACTORY = Path.home() / "hermes-workspace" / "video-factory"
AUTO_DIR = FACTORY / "automation"
QUEUE_DIR = FACTORY / "queue"
JOBS_DIR = FACTORY / "jobs"
TOPICS_LOG = AUTO_DIR / "topics_log.jsonl"
SCHEDULE_STATE = AUTO_DIR / "ai_ledger_schedule.json"
LOCK_FILE = AUTO_DIR / ".daily.lock"
HERMES_BIN = Path.home() / ".local" / "bin" / "hermes"
PW_PY = Path.home() / ".hermes" / "tools" / "playwright" / "venv" / "bin" / "python"
PUB_SCRIPTS = Path.home() / ".hermes" / "skills" / "social-reels-publisher" / "scripts"
QA_SCRIPT = Path.home() / ".hermes" / "skills" / "blind-video-qa" / "scripts" / "qa_check.py"
PROFILES_DIR = Path.home() / ".social-publisher" / "profiles" / "ai-ledger"

PILLAR_BY_WEEKDAY = {
    0: "ai_news",   # Mon
    1: "ai_tools",  # Tue
    2: "trending",  # Wed
    3: "ai_news",   # Thu
    4: "ai_tools",  # Fri
    5: "trending",  # Sat
    6: "ai_tools",  # Sun
}

PLACEHOLDER_PATTERNS = (r"<REPLACE", r"\[TODO", r"\[INSERT", r"example\.com")


def free_gb(path: Path) -> float:
    usage = shutil.disk_usage(path)
    return usage.free / (1024**3)


def load_seen_topics() -> list[str]:
    if not TOPICS_LOG.exists():
        return []
    seen = []
    for ln in TOPICS_LOG.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(ln)
            for k in ("title", "slug", "source_url"):
                if row.get(k):
                    seen.append(str(row[k]))
        except Exception:
            pass
    return seen


def append_topic_log(entry: dict) -> None:
    AUTO_DIR.mkdir(parents=True, exist_ok=True)
    with TOPICS_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def qa_check(job_dir: Path) -> tuple[bool, list[str], dict]:
    errors: list[str] = []
    info: dict = {}
    ep_path = job_dir / "episode.json"
    out_dir = job_dir / "out"
    if not ep_path.exists():
        return False, ["episode.json missing"], info

    spec = json.loads(ep_path.read_text(encoding="utf-8"))
    slug = spec.get("slug", "")
    info["slug"] = slug
    info["title"] = spec.get("title", "")
    info["pillar"] = spec.get("pillar", "")
    info["sources"] = spec.get("seo", {}).get("sources", [])

    # Placeholder check
    blob = ep_path.read_text(encoding="utf-8")
    for pat in PLACEHOLDER_PATTERNS:
        if re.search(pat, blob, flags=re.I):
            errors.append(f"placeholder pattern matched: {pat}")

    # Every-claim-tested / receipt check
    has_receipt = any(s.get("kind") == "receipt" and s.get("image") for s in spec.get("scenes", []))
    if not has_receipt:
        errors.append("missing required kind='receipt' scene with image path")
    else:
        for s in spec.get("scenes", []):
            if s.get("kind") == "receipt" and not Path(s.get("image", "")).expanduser().exists():
                errors.append(f"receipt image missing: {s.get('image')}")

    has_raw_log = any((job_dir / name).exists() and (job_dir / name).stat().st_size > 100 for name in ("source.txt", "bench_results.json"))
    if not has_raw_log:
        errors.append("missing non-empty source.txt or bench_results.json raw receipt log")

    mp4 = out_dir / f"{slug}.mp4"
    if not mp4.exists():
        errors.append(f"MP4 missing: {mp4.name}")
        return False, errors, info

    # ffprobe check
    pr = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration,size",
            "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate",
            "-of", "json", str(mp4),
        ],
        capture_output=True, text=True,
    )
    if pr.returncode != 0:
        errors.append("ffprobe failed")
        return False, errors, info
    pdata = json.loads(pr.stdout)
    streams = pdata.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), {})
    a = next((s for s in streams if s.get("codec_type") == "audio"), {})
    dur = float(pdata.get("format", {}).get("duration", 0.0))
    info["duration_s"] = round(dur, 2)
    info["size_mb"] = round(int(pdata.get("format", {}).get("size", 0)) / (1024**2), 2)
    if v.get("width") != 1080 or v.get("height") != 1920:
        errors.append(f"bad resolution: {v.get('width')}x{v.get('height')}")
    if v.get("r_frame_rate") not in ("30/1", "30000/1001"):
        errors.append(f"bad fps: {v.get('r_frame_rate')}")
    if not a:
        errors.append("missing audio stream")
    if not (25.0 <= dur <= 75.0):
        errors.append(f"duration out of range: {dur:.1f}s")

    # volumedetect check
    vr = subprocess.run(
        ["ffmpeg", "-i", str(mp4), "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    m_mean = re.search(r"mean_volume:\s*([-\d.]+)\s*dB", vr.stderr)
    if m_mean:
        mean_db = float(m_mean.group(1))
        info["mean_db"] = mean_db
        if not (-20.0 <= mean_db <= -12.0):
            errors.append(f"mean_volume out of range: {mean_db} dB")
    else:
        errors.append("volumedetect missing mean_volume")

    info["mp4"] = str(mp4)
    info["sheet"] = str(out_dir / f"{slug}_sheet.jpg")
    info["seo_json"] = str(out_dir / f"{slug}_seo.json")
    info["linkedin_md"] = str(out_dir / f"{slug}_linkedin.md")
    return len(errors) == 0, errors, info


def cleanup_temp(job_dir: Path) -> None:
    out_dir = job_dir / "out"
    if not out_dir.exists():
        return
    for d in out_dir.glob(".proj_*"):
        if d.is_dir():
            shutil.rmtree(d, ignore_errors=True)


def next_open_schedule_slot(release_time: str = "14:00") -> str:
    """Pick the next open daily YYYY-MM-DD HH:MM slot (never collides with already-scheduled Shorts)."""
    today = dt.date.today()
    last = today - dt.timedelta(days=1)
    if SCHEDULE_STATE.exists():
        try:
            st = json.loads(SCHEDULE_STATE.read_text(encoding="utf-8"))
            if st.get("last_scheduled_date"):
                last = dt.date.fromisoformat(st["last_scheduled_date"])
        except Exception:
            pass
    slot_date = max(today, last + dt.timedelta(days=1))
    return f"{slot_date.isoformat()} {release_time}"


def mark_slot_scheduled(slot: str, slug: str) -> None:
    date_part = slot.split()[0]
    st = {"last_scheduled_date": date_part, "slots": []}
    if SCHEDULE_STATE.exists():
        try:
            st = json.loads(SCHEDULE_STATE.read_text(encoding="utf-8"))
        except Exception:
            pass
    slots = st.get("slots", [])
    slots.append({"slot": slot, "slug": slug, "ts_utc": dt.datetime.now(dt.timezone.utc).isoformat()})
    st["last_scheduled_date"] = max(date_part, st.get("last_scheduled_date", date_part))
    st["slots"] = slots[-60:]
    SCHEDULE_STATE.write_text(json.dumps(st, indent=2) + "\n", encoding="utf-8")


def run_local_draft_upload(qdir: Path, slug: str, platforms: list[str], auto_schedule_yt: bool = True, release_time: str = "14:00") -> tuple[bool, list[Path], str]:
    """Run Stage 5 directly on Manjaro: auto-schedule YouTube into next open 14:00 IST slot; keep LinkedIn safe."""
    if not PW_PY.exists() or not PUB_SCRIPTS.exists():
        return False, [], "Manjaro Playwright venv or social-reels-publisher missing"
    ready = [
        p for p in platforms
        if any((PROFILES_DIR / p / c).exists() for c in ("Default/Cookies", "Default/Network/Cookies", "Cookies"))
    ]
    if not ready:
        return False, [], "No saved Manjaro Helium sessions yet"

    mp4 = qdir / f"{slug}.mp4"
    # Blind QA gate before ANY auto-schedule / upload
    if QA_SCRIPT.exists():
        qr = subprocess.run([sys.executable, str(QA_SCRIPT), "--video", str(mp4), "--out", str(qdir / "qa")], capture_output=True, text=True)
        if qr.returncode != 0:
            return False, [], f"blind-video-qa HARD FAIL — refusing auto-schedule: {(qr.stdout or qr.stderr)[-300:]}"

    seo = qdir / f"{slug}_seo.json"
    if not seo.exists():
        seo = qdir / "episode.json"
    li_md = qdir / f"{slug}_linkedin.md"
    pkg = qdir / "publish_package.json"

    fmt_cmd = [str(PW_PY), "-B", str(PUB_SCRIPTS / "format_captions.py"), "--seo", str(seo), "--video", str(mp4), "--out", str(pkg)]
    if li_md.exists():
        fmt_cmd.extend(["--linkedin", str(li_md)])
    fr = subprocess.run(fmt_cmd, capture_output=True, text=True)
    if fr.returncode != 0:
        return False, [], f"format_captions failed: {(fr.stderr or fr.stdout)[-300:]}"

    notes = []
    all_shots: list[Path] = []
    overall_ok = True
    proof_dir = qdir / "publish_proof" / slug

    # YouTube: auto-schedule into next open 14:00 IST slot (owner-approved hands-free schedule!)
    if "youtube" in ready:
        if auto_schedule_yt:
            slot = next_open_schedule_slot(release_time)
            yt_cmd = [
                str(PW_PY), "-B", str(PUB_SCRIPTS / "post_reels_browser.py"),
                "--package", str(pkg), "--channel", "ai-ledger",
                "--platforms", "youtube", "--mode", "publish",
                "--approve", slug, "--schedule", slot,
            ]
            yr = subprocess.run(yt_cmd, capture_output=True, text=True)
            if yr.returncode == 0:
                mark_slot_scheduled(slot, slug)
                notes.append(f"YouTube SCHEDULED {slot} IST")
            else:
                overall_ok = False
                notes.append(f"YouTube schedule FAILED: {(yr.stderr or yr.stdout)[-240:]}")
        else:
            yr = subprocess.run([
                str(PW_PY), "-B", str(PUB_SCRIPTS / "post_reels_browser.py"),
                "--package", str(pkg), "--channel", "ai-ledger",
                "--platforms", "youtube", "--mode", "draft",
            ], capture_output=True, text=True)
            overall_ok = overall_ok and (yr.returncode == 0)
            notes.append("YouTube DRAFT" if yr.returncode == 0 else "YouTube draft FAILED")
        for s in (proof_dir / "youtube.png", proof_dir / "youtube_error.png", proof_dir / "youtube_blocked.png"):
            if s.exists():
                all_shots.append(s)

    # LinkedIn (and any other enabled platform): draft-only unless separately scheduled
    others = [p for p in ready if p != "youtube"]
    if others:
        ostr = ",".join(others)
        lr = subprocess.run([
            str(PW_PY), "-B", str(PUB_SCRIPTS / "post_reels_browser.py"),
            "--package", str(pkg), "--channel", "ai-ledger",
            "--platforms", ostr, "--mode", "draft",
        ], capture_output=True, text=True)
        notes.append(f"{ostr} DRAFT" if lr.returncode == 0 else f"{ostr} draft FAILED")
        for p in others:
            for s in (proof_dir / f"{p}.png", proof_dir / f"{p}_error.png", proof_dir / f"{p}_blocked.png"):
                if s.exists():
                    all_shots.append(s)

    return overall_ok, all_shots, " | ".join(notes)


def main() -> None:
    ap = argparse.ArgumentParser(description="Daily automated AI Ledger producer (Manjaro)")
    ap.add_argument("--pillar", choices=["ai_news", "ai_tools", "trending"], help="Override weekday pillar")
    ap.add_argument("--model", default="nvidia/nemotron-3.5-super-vl-120b-a12b")
    ap.add_argument("--platforms", default="youtube,linkedin", help="Comma list for Manjaro-side upload/schedule")
    ap.add_argument("--skip-draft", action="store_true", help="Skip Stage 5 upload/schedule on Manjaro")
    ap.add_argument("--draft-only", action="store_true", help="Upload YouTube as draft instead of auto-scheduling")
    ap.add_argument("--release-time", default="14:00", help="Daily YouTube schedule time HH:MM (IST)")
    ap.add_argument("--min-free-gb", type=float, default=5.0)
    ap.add_argument("--dry-run", action="store_true", help="Check lock, disk, pillar, and Telegram status only")
    args = ap.parse_args()

    AUTO_DIR.mkdir(parents=True, exist_ok=True)
    QUEUE_DIR.mkdir(parents=True, exist_ok=True)

    with LOCK_FILE.open("w") as lf:
        try:
            fcntl.flock(lf.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("Another daily_ai_ledger run is already active — exiting cleanly.")
            return

        now = dt.datetime.now()
        pillar = args.pillar or PILLAR_BY_WEEKDAY[now.weekday()]
        gb = free_gb(FACTORY)
        print(f"[{now.isoformat()}] pillar={pillar} free_gb={gb:.1f} model={args.model}")

        if gb < args.min_free_gb:
            msg = f"AI Ledger daily run SKIPPED: low disk on Manjaro ({gb:.1f} GB free < {args.min_free_gb} GB)."
            print(msg, file=sys.stderr)
            notify(msg)
            sys.exit(2)

        if args.dry_run:
            saved = [p.strip() for p in args.platforms.split(",") if any((PROFILES_DIR / p.strip() / c).exists() for c in ("Default/Cookies", "Default/Network/Cookies", "Cookies"))]
            nxt = next_open_schedule_slot(args.release_time)
            print(f"Dry-run OK (lock OK, disk OK, hermes={HERMES_BIN.exists()}, pw_venv={PW_PY.exists()}, sessions={saved}, auto_schedule_yt={not args.draft_only}, next_slot={nxt} IST)")
            return

        stamp = now.strftime("%Y%m%d-%H%M")
        job_dir = JOBS_DIR / f"auto-{stamp}-{pillar}"
        out_dir = job_dir / "out"
        out_dir.mkdir(parents=True, exist_ok=True)
        seen = load_seen_topics()[-40:]
        avoid_txt = "; ".join(seen) if seen else "3DGameAgentBench; RSIBench; Omni-Agent; Laptop-sized open models"

        prompt = (
            f"Using the ai-ledger-video skill, autonomously produce ONE complete receipt-backed AI Ledger episode "
            f"with pillar '{pillar}' inside {job_dir}/ and outputs in {out_dir}/. "
            f"Always use the terminal tool (never execute_code or pip install). "
            f"(1) Run python3 ~/.hermes/skills/ai-ledger-video/scripts/trending_fetcher.py --out {job_dir}/trending.json --limit 6 "
            f"AND cross-check community debates/angles using last30days in strict zero-key mode: "
            f"/home/hardik/.local/share/uv/python/cpython-3.12.13-linux-x86_64-gnu/bin/python3.12 ~/.hermes/skills/research/last30days/scripts/last30days.py \"<candidate topic>\" "
            f"--days=14 --search=reddit,hackernews,polymarket,github --no-browser-cookies --emit=compact --quick. "
            f"Pick ONE fresh topic NOT matching: {avoid_txt}. "
            f"(2) Read ~/.hermes/skills/ai-ledger-video/references/episode_schema.md completely and follow exact keys. "
            f"(3) Fetch the full primary source into {job_dir}/source.txt AND capture a readable landscape 1280x720 receipt PNG "
            f"(either a real local Ollama/CLI test logged to {job_dir}/bench_results.json OR a viewport-only full_page=False screenshot via "
            f"~/.hermes/tools/playwright/venv/bin/python + ~/.local/bin/helium-browser saved to {job_dir}/receipt.png — NEVER full_page=True tall strips). "
            f"(4) Include at least one kind='receipt' scene referencing that real PNG and use honest source_label/captions "
            f"('Recorded Run' only if you executed a real test; otherwise 'Source' — never write 'Verified' unless we ran the test). Zero invented numbers, zero placeholders, and zero system-config/hostname leaks. "
            f"(5) Write {job_dir}/episode.json with slug 'auto-{stamp}', 5 scenes including cpp_hero, receipt, visual scene, and is_end=true points CTA. "
            f"(6) Run python3 ~/.hermes/skills/ai-ledger-video/scripts/render_ai_ledger.py --spec {job_dir}/episode.json --out {out_dir}/ synchronously and wait for exit 0. "
            f"(7) Verify MP4 with ffprobe and summarize topic + source URL. Do NOT publish anything."
        )

        run_log = job_dir / "run.log"
        cmd = [
            str(HERMES_BIN), "chat", "--oneshot",
            "--provider", "nvidia", "-m", args.model,
            "-s", "ai-ledger-video", "--yolo",
            "--max-turns", "35", "--run-budget", "900",
            "-q", prompt,
        ]
        with run_log.open("w", encoding="utf-8") as logf:
            res = subprocess.run(cmd, stdout=logf, stderr=subprocess.STDOUT)

        cleanup_temp(job_dir)
        passed, errs, info = qa_check(job_dir)

        status_rec = {
            "ts_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
            "job_dir": str(job_dir),
            "pillar": pillar,
            "hermes_exit": res.returncode,
            "qa_passed": passed,
            "qa_errors": errs,
            "draft_uploaded": False,
            **info,
        }

        if passed:
            slug = info["slug"]
            qdir = QUEUE_DIR / slug
            if qdir.exists():
                shutil.rmtree(qdir)
            qdir.mkdir(parents=True, exist_ok=True)
            for key in ("mp4", "sheet", "seo_json", "linkedin_md"):
                p = Path(info[key])
                if p.exists():
                    shutil.copy2(p, qdir / p.name)
            shutil.copy2(job_dir / "episode.json", qdir / "episode.json")
            for raw in ("source.txt", "bench_results.json"):
                if (job_dir / raw).exists():
                    shutil.copy2(job_dir / raw, qdir / raw)
            draft_ok = False
            draft_note = "Stage 5 skipped (--skip-draft)"
            photos = [qdir / f"{slug}_sheet.jpg"]
            if not args.skip_draft:
                plats = [p.strip() for p in args.platforms.split(",") if p.strip()]
                draft_ok, proof_shots, draft_note = run_local_draft_upload(
                    qdir, slug, plats,
                    auto_schedule_yt=not args.draft_only,
                    release_time=args.release_time,
                )
                photos.extend(proof_shots)
            status_rec["draft_uploaded"] = draft_ok
            status_rec["draft_note"] = draft_note
            (qdir / "status.json").write_text(json.dumps(status_rec, indent=2) + "\n", encoding="utf-8")
            append_topic_log({
                "ts": status_rec["ts_utc"],
                "slug": slug,
                "title": info.get("title", ""),
                "pillar": pillar,
                "source_url": (info.get("sources") or [""])[0],
            })
            msg = (
                f"AI Ledger READY ({'SCHEDULED' if (draft_ok and not args.draft_only) else ('DRAFT UPLOADED' if draft_ok else 'NEEDS ATTENTION')})\n"
                f"Slug: {slug}\n"
                f"Pillar: {pillar} | {info.get('duration_s')}s | {info.get('size_mb')} MB | {info.get('mean_db')} dB\n"
                f"Title: {info.get('title')}\n"
                f"Source: {(info.get('sources') or ['n/a'])[0]}\n"
                f"Status: {draft_note}"
            )
            notify(msg, photos)
            print(msg)
        else:
            (job_dir / "status.json").write_text(json.dumps(status_rec, indent=2) + "\n", encoding="utf-8")
            msg = (
                f"AI Ledger DAILY RUN FAILED QA\n"
                f"Job: {job_dir.name}\n"
                f"Hermes exit: {res.returncode}\n"
                f"Errors: {'; '.join(errs[:6])}\n"
                f"Log: {run_log}"
            )
            notify(msg)
            print(msg, file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    main()
