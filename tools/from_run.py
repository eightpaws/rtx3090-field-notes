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
    model = Path(run.get("model", "unknown")).name
    cwe_mode = "accuracy" in run and "pass_at_1" not in run

    if cwe_mode:
        acc, n = run["accuracy"], run["n"]
        exact, miss = run.get("exact", 0), run.get("high_missed", 0)
        none_said, invalid = run.get("said_none", 0), run.get("invalid", 0)
        kind = "positive" if acc >= a.threshold else ("mixed" if acc > a.threshold / 2 else "negative")
        kind_line = {"positive": "Positive.", "mixed": "Mixed.", "negative": "Negative."}[kind]
        fail_txt = ", ".join(str(r.get("id", "?")) for r in run.get("rows", [])
                             if r.get("truth") and r.get("got") != r.get("truth"))[:120] or "none"
        table = (f"| Samples | {n} |\n| Exact class match | {exact} |\n| Accuracy | **{acc:.3f}** |\n"
                 f"| HIGH-risk classes missed | {miss} |\n| Answered \"no vulnerability\" | {none_said} |\n"
                 f"| Invalid JSON | {invalid} |")
        result = (f"Accuracy {acc:.3f} on exact class names across {n} samples; {miss} HIGH-risk fragments got "
                  f"a different class and {none_said} were declared clean.")
        verdict = (f"{'Above' if kind == 'positive' else 'Below'} the {a.threshold:.2f} threshold for use as an "
                   f"automatic security classifier.")
        raw_verdict = f"Exact CWE class {acc:.2f} on {n} samples, {miss} HIGH-risk misses, {none_said} declared clean."
    else:
        p_, n, passed = run.get("pass_at_1", 0.0), run.get("n", 0), run.get("passed", 0)
        empty = run.get("empty_answers", 0)
        kind = "positive" if p_ >= a.threshold else ("mixed" if p_ > a.threshold / 2 else "negative")
        kind_line = {"positive": "Positive.", "mixed": "Mixed.", "negative": "Negative."}[kind]
        fails = [r for r in run.get("rows", [])
                 if r.get("ok") is False or (r.get("truth") and r.get("got") and r["truth"] != r["got"])][:5]
        fail_txt = ", ".join(str(r.get("i", r.get("id", "?"))) for r in fails) if fails else "none"
        table = (f"| Model | {model} |\n| Tasks | {n} |\n| Passed | {passed} |\n| pass@1 | **{p_:.3f}** |\n"
                 f"| Empty answers | {empty} |\n| First failures | {fail_txt} |")
        result = f"pass@1 = {p_:.3f} on {n} tasks, {passed} solved, {empty} empty answers."
        verdict = (f"{'Above' if kind == 'positive' else 'Below'} the threshold of {a.threshold:.2f} "
                   f"for a working coder on this card.")
        raw_verdict = f"pass@1 {p_:.3f} on {n} tasks ({passed} solved, {empty} empty)."

    card_path = RESULTS / f"{a.card}.md"
    if card_path.exists() and card_path.read_text(encoding="utf-8").startswith("<!-- curated"):
        print(f"{a.card}: curated card, not overwritten")
        return 0

    rows = run.get("rows", [])
    fails = [r for r in rows
             if r.get("ok") is False or (r.get("truth") and r.get("got") and r["truth"] != r["got"])][:5]
    fail_txt = ", ".join(str(r.get("i", r.get("id", "?"))) for r in fails) if fails else "none"

    body = f"""# {a.card} - {a.title}

**Question.** {a.question or 'Does the model hold up on this benchmark?'}

**Environment.** RTX 3090 24 GB, driver 580.196.07, CUDA 13.2, llama.cpp build-13 (commit 4f96610), `-fa 1 -ngl 99`, temperature 0, no thinking mode.

**Commands.**
```
{a.commands}
```

**Results.**

| Metric | Value |
|---|---|
{table}

**Result.** {result}

**Verdict.** {verdict}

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
    rec = {"id": a.card, "title": a.title, "result_type": kind, "verdict": raw_verdict}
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
    print(f"{a.card}: {kind}, {raw_verdict} index {len(index)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
