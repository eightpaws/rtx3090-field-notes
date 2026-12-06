#!/usr/bin/env python3
"""Cross-checks cards, index, README and raw runs for the 3090 notes.

Checks:
  1. every card in results/*.md is present in raw/index.json, or carries an
     explicit `<!-- unpublished: reason -->` marker on its first line;
  2. every index record points at a card that exists, and ids are unique;
  3. the README count and the table row count match the index;
  4. every json in raw/runs parses;
  5. every raw/runs/<file> referenced by a card exists;
  6. every file in raw/runs is either referenced by a card or listed in
     raw/pending.json - the mechanism that keeps unlogged runs from vanishing;
  7. no Cyrillic anywhere in .md or .json: the repository is English only.

Exit code 1 on any mismatch. A green run must mean the three layers agree, not
that the script looked at a subset.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "raw" / "index.json"
RESULTS = ROOT / "results"
RAW = ROOT / "raw" / "runs"
PENDING = ROOT / "raw" / "pending.json"
README = ROOT / "README.md"

errors = []
CYR = re.compile(r"[А-Яа-яЁё]{2,}")

if not INDEX.exists():
    print("::error::raw/index.json is missing")
    sys.exit(1)

index = json.loads(INDEX.read_text(encoding="utf-8"))
ids = [rec["id"] for rec in index]
if len(ids) != len(set(ids)):
    errors.append("duplicate ids in raw/index.json")

published = set(ids)
cards = {}
for path in sorted(RESULTS.glob("*.md")):
    text = path.read_text(encoding="utf-8")
    cid = path.stem
    if not text.startswith("# "):
        errors.append(f"{path.name}: first line is not an H1 title")
    if cid not in published and "<!-- unpublished:" not in text.split("\n")[0]:
        errors.append(f"{path.name}: not in raw/index.json and not marked unpublished")
    cards[cid] = text

for cid in published:
    if cid not in cards:
        errors.append(f"index record {cid} has no card in results/")

# README table and counter
readme = README.read_text(encoding="utf-8")
rows = re.findall(r"^\| \[([A-Za-z0-9._-]+)\]\(results/", readme, flags=re.M)
if len(rows) != len(index):
    errors.append(f"README has {len(rows)} card rows, index has {len(index)}")
m = re.search(r"Closed experiments: \*\*(\d+)\*\*", readme)
if not m:
    errors.append("README counter 'Closed experiments' not found")
elif int(m.group(1)) != len(index):
    errors.append(f"README says {m.group(1)} closed experiments, index has {len(index)}")

# raw runs
referenced = set()
for cid, text in cards.items():
    for ref in re.findall(r"raw/runs/([A-Za-z0-9._-]+\.json)", text):
        referenced.add(ref)
        if not (RAW / ref).exists():
            errors.append(f"{cid}: references raw/runs/{ref} which does not exist")

pending = []
if PENDING.exists():
    pending = json.loads(PENDING.read_text(encoding="utf-8"))
pending_files = {rec.get("file") for rec in pending if isinstance(rec, dict)}

for path in sorted(RAW.glob("*.json")):
    try:
        json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"raw/runs/{path.name}: invalid json ({exc})")
        continue
    if path.name not in referenced and path.name not in pending_files:
        errors.append(
            f"raw/runs/{path.name}: neither referenced by a card nor listed in raw/pending.json"
        )

# language: cards and metadata are English; raw run files are data and may carry
# non-English model output, so they are excluded from this check
for path in list(ROOT.rglob("*.md")) + list(ROOT.rglob("*.json")):
    if ".git" in path.parts or path.parent in (RAW, ROOT / "raw" / "attempts"):
        continue
    text = path.read_text(encoding="utf-8", errors="ignore")
    hit = CYR.search(text)
    if hit:
        errors.append(f"{path.relative_to(ROOT)}: Cyrillic text '{hit.group(0)}'")

if errors:
    for e in errors:
        print(f"::error::{e}")
    print(f"{len(errors)} problem(s)")
    sys.exit(1)

print(
    f"consistent: {len(index)} cards, {len(rows)} README rows, "
    f"{len(list(RAW.glob('*.json')))} raw files, {len(pending)} pending"
)
