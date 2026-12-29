#!/usr/bin/env python3
"""Pure-stdlib Telegram notifier for The AI Ledger automation pipeline.

Reads TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID from ~/.social-publisher/notify.env
(or environment variables). Never prints or logs the bot token.
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

ENV_PATH = Path.home() / ".social-publisher" / "notify.env"


def load_telegram_creds() -> tuple[str, str]:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if (not token or not chat_id) and ENV_PATH.exists():
        for raw in ENV_PATH.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip("'\"")
            if k == "TELEGRAM_BOT_TOKEN" and not token:
                token = v
            elif k == "TELEGRAM_CHAT_ID" and not chat_id:
                chat_id = v
    return token, chat_id


def send_message(text: str, token: str, chat_id: str) -> bool:
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    data = urllib.parse.urlencode(
        {"chat_id": chat_id, "text": text[:4000], "disable_web_page_preview": "true"}
    ).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            return bool(body.get("ok"))
    except urllib.error.HTTPError as exc:
        print(f"Telegram sendMessage HTTP {exc.code}", file=sys.stderr)
        return False
    except Exception as exc:
        print(f"Telegram sendMessage error: {type(exc).__name__}", file=sys.stderr)
        return False


def send_photo(photo_path: Path, caption: str, token: str, chat_id: str) -> bool:
    if not photo_path.exists():
        return False
    boundary = "----AILedgerBoundary" + uuid.uuid4().hex
    ctype = mimetypes.guess_type(photo_path.name)[0] or "image/jpeg"
    parts: list[bytes] = []

    def add_field(name: str, val: str) -> None:
        parts.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{val}\r\n".encode("utf-8")
        )

    add_field("chat_id", chat_id)
    add_field("caption", caption[:1000])
    header = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="photo"; filename="{photo_path.name}"\r\n'
        f"Content-Type: {ctype}\r\n\r\n"
    ).encode("utf-8")
    parts.append(header + photo_path.read_bytes() + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))

    body = b"".join(parts)
    url = f"https://api.telegram.org/bot{token}/sendPhoto"
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            res = json.loads(resp.read().decode("utf-8"))
            return bool(res.get("ok"))
    except urllib.error.HTTPError as exc:
        print(f"Telegram sendPhoto HTTP {exc.code}", file=sys.stderr)
        return False
    except Exception as exc:
        print(f"Telegram sendPhoto error: {type(exc).__name__}", file=sys.stderr)
        return False


def notify(text: str, photos: list[Path] | None = None) -> bool:
    token, chat_id = load_telegram_creds()
    if not token or not chat_id:
        print(f"Telegram not configured (missing TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID in {ENV_PATH}). Skipped.")
        return False
    ok = send_message(text, token, chat_id)
    for p in photos or []:
        if p and p.exists():
            ok = send_photo(p, p.name, token, chat_id) and ok
    return ok


def main() -> None:
    ap = argparse.ArgumentParser(description="Send a Telegram notification (text + optional screenshots)")
    ap.add_argument("--text", default="", help="Message body")
    ap.add_argument("--photo", action="append", default=[], help="Optional image path (repeatable)")
    ap.add_argument("--check", action="store_true", help="Report whether credentials are configured (no values printed)")
    args = ap.parse_args()

    if args.check:
        tok, cid = load_telegram_creds()
        print(f"notify_env={ENV_PATH} token_present={bool(tok)} chat_id_present={bool(cid)}")
        sys.exit(0 if (tok and cid) else 2)

    if not args.text:
        ap.error("--text is required unless --check is set")

    ok = notify(args.text, [Path(x) for x in args.photo])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
