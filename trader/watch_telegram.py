#!/usr/bin/env python3
"""Watch EGX alerts (alerts.py check) and forward triggered rules to Telegram."""

import argparse
import datetime
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

_LOCAL_ALERTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "alerts.py")
DEFAULT_ALERTS = _LOCAL_ALERTS if os.path.exists(_LOCAL_ALERTS) else os.path.join(
    os.path.expanduser("~"), ".gemini", "config", "skills", "trader-alerts", "alerts.py"
)


def build_send_payload(chat_id, text):
    return json.dumps({"chat_id": str(chat_id).strip(), "text": text}).encode("utf-8")


def format_rings(data):
    rings = (data or {}).get("rings") or []
    if not rings:
        return None
    lines = ["EGX Alert:"] + ["- " + str(r.get("message", "")) for r in rings]
    lines.append("Not financial advice. Verify live price in Thndr before acting.")
    return "\n".join(lines)


def extract_chat_ids(updates):
    found, seen = [], set()
    for item in (updates or {}).get("result") or []:
        for key in ("message", "edited_message", "my_chat_member"):
            chat = (item.get(key) or {}).get("chat") or {}
            cid = chat.get("id")
            if cid is None:
                continue
            sid = str(cid)
            if sid in seen:
                continue
            seen.add(sid)
            label = chat.get("username") or chat.get("title") or chat.get("first_name") or ""
            found.append((sid, str(label)))
    return found


def _tg_request(token, method, data=None, timeout=20):
    url = "https://api.telegram.org/bot%s/%s" % (token.strip(), method)
    headers = {"User-Agent": "trader-egx-watch/1.0"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = json.loads(r.read().decode("utf-8", "replace"))
            if not body.get("ok"):
                raise RuntimeError("Telegram %s error: %s" % (method, body.get("description", "unknown")))
            return body
    except urllib.error.HTTPError as e:
        raise RuntimeError("Telegram %s returned HTTP %d" % (method, e.code)) from None
    except (urllib.error.URLError, TimeoutError) as e:
        raise RuntimeError("Telegram %s failed: %s" % (method, getattr(e, "reason", e))) from None
    except json.JSONDecodeError:
        raise RuntimeError("Telegram %s returned invalid JSON" % method) from None


def send_telegram(token, chat_id, text, timeout=20):
    return _tg_request(token, "sendMessage", data=build_send_payload(chat_id, text), timeout=timeout)


def fetch_chat_ids(token, timeout=20):
    return extract_chat_ids(_tg_request(token, "getUpdates", timeout=timeout))


def run_alerts_check(alerts_script, rules, state, config):
    cmd = [sys.executable, alerts_script, "check", "--json", "--rules", rules, "--state", state, "--config", config]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if not proc.stdout.strip():
        raise RuntimeError((proc.stderr or "").strip() or "alerts.py check returned no output")
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as e:
        raise RuntimeError("invalid JSON from alerts.py: %s" % e)


def _require_token():
    token = (os.environ.get("TELEGRAM_BOT_TOKEN") or "").strip()
    if not token:
        print("Missing TELEGRAM_BOT_TOKEN environment variable.", file=sys.stderr)
        print('Set locally in PowerShell: setx TELEGRAM_BOT_TOKEN "YOUR_BOT_TOKEN"', file=sys.stderr)
        return None
    return token


def _require_env():
    token = _require_token()
    chat_id = (os.environ.get("TELEGRAM_CHAT_ID") or "").strip()
    if not token:
        return None, None
    if not chat_id:
        print("Missing TELEGRAM_CHAT_ID environment variable.", file=sys.stderr)
        print("Send /start to your bot in Telegram, then run: python3 trader/watch_telegram.py --find-chat-id", file=sys.stderr)
        return None, None
    return token, chat_id


def _step(a, token, chat_id):
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    data = run_alerts_check(a.alerts_script, a.rules, a.state, a.config)
    msg = format_rings(data)
    if msg:
        send_telegram(token, chat_id, msg)
        print("[%s] Sent %d alert(s) to Telegram." % (now, len(data["rings"])))
    else:
        print("[%s] No alerts triggered." % now)
    for err in data.get("errors") or []:
        print("[%s] quote error: %s" % (now, err), file=sys.stderr)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Forward EGX alerts.py triggers to Telegram.")
    ap.add_argument("--find-chat-id", action="store_true", help="look up your Telegram chat ID from recent /start messages")
    ap.add_argument("--test", action="store_true", help="send a test Telegram message")
    ap.add_argument("--once", action="store_true", help="run one check pass and exit")
    ap.add_argument("--interval", type=int, default=900, help="poll interval in seconds (default 900)")
    ap.add_argument("--rules", default="trader/alerts.json")
    ap.add_argument("--state", default="trader/state/alerts.json")
    ap.add_argument("--config", default="trader/config.json")
    ap.add_argument("--alerts-script", default=DEFAULT_ALERTS)
    a = ap.parse_args(argv)

    if a.find_chat_id:
        token = _require_token()
        if not token:
            return 1
        try:
            chats = fetch_chat_ids(token)
        except RuntimeError as e:
            print(str(e), file=sys.stderr)
            return 1
        if not chats:
            print("No chats found. Open your bot in Telegram, tap Start (/start), and run --find-chat-id again.")
            return 1
        for cid, label in chats:
            print("Found chat: %s (%s)" % (cid, label or "no username"))
        print('Run in PowerShell: setx TELEGRAM_CHAT_ID "%s"' % chats[-1][0])
        return 0

    token, chat_id = _require_env()
    if not token:
        return 1
    if a.test:
        try:
            send_telegram(token, chat_id, "EGX watcher test: Telegram alerts active.")
            print("Test Telegram message sent.")
            return 0
        except RuntimeError as e:
            print(str(e), file=sys.stderr)
            return 1
    if a.once:
        try:
            _step(a, token, chat_id)
            return 0
        except RuntimeError as e:
            print(str(e), file=sys.stderr)
            return 1
    print("Watching %s every %ds (Ctrl+C to stop)..." % (a.rules, a.interval))
    try:
        while True:
            try:
                _step(a, token, chat_id)
            except RuntimeError as e:
                print("[%s] error: %s" % (datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), e), file=sys.stderr)
            time.sleep(a.interval)
    except KeyboardInterrupt:
        print("\nStopped.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
