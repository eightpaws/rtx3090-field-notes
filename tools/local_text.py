#!/usr/bin/env python3
"""local_text.py - проза карточки локальной моделью на ПК, числа только из данных.

Режимы:
  calibrate  - сравнить локальную прозу с уже опубликованной карточкой по числам
               и наличию блоков; ничего не публикует
  write      - сгенерировать прозу для карточки и положить в raw/prose/<id>.json

Числа в текст попадают только из исходного JSON прогона: после генерации
делается числовой дифф, и любое число, которого нет в источнике, валит карточку.
"""
import argparse, json, re, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw" / "runs"
RESULTS = ROOT / "results"
PROSE = ROOT / "raw" / "prose"
OLLAMA = "http://127.0.0.1:11434/api/chat"
MODEL = "qwen2.5:14b-instruct-q4_K_M"

NUM = re.compile(r"\d+(?:[.,]\d+)?")


def ask(system, user, timeout=300):
    body = json.dumps({
        "model": MODEL, "stream": False, "format": "json",
        "options": {"temperature": 0, "num_predict": 700},
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}],
    }).encode()
    req = urllib.request.Request(OLLAMA, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as fh:
        d = json.load(fh)
    return d["message"]["content"]


def numbers(text):
    return {n.replace(",", ".") for n in NUM.findall(text or "")}


def blocks_ok(out, text):
    """Проверяем ключи JSON, а не маркеры: маркеры добавляет сборщик карточки."""
    need = ("result", "verdict", "does_not_show")
    missing = [k for k in need if len(str(out.get(k, "")).strip()) < 40]
    cyr = bool(re.search(r"[А-Яа-яЁё]{2,}", text))
    return missing, cyr


def data_digest(rec):
    """Сжатая выжимка чисел для промпта: только факты, без интерпретации."""
    keep = {}
    for k, v in rec.items():
        if isinstance(v, (int, float, str)) and k not in ("output", "lines", "rows"):
            keep[k] = v
    return json.dumps(keep, ensure_ascii=False, indent=1)


SYS = ("You write measurement cards in English for a public repository. "
       "Use ONLY the numbers given in the data. Never invent or round a number that is not present. "
       "Return strict JSON with keys result, verdict, does_not_show. "
       "result: 2-3 sentences restating the measurements. "
       "verdict: one sentence of conclusion tied to the threshold. "
       "does_not_show: one sentence on what the data cannot support. "
       "No Cyrillic. No markdown bullets.")


def generate(cid):
    rec = json.loads((RAW / f"{cid}.json").read_text(encoding="utf-8"))
    user = ("DATA:\n" + data_digest(rec) +
            "\n\nWrite the three blocks for the card with id " + cid + ".")
    out = json.loads(ask(SYS, user))
    return rec, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["calibrate", "write"])
    ap.add_argument("cards", nargs="+")
    a = ap.parse_args()
    PROSE.mkdir(parents=True, exist_ok=True)
    report = []
    for cid in a.cards:
        raw_p = RAW / f"{cid}.json"
        if not raw_p.exists():
            print(f"{cid}: нет raw/runs/{cid}.json"); continue
        rec, out = generate(cid)
        text = "\n".join(str(out.get(k, "")) for k in ("result", "verdict", "does_not_show"))
        src_nums = numbers(json.dumps(rec, ensure_ascii=False))
        gen_nums = numbers(text)
        invented = sorted(gen_nums - src_nums)
        missing, cyr = blocks_ok(out, text)
        row = {"card": cid, "invented_numbers": invented, "missing_blocks": missing,
               "cyrillic": cyr, "chars": len(text)}
        if a.mode == "calibrate":
            card_p = RESULTS / f"{cid}.md"
            if card_p.exists():
                cloud = card_p.read_text(encoding="utf-8")
                key = [f"{rec[k]:.3f}".rstrip("0").rstrip(".")
                       for k in ("pass_at_1", "n", "passed") if isinstance(rec.get(k), (int, float))]
                row["key_numbers_covered"] = all(k in text for k in key)
                row["cloud_chars"] = len(cloud)
        else:
            (PROSE / f"{cid}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n",
                                               encoding="utf-8", newline="\n")
        report.append(row)
        print(json.dumps(row, ensure_ascii=False))
    bad = [r for r in report if r["invented_numbers"] or r["missing_blocks"] or r["cyrillic"]]
    print(f"\nИТОГ: карточек {len(report)}, с дефектами {len(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
