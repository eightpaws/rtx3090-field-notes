#!/usr/bin/env python3
"""from_run.py - превращает JSON прогона харнесса в карточку репозитория.

Что делает:
  1. пишет results/<id>.md со всеми обязательными блоками (Result, Verdict,
     Result type, Does not show, Raw) на английском;
  2. копирует сырьё в raw/runs/<id>.json;
  3. обновляет raw/index.json и строку в таблице README, пересчитывает счётчик.

Порог берётся из аргумента: ниже - Mixed или Negative, выше - Positive.
Ручные правки карточки защищены маркером <!-- curated: do not overwrite -->.

Использование:
  python tools/from_run.py run.json 3090-06 --title "..." --model-path ... --threshold 0.6
"""
import argparse, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS, RAW, INDEX, README = ROOT / "results", ROOT / "raw" / "runs", ROOT / "raw" / "index.json", ROOT / "README.md"


def verdict_of(p, threshold):
    if p >= threshold:
        return "positive", "Positive."
    if p > threshold / 2:
        return "mixed", "Mixed."
    return "negative", "Negative."


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("card")
    ap.add_argument("--title", required=True)
    ap.add_argument("--threshold", type=float, default=0.6)
    ap.add_argument("--question", default="")
    ap.add_argument("--commands", default="python3 bin/harness_mbpp.py --model <model> --n <n>")
    ap.add_argument("--does-not-show", default="One model per card, MBPP only, temperature 0; no other benchmark families, no human review of the answers.")
    a = ap.parse_args()

    run = json.loads(Path(a.run).read_text(encoding="utf-8"))
    p, n, passed = run.get("pass_at_1", 0.0), run.get("n", 0), run.get("passed", 0)
    empty = run.get("empty_answers", 0)
    model = Path(run.get("model", "unknown")).name
    kind, kind_line = verdict_of(p, a.threshold)

    card_path = RESULTS / f"{a.card}.md"
    if card_path.exists() and card_path.read_text(encoding="utf-8").startswith("<!-- curated"):
        print(f"{a.card}: curated card, not overwritten")
        return 0

    rows = run.get("rows", [])
    fails = [r for r in rows
             if r.get("ok") is False or (r.get("truth") and r.get("got") and r["truth"] != r["got"])][:5]
    fail_txt = ", ".join(str(r.get("i", r.get("id", "?"))) for r in fails) if fails else "none"

    body = f"""# {a.card} - {a.title}

**Question.** {a.question or 'Does the model solve MBPP tasks reliably enough to be used as the working coder on this card?'}

**Environment.** RTX 3090 24 GB, driver 580.196.07, CUDA 13.2, llama.cpp build-13 (commit 4f96610), `-fa 1 -ngl 99`, temperature 0, no thinking mode.

**Commands.**
```
{a.commands}
```

**Results.**

| Metric | Value |
|---|---|
| Model | {model} |
| Tasks | {n} |
| Passed | {passed} |
| pass@1 | **{p:.3f}** |
| Empty answers | {empty} |
| First failures | {fail_txt} |

**Result.** pass@1 = {p:.3f} on {n} MBPP tasks, {passed} solved, {empty} empty answers. {kind_line}

**Verdict.** {'Above' if kind == 'positive' else 'Below'} the shipping threshold of {a.threshold:.2f} for a working coder on this card.

**Result type.** {kind_line}

**Does not show.** {a.does_not_show}

**Raw.** [raw/runs/{a.card}.json](../raw/runs/{a.card}.json)
"""
    RESULTS.mkdir(parents=True, exist_ok=True)
    card_path.write_text(body, encoding="utf-8", newline="\n")
    RAW.mkdir(parents=True, exist_ok=True)
    (RAW / f"{a.card}.json").write_text(json.dumps(run, ensure_ascii=False, indent=1) + "\n",
                                        encoding="utf-8", newline="\n")

    index = json.loads(INDEX.read_text(encoding="utf-8")) if INDEX.exists() else []
    rec = {"id": a.card, "title": a.title, "result_type": kind,
           "verdict": f"pass@1 {p:.3f} on {n} MBPP tasks ({passed} solved, {empty} empty)."}
    index = [r for r in index if r["id"] != a.card] + [rec]
    index.sort(key=lambda r: (len(r["id"]), r["id"]))
    INDEX.write_text(json.dumps(index, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")

    readme = README.read_text(encoding="utf-8")
    row = f"| [{a.card}](results/{a.card}.md) | {a.title} | **{kind_line}** {rec['verdict']} |"
    lines = [l for l in readme.splitlines() if f"[{a.card}](results/" not in l]
    # вставляем после последней строки таблицы результатов
    idx = max((i for i, l in enumerate(lines) if l.startswith("| [3090-")), default=None)
    if idx is None:
        lines.append(row)
    else:
        lines.insert(idx + 1, row)
    text = "\n".join(lines) + "\n"
    counts = {t: sum(1 for r in index if r["result_type"] == t) for t in ("positive", "mixed", "negative")}
    text = re.sub(r"Closed experiments: \*\*\d+\*\* - \d+ positive, \d+ mixed, \d+ negative",
                  f"Closed experiments: **{len(index)}** - {counts['positive']} positive, "
                  f"{counts['mixed']} mixed, {counts['negative']} negative", text)
    README.write_text(text, encoding="utf-8", newline="\n")
    print(f"{a.card}: {kind}, pass@1 {p:.3f}, index {len(index)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
