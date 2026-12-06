# Contributing

This repository is a measurement log, not a library. The most useful contribution is a disagreement backed by a
number.

## What makes a card acceptable

Every file in `results/` carries these blocks, in this order:

| Block | Content |
|---|---|
| `**Question.**` | what was measured and why it is not obvious |
| `**Environment.**` | GPU, driver, engine build, CUDA, Pytorch, and the VRAM at start |
| `**Commands.**` | the exact command line from the run, not a paraphrase |
| `**Results.**` | numbers, tables, artefacts |
| `**Result.**` | the measurements restated in prose |
| `**Verdict.**` | one sentence of conclusion |
| `**Result type.**` | `Positive.`, `Mixed.` or `Negative.` |
| `**Does not show.**` | what the numbers cannot support |
| `**Raw.**` | a link to `raw/runs/<id>.json` that exists, or an honest line that nothing was kept |

A card without `Does not show` is not finished. A card whose claim is not in `Result` is not finished either.

## Raw data

One JSON per run in `raw/runs/`, named after the card. Keep the command, the environment and the full output. If a
run was made and no card was written yet, it still goes into `raw/runs/` and gets a line in `raw/pending.json`, so it
is visibly waiting rather than silently lost.

## Rules the CI enforces

1. every card is in `raw/index.json` or marked `<!-- unpublished: reason -->` on its first line;
2. no index record without a card, no duplicate ids;
3. the README counter and the README table match the index;
4. every `raw/runs/<file>` reference resolves;
5. every file in `raw/runs/` is either referenced by a card or listed in `raw/pending.json`;
6. no Cyrillic anywhere: this repository is English only, so the numbers are findable.

Local check: `python tools/check_index.py`.

## Language

English only, in cards, README, code comments and raw files. A Russian-language version of the same material lives
in a private wiki; it is not mirrored here.

## Numbers

- One run is one run. Write `single run` instead of inventing an error bar.
- A difference within the stated spread is noise, call it noise.
- A busy card invalidates the measurement: state the idle VRAM, and if another process held the GPU, discard the
  run instead of publishing it.
