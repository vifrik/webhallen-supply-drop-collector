#!/usr/bin/env python3
"""Log in to webhallen.com and claim the weekly supply drop if one is waiting.

Credentials come from the environment (WEBHALLEN_USERNAME, WEBHALLEN_PASSWORD),
loaded by systemd from ~/services/webhallen/.env.
Pass --dry-run to log in and show status without claiming.
Pass --daemon to keep running: it sleeps until the next weekly drop
(nextDropTime from Webhallen) and claims it then.
"""
import os
import sys
import time

import requests

BASE = "https://www.webhallen.com/api"
HEADERS = {"accept": "application/json"}


def log(msg):
    print(msg, flush=True)


def login(s):
    r = s.post(f"{BASE}/login", json={
        "username": os.environ["WEBHALLEN_USERNAME"],
        "password": os.environ["WEBHALLEN_PASSWORD"],
    }, timeout=30)
    if r.status_code != 200 or not s.cookies.get("webhallen_auth"):
        sys.exit(f"Login failed: HTTP {r.status_code} {r.text[:200]}")
    log("Logged in")


def status(s):
    r = s.get(f"{BASE}/supply-drop", timeout=30)
    if r.status_code in (401, 403):
        sys.exit(f"Not authenticated when reading status (HTTP {r.status_code})")
    r.raise_for_status()
    return r.json()


def weekly_count(data):
    for crate in data.get("crateTypes", []):
        if crate.get("name", "").upper() == "WEEKLY":
            return int(crate.get("openableCount") or 0)
    return 0


def describe(drop):
    item = drop.get("item", drop)
    count = drop.get("count", 1)
    desc = item.get("description") or ""
    return f"{count}x {item.get('name', '?')}" + (f" ({desc})" if desc else "")


def run(dry):
    with requests.Session() as s:
        s.headers.update(HEADERS)
        login(s)
        data = status(s)
        n = weekly_count(data)
        nxt = data.get("nextDropTime")
        if nxt:
            log("Next weekly drop: " + time.strftime("%Y-%m-%d %H:%M", time.localtime(nxt)))
        log(f"Unopened weekly crates: {n}")
        if n == 0 or dry:
            return nxt
        for _ in range(n):
            # Weekly claim has no body. Never retry a POST blindly.
            r = s.post(f"{BASE}/supply-drop", timeout=30)
            if r.status_code == 403:
                log("Claim refused (403): not ready, or session problem")
                break
            r.raise_for_status()
            drops = r.json().get("drops", [])
            log("Claimed: " + (", ".join(describe(d) for d in drops) or "(no items listed)"))
        return nxt


RETRY = 3600            # retry in 1 h after a failure or while a drop is due
MARGIN = 300            # claim 5 min after the drop time
MAX_SLEEP = 8 * 86400   # never sleep longer than 8 days


def next_wait(nxt):
    now = time.time()
    if nxt and nxt > now + 60:
        return min(nxt - now + MARGIN, MAX_SLEEP)
    return RETRY


def main():
    dry = "--dry-run" in sys.argv
    if "--daemon" not in sys.argv:
        run(dry)
        return
    while True:
        nxt = None
        try:
            nxt = run(dry)
        except (Exception, SystemExit) as e:
            log(f"Run failed: {e}")
        wait = next_wait(nxt)
        log("Next check: " + time.strftime("%Y-%m-%d %H:%M", time.localtime(time.time() + wait)))
        time.sleep(wait)


if __name__ == "__main__":
    main()
