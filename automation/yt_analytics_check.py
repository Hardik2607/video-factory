#!/usr/bin/env python3
"""Read-only YouTube Studio Shorts Analytics checker for TheAILedger & Farfiles HQ.

Runs strictly read-only inside each channel's isolated persistent Helium profile
(~/.social-publisher/profiles/<channel>/youtube/), captures Shorts Content & Analytics
overview screenshots + JSON snapshots, and sends a concise Telegram digest via
notify_telegram.py.

Never edits, deletes, uploads, or bypasses login/CAPTCHA/2FA gates.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

AUTOMATION_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(AUTOMATION_DIR))
PUB_SCRIPTS = Path.home() / ".hermes" / "skills" / "social-reels-publisher" / "scripts"
if not PUB_SCRIPTS.exists():
    PUB_SCRIPTS = Path.home() / ".gemini" / "config" / "skills" / "social-reels-publisher" / "scripts"
sys.path.insert(0, str(PUB_SCRIPTS))

from common import (  # noqa: E402
    check_text_against_blocklist,
    detect_challenge,
    get_blocked_terms,
    get_profile_dir,
    load_channels_config,
    resolve_browser_binary,
)
from notify_telegram import notify  # noqa: E402

OUT_ROOT = Path.home() / "hermes-workspace" / "video-factory" / "analytics"
TARGETS = ["ai-ledger", "farfiles"]


def dismiss_splash(page) -> None:
    for sel in (
        'a:has-text("SKIP TO YOUTUBE STUDIO")',
        'button:has-text("SKIP TO YOUTUBE STUDIO")',
        'text=SKIP TO YOUTUBE STUDIO',
        'button:has-text("Got it")',
        'button:has-text("Close")',
    ):
        loc = page.locator(sel).first
        try:
            if loc.count() > 0 and loc.is_visible(timeout=2500):
                loc.click(timeout=3000)
                page.wait_for_timeout(1800)
        except Exception:
            continue


def extract_shorts_rows(page, max_rows: int = 8) -> list[dict]:
    """Read visible Shorts rows from YouTube Studio Content -> Shorts table."""
    rows = []
    try:
        items = page.locator("ytcp-video-row")
        n = min(items.count(), max_rows)
        for i in range(n):
            el = items.nth(i)
            txt = (el.inner_text(timeout=2500) or "").strip()
            lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
            if not lines:
                continue
            title = ""
            try:
                tl = el.locator("#video-title").first
                if tl.count() > 0:
                    title = (tl.inner_text(timeout=1500) or "").strip()
            except Exception:
                pass
            if not title:
                title = lines[0][:80]
            # Try grabbing visibility, date, views, comments, likes text cleanly
            joined = " | ".join(lines)
            vis = next((ln for ln in lines if ln in ("Public", "Scheduled", "Draft", "Private", "Unlisted")), "")
            date_m = re.search(r"\b\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4}\b", joined)
            # Numeric trailing columns usually hold views / comments
            nums = []
            for ln in lines:
                if re.fullmatch(r"[\d,]+(?:\.\d+)?[KMB]?", ln):
                    nums.append(ln)
            rows.append({
                "title": title[:72],
                "visibility": vis or "?",
                "date": date_m.group(0) if date_m else "",
                "views": nums[0] if len(nums) >= 1 else "?",
                "comments": nums[1] if len(nums) >= 2 else "?",
                "raw_tail": " · ".join(lines[-5:])[:120],
            })
    except Exception as e:
        rows.append({"error": str(e)})
    return rows


def extract_analytics_summary(page) -> dict:
    """Grab top-level KPI metrics from YouTube Studio Analytics overview."""
    out = {"cards": [], "excerpt": ""}
    try:
        body = (page.inner_text("body") or "").strip()
        out["excerpt"] = re.sub(r"\s+", " ", body)[:500]
        # Grab metric cards cleanly
        cards = page.locator("yta-metric-card, #metric-card, .metric-card, yta-key-metric-card")
        for i in range(min(cards.count(), 6)):
            ct = re.sub(r"\s+", " ", (cards.nth(i).inner_text(timeout=1500) or "")).strip()
            if ct and len(ct) < 120:
                out["cards"].append(ct)
        # Fallback regex for Views / Watch time / Subscribers in overview text
        if not out["cards"]:
            for label in ("Views", "Watch time", "Subscribers", "Engaged views", "Stayed to watch"):
                m = re.search(rf"{label}[^\d]{{0,24}}([\d,\.]+[KMB%]?)", body, re.I)
                if m:
                    out["cards"].append(f"{label}: {m.group(1)}")
    except Exception as e:
        out["error"] = str(e)
    return out


def check_channel(playwright, channel_key: str, cfg: dict, stamp: str, out_dir: Path, headed: bool = False) -> dict:
    ch = cfg.get("channels", {}).get(channel_key, {})
    pcfg = ch.get("platforms", {}).get("youtube", {})
    ch_id = pcfg.get("channel_id", "")
    name = ch.get("name", channel_key)
    handle = pcfg.get("expected_handle", "")
    if not ch_id:
        return {"channel": channel_key, "name": name, "status": "error", "detail": "missing channel_id"}

    pdir = get_profile_dir(channel_key, "youtube")
    if not any((pdir / k).exists() for k in ("Default/Cookies", "Default/Network/Cookies", "Cookies")):
        return {"channel": channel_key, "name": name, "status": "no_session", "detail": "Run connect_accounts.py --login"}

    exec_path = resolve_browser_binary(None)
    launch_kw = {"executable_path": exec_path} if exec_path else {}
    if sys.platform in ("darwin", "linux"):
        launch_kw["ignore_default_args"] = ["--use-mock-keychain", "--password-store=basic"]

    blocked = get_blocked_terms(cfg, platform="youtube", pcfg=pcfg)
    result = {
        "channel": channel_key,
        "name": name,
        "handle": handle,
        "ts": dt.datetime.now().astimezone().isoformat(),
        "status": "ok",
        "shorts": [],
        "analytics": {},
        "shots": [],
    }

    ctx = playwright.chromium.launch_persistent_context(
        user_data_dir=str(pdir),
        headless=not headed,
        viewport={"width": 1360, "height": 920},
        **launch_kw,
    )
    try:
        page = ctx.pages[0] if ctx.pages else ctx.new_page()

        # 1. Content -> Shorts list
        shorts_url = f"https://studio.youtube.com/channel/{ch_id}/videos/short?approve_browser_access=true"
        try:
            page.goto(shorts_url, wait_until="domcontentloaded", timeout=45000)
        except Exception:
            pass
        page.wait_for_timeout(5000)
        dismiss_splash(page)
        page.wait_for_timeout(2500)

        body = ""
        try:
            body = page.inner_text("body")[:5000]
        except Exception:
            pass
        gate = detect_challenge(page.url, body)
        if gate:
            shot = out_dir / f"{channel_key}_{stamp}_blocked.png"
            page.screenshot(path=str(shot))
            result["status"] = "blocked"
            result["detail"] = f"Login/challenge detected ({gate}). Re-login via connect_accounts.py."
            result["shots"].append(str(shot))
            return result
        bad = check_text_against_blocklist(body[:2000], blocked)
        if bad:
            result["status"] = "blocked"
            result["detail"] = f"Blocklist term {bad!r} detected on page — aborted."
            return result

        # Save Shorts Content screenshot & parse rows
        shot_shorts = out_dir / f"{channel_key}_{stamp}_shorts.png"
        page.screenshot(path=str(shot_shorts))
        result["shots"].append(str(shot_shorts))
        result["shorts"] = extract_shorts_rows(page, max_rows=8)

        # 2. Analytics overview (28-day + Shorts tab if visible)
        an_url = f"https://studio.youtube.com/channel/{ch_id}/analytics/tab-overview/period-default?approve_browser_access=true"
        try:
            page.goto(an_url, wait_until="domcontentloaded", timeout=45000)
        except Exception:
            pass
        page.wait_for_timeout(6000)
        dismiss_splash(page)
        page.wait_for_timeout(2500)

        shot_an = out_dir / f"{channel_key}_{stamp}_analytics.png"
        page.screenshot(path=str(shot_an))
        result["shots"].append(str(shot_an))
        result["analytics"] = extract_analytics_summary(page)
    except Exception as e:
        result["status"] = "error"
        result["detail"] = str(e)[:240]
    finally:
        try:
            ctx.close()
        except Exception:
            pass
    return result


def format_digest(results: list[dict]) -> str:
    now_str = dt.datetime.now().strftime("%d %b %Y · %H:%M IST")
    lines = [f"📊 YouTube Shorts Analytics — {now_str}", ""]
    for r in results:
        hdr = f"▸ {r['name']} ({r.get('handle', r['channel'])})"
        lines.append(hdr)
        if r["status"] != "ok":
            lines.append(f"  ⚠️ {r['status']}: {r.get('detail', '')}")
            lines.append("")
            continue
        cards = r.get("analytics", {}).get("cards", [])
        if cards:
            lines.append("  28d: " + " | ".join(cards[:4]))
        shorts = r.get("shorts", [])
        if not shorts:
            lines.append("  (No Shorts rows parsed — check screenshot)")
        for s in shorts[:6]:
            if "error" in s:
                lines.append(f"  err: {s['error'][:80]}")
                continue
            dt_s = f" ({s['date']})" if s.get("date") else ""
            lines.append(f"  • [{s['visibility']}] {s['views']} views · {s['comments']} cmts{dt_s} — {s['title'][:46]}")
        lines.append("")
    lines.append("Targets: ≥70% stayed to watch · ≥75% avg % viewed · check 24h / 48–72h / 7d.")
    return "\n".join(lines).strip()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--channels", default="ai-ledger,farfiles")
    ap.add_argument("--headed", action="store_true")
    ap.add_argument("--no-telegram", action="store_true")
    args = ap.parse_args()

    from playwright.sync_api import sync_playwright

    cfg, _ = load_channels_config()
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M")
    OUT_ROOT.mkdir(parents=True, exist_ok=True)

    channels = [c.strip() for c in args.channels.split(",") if c.strip()]
    results = []
    with sync_playwright() as p:
        for ch_key in channels:
            res = check_channel(p, ch_key, cfg, stamp, OUT_ROOT, headed=args.headed)
            results.append(res)

    json_path = OUT_ROOT / f"report_{stamp}.json"
    json_path.write_text(json.dumps(results, indent=2) + "\n")
    msg = format_digest(results)
    print(msg)
    print(f"\nSaved: {json_path}")

    if not args.no_telegram:
        # Send up to 2 crisp Shorts Content proof screenshots (+ digest text)
        photos = [Path(r["shots"][0]) for r in results if r.get("shots")]
        ok = notify(msg, photos=photos or None)
        print(f"TELEGRAM_SENT={ok}")


if __name__ == "__main__":
    main()
