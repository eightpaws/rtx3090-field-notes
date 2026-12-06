#!/usr/bin/env python3
"""Pulls every run log from the rig into raw/runs/ and reports what is unpublished.

The rig writes one JSON per run to /home/hermes/3090-runs/ through the `3090log`
wrapper, whether or not anybody remembered to write a card. This script copies
them locally, so a forgotten run survives a reboot of the card. Anything copied
that no card references is written to raw/pending.json with its command and a
short excerpt, which is the to-do list for the next writing session.

Usage: python tools/pull_runs.py [--host ai-gpu] [--dry]
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw" / "runs"
PENDING = ROOT / "raw" / "pending.json"
REMOTE_DIR = "/home/hermes/3090-runs"

host = "ai-gpu"
dry = "--dry" in sys.argv
if "--host" in sys.argv:
    host = sys.argv[sys.argv.index("--host") + 1]


SSH = shutil.which("ssh") or r"C:/Windows/System32/OpenSSH/ssh.exe"
SCP = shutil.which("scp") or r"C:/Windows/System32/OpenSSH/scp.exe"


def sh(argv, check=False):
    res = subprocess.run(
        argv, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    if check and res.returncode != 0:
        print((res.stderr or res.stdout).strip()[:400])
        sys.exit(res.returncode)
    return res.stdout.strip()


listing = sh([SSH, "-o", "BatchMode=yes", host, f"ls -1 {REMOTE_DIR}/*.json"])
if not listing:
    print(f"no run logs on {host}:{REMOTE_DIR}")
    sys.exit(0)

RAW.mkdir(parents=True, exist_ok=True)
ATT = ROOT / "raw" / "attempts"
ATT.mkdir(parents=True, exist_ok=True)
published = {p.stem for p in (ROOT / "results").glob("*.md")}
copied = 0
for remote in listing.splitlines():
    name = Path(remote).name
    stem = name.split("-2026")[0]
    local = RAW / name
    keep = stem in published or stem.startswith("mbpp-") or stem.startswith("cwe-") or stem.startswith("review-")
    if not keep:
        local = ATT / name
    if local.exists():
        continue
    if dry:
        print(f"would pull {name}")
        continue
    sh([SCP, "-q", f"{host}:{remote}", local.as_posix()], check=True)
    copied += 1

cards = {p.stem for p in (ROOT / "results").glob("*.md")}
referenced = set()
for card in (ROOT / "results").glob("*.md"):
    text = card.read_text(encoding="utf-8")
    for name in __import__("re").findall(r"raw/runs/([A-Za-z0-9._-]+\.json)", text):
        referenced.add(name)

pending = []
for path in sorted(RAW.glob("*.json")):
    if path.name in referenced:
        continue
    rec = json.loads(path.read_text(encoding="utf-8"))
    label = rec.get("label", rec.get("what", ""))
    label = re.sub(r"[^\x20-\x7e]+", " ", str(label)).strip() or "label was not in English"
    excerpt = re.sub(r"[^\x20-\x7e]+", " ", str(rec.get("output", "")))[-300:]
    pending.append(
        {
            "file": path.name,
            "card": rec.get("card", ""),
            "label": label,
            "timestamp": rec.get("timestamp", ""),
            "command": rec.get("command", ""),
            "excerpt": excerpt,
        }
    )

PENDING.write_text(json.dumps(pending, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
if "--quiet" in sys.argv:
    if copied:
        print(f"3090: pulled {copied} new run(s), {len(pending)} waiting for a card")
else:
    print(f"pulled {copied} new run(s), {len(pending)} waiting for a card")
