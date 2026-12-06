# RTX 3090 (sm_86) - measured results

Field notes from one **RTX 3090 24 GB** running inside a Proxmox VM on the same host that served a Tesla V100
until December 2026. Every number here was measured on the card, not copied from a project README. Negative results
are published on purpose: they are the expensive part of anyone's time.

Closed experiments: **12** - 7 positive, 3 mixed, 2 negative.

## Test rig

| Component | Value |
|---|---|
| GPU | RTX 3090 24 GB, compute capability 8.6 (GA102), 936 GB/s, 340 W limit |
| Driver | 580.196.07 |
| Host | Proxmox VE VM - 16 vCPU (EPYC 7282), 94 GiB RAM, Ubuntu 24.04, guest of a PCIe passthrough |
| Engines | llama.cpp build-13 (commit 4f96610) built with CUDA 13.2; torch 2.15.0+cu132, diffusers 0.43.0 |
| CUDA | 13.2 from the NVIDIA apt repository; CUDA 12.9 kept only for prebuilt wheels |
| Host-device link | 12.2 GiB/s measured sustained, see 3090-03 |

Every card states its rig, the commands that were run, whether the measurement was repeated, and ships the raw
numeric output in `raw/runs/`. Where a card says `single run`, it was measured once - no error bars are implied and
none are invented.

## Why this repository exists next to the V100 one

The V100 notes describe a 16 GB card where bf16 was emulated, cuDNN had no convolution kernels, CUDA 13 dropped the
architecture and 1024 px image generation was impossible. None of that applies to Ampere, so the limits have to be
re-measured rather than inherited. The most useful single number: a 30B MoE decodes at **204 tok/s** here versus
45.7 tok/s on the V100 with experts offloaded, and a dense 32B went from 3.9 to 38.3 tok/s.

| Idea | What | Result |
|---|---|---|
| [3090-01](results/3090-01.md) | Baseline LLM throughput, seven models, GGUF 5-18 GiB | **Positive.** 30B MoE 204 tok/s, dense 32B 38.3, 7B 137.2 |
| [3090-02](results/3090-02.md) | SDXL 1024 px, cuDNN enabled, bf16 | **Positive.** 7.54 s per image, 8.9 GiB peak |
| [3090-03](results/3090-03.md) | Host-to-device bandwidth for expert offload | **Mixed.** 12.2 GiB/s sustained while sysfs reports gen1 at idle |
| [3090-04](results/3090-04.md) | Qwen4-35B-A3B UD-IQ4_XS on a 24 GB card | **Negative.** Published build is 29.8 GiB, not 20.5 GB |
| [3090-05](results/3090-05.md) | 45 rounds of memory plus core load | **Positive.** Junction 80 C, 1920 MHz, zero mismatches |
| [3090-06](results/3090-06.md) | MBPP pass@1: Qwen3-30B-A3B, MoE at 204 tok/s | **Positive.** pass@1 0.750 on 40 MBPP tasks (30 solved, 0 empty). |
| [3090-07](results/3090-07.md) | MBPP pass@1: Qwen2.5-32B, dense in 18.5 GiB | **Positive.** pass@1 0.775 on 40 MBPP tasks (31 solved, 0 empty). |
| [3090-08](results/3090-08.md) | MBPP pass@1: Qwen3.8-27B IQ4, dense in 13.4 GiB | **Positive.** pass@1 0.825 on 40 MBPP tasks (33 solved, 0 empty). |
| [3090-09](results/3090-09.md) | MBPP pass@1: Qwen4-35B-A3B IQ3 with 14 expert layers in RAM | **Positive.** pass@1 0.825 on 40 MBPP tasks (33 solved, 0 empty). |
| [3090-10](results/3090-10.md) | CWE classification on SecurityEval: 30B MoE names the exact class 14% of the time | **Negative.** Exact CWE class 0.14 on 121 samples, 4 HIGH-risk misses, 32 declared clean. |
| [3090-11](results/3090-11.md) | CWE classification: dense 27B reaches 0.314, twice the MoE at 0.14 | **Mixed.** Exact CWE class 0.31 on 121 samples, 1 HIGH-risk misses, 16 declared clean. |
| [3090-12](results/3090-12.md) | CWE classification: Qwen4-35B-A3B with expert offload leads at 0.372 | **Mixed.** Exact CWE class 0.37 on 121 samples, 1 HIGH-risk misses, 6 declared clean. |

## Limitations of this dataset

Read this before quoting a number.

- **Most points are `n=1`.** Where something was repeated, the card says so and by what mechanism (`llama-bench -r 3`
  averages three runs internally). A difference smaller than the stated spread is called noise.
- **A busy card lies.** The first batch of the baseline series ran while a leftover process held 2314 MiB and 100 %
  utilisation; it reported 49.9 tok/s for a 7B instead of 137.2 and 66.6 for the 30B MoE instead of 204.0. Those
  numbers are not published as results. Every card states the idle VRAM before the run.
- **Card, driver and engine are fixed.** Comparisons against other repositories are field comparisons, not
  controlled A/B tests.
- **`Does not show` is part of the card.** Every card names what its numbers cannot support.
- **Quality is not measured yet.** Throughput cards say nothing about whether a model is good; the queue tracks
  those runs separately.

## Reproducing

Everything is stock. Clone llama.cpp, build with `-DGGML_CUDA=ON` against CUDA 13.2, run `llama-bench` with
`-fa 1 -ngl 99 -r 3` on an idle card. Image cards use diffusers 0.43 with bf16. Raw outputs live in `raw/runs/` as
JSON, one file per card, with the exact command and environment in every record.

## Every run is logged, published or not

The card is the last step, not the first. On the rig, a run is wrapped so that its output cannot be lost:

```
/home/hermes/bin/3090log <card-id> "<what this run does>" -- <command>
```

It writes `/home/hermes/3090-runs/<card-id>-<timestamp>.json` with the command, the environment (GPU, compute
capability, driver, engine commit, VRAM at start) and the full output, whatever the exit code. A failed load is a
record too: it is how the 4-bit Qwen4 size problem in 3090-04 was caught.

`tools/pull_runs.py` copies those files into `raw/runs/` over SSH and writes `raw/pending.json` with every run that
no card references yet. That file is the to-do list: a run that nobody wrote up is visible there instead of being
lost in a scrollback buffer. The index gate refuses a raw file that is neither referenced by a card nor listed in
`raw/pending.json`.

## Related

- [v100-field-notes](https://github.com/eightpaws/v100-field-notes) - the same method on a Tesla V100 16 GB, 249
  closed experiments, including everything that Ampere made obsolete.

Corrections are welcome: open an issue with the number you disagree with and the setup you measured it on.
