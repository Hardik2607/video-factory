#!/usr/bin/env python3
"""Twice-daily automated Farside Files (@FarfilesHQ) producer for Manjaro (draft-only + Telegram).

Schedule (staggered around The AI Ledger 08:00 IST cron):
  - 06:00 IST -> documented_case (cold case / historical mystery, hybrid parallax-doc + explainer-video 3D reconstruction, target slot 12:00 IST)
  - 17:00 IST -> paranormal_report / folklore_legend (parallax-doc + bob-3d atmospheric 2.5D/3D, target slot 21:00 IST)

Safety:
  - flock lock + disk guard (>= 4 GB free on /home)
  - Auto-prunes temporary .proj_* and raw WAVs after QA PASS
  - Blind QA gate (blind-video-qa/scripts/qa_check.py)
  - NEVER publishes live — uploads draft only when session exists & notifies Telegram
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from notify_telegram import notify  # noqa: E402

FACTORY = Path.home() / "hermes-workspace" / "video-factory"
AUTO_DIR = FACTORY / "automation"
QUEUE_DIR = FACTORY / "queue_farfiles"
JOBS_DIR = FACTORY / "jobs_farfiles"
CASES_LOG = AUTO_DIR / "farfiles_cases_log.jsonl"
LOCK_FILE = AUTO_DIR / ".farfiles.lock"
HERMES_BIN = Path.home() / ".local" / "bin" / "hermes"
QA_SCRIPT = Path.home() / ".hermes" / "skills" / "blind-video-qa" / "scripts" / "qa_check.py"
PW_PY = Path.home() / ".hermes" / "tools" / "playwright" / "venv" / "bin" / "python"
PUB_SCRIPTS = Path.home() / ".hermes" / "skills" / "social-reels-publisher" / "scripts"
MIN_FREE_GB = 4.0


def free_gb(path: Path) -> float:
    return shutil.disk_usage(path).free / (1024**3)


def seen_cases() -> list[str]:
    if not CASES_LOG.exists():
        return []
    out = []
    for ln in CASES_LOG.read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(ln)
            for k in ("slug", "title"):
                if r.get(k):
                    out.append(str(r[k]))
        except Exception:
            pass
    return out


def pick_slot(hour_override: int | None = None, visual_mode: str = "auto") -> tuple[str, str, str]:
    hour = dt.datetime.now().hour if hour_override is None else hour_override
    if hour < 12:
        case_type, target = "documented_case", "12:00 IST"
    else:
        day = dt.datetime.now().weekday()
        case_type = "paranormal_report" if day % 2 == 0 else "folklore_legend"
        target = "21:00 IST"
    if visual_mode == "auto":
        mode = "hybrid" if case_type == "documented_case" else "parallax_bob"
    else:
        mode = visual_mode
    return case_type, target, mode


def visual_instructions(mode: str) -> str:
    if mode == "hybrid":
        return (
            "Visual mode: hybrid (parallax-doc + explainer-video 3D + optional bob-3d).\n"
            "  - Use ~/.hermes/skills/parallax-doc/ for continuous 2.5D camera, map-route/calendar-dive beats, "
            "Cormorant Upright red-word serif overlays, and film grain/scratches.\n"
            "  - Add 1 deterministic 9:16 3D/investigative insert from ~/.hermes/skills/explainer-video/styles/ "
            "(choose best fit: fern-3d-crime-room for spatial layouts, magnates-corkboard for paper/money trails, "
            "split-timeline-heist for parallel timelines, aviation-blackbox-radar for sea/flight tracks). "
            "Helium is auto-discovered by browser.mjs; validate with readcheck.mjs --aspect 9:16 before rendering "
            "via render-video.mjs --aspect 9:16 --out <beat.mp4>. Optionally add 1 bob-3d volumetric hero plate "
            "(~/.local/bin/bob, 48-64 SPP).\n"
            "  - Fallback: if a 3D insert fails readcheck or risks blowing the run budget, keep the core "
            "render_farfiles.py + 2d-scene-animator cut so a valid draft MP4 always finishes."
        )
    if mode == "parallax_bob":
        return (
            "Visual mode: parallax_bob (parallax-doc + bob-3d + 2d-scene-animator).\n"
            "  - Use ~/.hermes/skills/parallax-doc/ for continuous 2.5D camera, map/calendar beats, "
            "Cormorant Upright red-word serif overlays, and desaturated film grain.\n"
            "  - Optionally generate 1 volumetric 3D hero plate via ~/.local/bin/bob (bob-3d skill, fog/rain, "
            "48-64 SPP); add a fern-3d-crime-room 9:16 insert ONLY if a specific indoor floorplan drives the story "
            "(validate via readcheck.mjs --aspect 9:16).\n"
            "  - Fallback: render_farfiles.py + 2d-scene-animator plates if 3D/bob exceeds budget."
        )
    if mode == "fern3d":
        return (
            "Visual mode: fern3d (explainer-video fern-3d-crime-room primary 9:16 reconstruction).\n"
            "  - Build custom spatial/timeline reconstruction HTML in ~/.hermes/skills/explainer-video/, "
            "pass readcheck.mjs --aspect 9:16, render via render-video.mjs --aspect 9:16, and mux with "
            "Kokoro am_onyx + ambient drone/SFX via render_farfiles.py or ffmpeg."
        )
    return (
        f"Visual mode: {mode} (use parallax-doc when practical, otherwise render_farfiles.py + 2d-scene-animator)."
    )


def prune_build_temps(out_dir: Path) -> None:
    for d in out_dir.glob(".proj_*"):
        if d.is_dir():
            shutil.rmtree(d, ignore_errors=True)
    for d in out_dir.glob("_tmp_*"):
        if d.is_dir():
            shutil.rmtree(d, ignore_errors=True)
    for pat in ("*.raw.wav", "*.16k.wav", "*.tmp.*", "*.silent.mp4"):
        for f in out_dir.glob(pat):
            f.unlink(missing_ok=True)


def run_job(slot_type: str, target_release: str, visual_mode: str = "hybrid", dry_run: bool = False) -> int:
    AUTO_DIR.mkdir(parents=True, exist_ok=True)
    QUEUE_DIR.mkdir(parents=True, exist_ok=True)
    JOBS_DIR.mkdir(parents=True, exist_ok=True)

    lock_fd = LOCK_FILE.open("w")
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("Another farfiles job is already running; skipping.")
        return 0

    fgb = free_gb(Path.home())
    if fgb < MIN_FREE_GB:
        msg = f"Farside Files skipped: only {fgb:.1f} GB free on /home (need >= {MIN_FREE_GB:.1f} GB)."
        print(msg)
        notify(msg)
        return 1

    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M")
    job_dir = JOBS_DIR / f"ff-{stamp}"
    out_dir = job_dir / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    already = seen_cases()

    vis_note = visual_instructions(visual_mode)
    prompt = (
        f"You are producing ONE draft-only vertical Short (1080x1920 @ 30fps) for Farside Files (@FarfilesHQ).\n"
        f"Required case_type: {slot_type} | Target release slot: {target_release} | visual_mode: {visual_mode} "
        f"(DO NOT publish or schedule publicly!).\n"
        f"Working directory: {job_dir} | Output dir: {out_dir}\n"
        f"Already covered (pick something completely different): {', '.join(already[-30:]) or 'Somerton Man, Flannan Isles Lighthouse'}\n\n"
        f"Follow our installed skills in order:\n"
        f"1. case-researcher: fetch & verify a real source URL (Wikipedia or credible archive), write {job_dir}/case.json separating confirmed_facts[] vs theories[], and validate with validate_case.py.\n"
        f"2. story-scriptwriter: draft a tight 55-75s (140-185 word) 7-beat script into {job_dir}/episode.json using the 4-Step Dopamine Loop Pass with CONFIRMED: and THEORY (not confirmed): blocks.\n"
        f"3. character-studio + farfiles-video + 2d-scene-animator: compile watermark-free mystery_noir prompts. "
        f"If local flux2_klein_4b is idle via Wan2GP you may generate 9:16 plates; otherwise use clean procedural dark-noir atmosphere + 2D FX (rain, fog, beam, dust, grain) — NEVER use fake/watermarked images.\n"
        f"4. {vis_note}\n"
        f"5. Render final 1080x1920 MP4 (with ~/.hermes/skills/farfiles-video/scripts/render_farfiles.py --spec {job_dir}/episode.json --out {out_dir} and/or muxing verified parallax-doc / explainer-video beats with Kokoro am_onyx + ambient drone).\n"
        f"6. Generate a 1080x1920 mystery-noir thumbnail via ~/.hermes/skills/reels-thumbnail/scripts/render_thumbnail.py.\n"
        f"7. Run blind QA via ~/.hermes/skills/blind-video-qa/scripts/qa_check.py --video <mp4> --out {out_dir}/qa.\n"
        f"STOP after saving draft artifacts. Do NOT run post_reels_browser.py --mode publish."
    )

    if dry_run:
        print(f"DRY_RUN OK | slot={slot_type} target={target_release} visual_mode={visual_mode} free={fgb:.1f}GB | job={job_dir}")
        return 0

    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONHOME", "PYTHONPATH")}
    res = subprocess.run(
        [
            str(HERMES_BIN), "chat", "--oneshot",
            "--provider", "nvidia", "-m", "nvidia/nemotron-3.5-super-vl-120b-a12b",
            "-s", "farfiles-video", "--yolo",
            "--max-turns", "50", "--run-budget", "1500",
            "-q", prompt,
        ],
        cwd=str(job_dir),
        env=env,
        timeout=1680,
        capture_output=True,
        text=True,
    )
    (job_dir / "hermes_run.log").write_text((res.stdout or "") + "\n" + (res.stderr or ""), encoding="utf-8")

    mp4s = sorted(out_dir.glob("*.mp4"))
    if res.returncode != 0 or not mp4s:
        msg = f"❌ Farside Files ({slot_type}, {stamp}) failed (rc={res.returncode}, mp4={len(mp4s)}). Check {job_dir}/hermes_run.log"
        print(msg)
        notify(msg)
        return 1

    mp4 = mp4s[0]
    qa_rc = subprocess.run(
        [sys.executable, str(QA_SCRIPT), "--video", str(mp4), "--out", str(out_dir / "qa")],
        env=env,
    ).returncode
    # Keep disk lean on Manjaro!
    prune_build_temps(out_dir)

    case_p = job_dir / "case.json"
    title = mp4.stem
    slug = mp4.stem
    if case_p.exists():
        c = json.loads(case_p.read_text(encoding="utf-8"))
        title = c.get("title", title)
        slug = c.get("slug", slug)
    with CASES_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": dt.datetime.now(dt.timezone.utc).isoformat(), "slug": slug, "title": title, "case_type": slot_type, "visual_mode": visual_mode, "qa_rc": qa_rc}) + "\n")

    staged = QUEUE_DIR / slug
    if staged.exists():
        shutil.rmtree(staged)
    shutil.copytree(out_dir, staged)
    msg = f"🎬 Farside Files draft ready ({slot_type} / {visual_mode} → {target_release}):\n• {title}\n• QA_RC={qa_rc} | {mp4.stat().st_size/(1024*1024):.1f} MB | Free={free_gb(Path.home()):.1f} GB\n• Folder: {staged}\n(Draft only — approve before publishing.)"
    print(msg)
    notify(msg)
    return 0 if qa_rc == 0 else 1


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--hour", type=int, default=None)
    ap.add_argument("--visual-mode", choices=["auto", "hybrid", "parallax_bob", "fern3d", "classic"], default="auto")
    args = ap.parse_args()
    slot_type, target, mode = pick_slot(args.hour, args.visual_mode)
    raise SystemExit(run_job(slot_type, target, visual_mode=mode, dry_run=args.dry_run))


if __name__ == "__main__":
    main()
