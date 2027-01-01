# RTX 3090 (sm_86) - measured results

Field notes from one **RTX 3090 24 GB** running inside a Proxmox VM on the same host that served a Tesla V100
until December 2026. Every number here was measured on the card, not copied from a project README. Negative results
are published on purpose: they are the expensive part of anyone's time.

Closed experiments: **53** - 29 positive, 16 mixed, 7 negative, 1 with no measurable verdict.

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
| [3090-01](results/3090-01.md) | Baseline LLM throughput on a 24 GB card: seven models | **Positive.** On 24 GB the reason to pick a smaller model is gone: a 30B MoE is 2.5x faster than a 14B dense model and 5.3x faster than a dense 32B, because only about 3B weights are read per token. |
| [3090-02](results/3090-02.md) | SDXL at 1024 px with cuDNN enabled | **Positive.** The resolution ceiling that shaped every product-image pipeline on the V100 no longer exists: 1024 px is the new default and the card keeps 15 GiB free for a refiner, ControlNet or a second model. |
| [3090-03](results/3090-03.md) | Host-to-device bandwidth: the real ceiling for expert offload | **Mixed.** Treat 12.2 GiB/s as the offload budget. Any scheme that has to stream a gibibyte of weights per token cannot exceed roughly 12 tokens per second, so cached hot experts on the card beat streaming all of them. |
| [3090-04](results/3090-04.md) | Qwen4-35B-A3B in 4 bits does not fit 24 GB | **Negative.** Negative for "fits in 24 GB at 4 bits". For this card the choices are UD-IQ3_XXS at 17.2 GiB, or IQ4_XS with `--n-cpu-moe`, which spends the 12.2 GiB/s link measured in 3090-03. |
| [3090-05](results/3090-05.md) | Forty-five rounds of memory and core load: temperature, clocks, errors | **Positive.** The card is thermally healthy for sustained work at its stock power limit; memory traffic, not the FMA kernel, is what heats the junction (70 C versus 80 C on the same schedule). |
| [3090-06](results/3090-06.md) | MBPP pass@1: Qwen3-30B-A3B, MoE at 204 tok/s | **Positive.** Above the shipping threshold of 0.60 for a working coder on this card. |
| [3090-07](results/3090-07.md) | MBPP pass@1: Qwen2.5-32B, dense in 18.5 GiB | **Positive.** Above the shipping threshold of 0.60 for a working coder on this card. |
| [3090-08](results/3090-08.md) | MBPP pass@1: Qwen3.8-27B IQ4, dense in 13.4 GiB | **Positive.** Above the shipping threshold of 0.60 for a working coder on this card. |
| [3090-09](results/3090-09.md) | MBPP pass@1: Qwen4-35B-A3B IQ3 with 14 expert layers in RAM | **Positive.** Above the shipping threshold of 0.60 for a working coder on this card. |
| [3090-10](results/3090-10.md) | CWE classification on SecurityEval: 30B MoE names the exact class 14% of the time | **Negative.** Below the 0.50 threshold for use as an automatic security classifier. |
| [3090-11](results/3090-11.md) | CWE classification: dense 27B reaches 0.314, twice the MoE at 0.14 | **Mixed.** Below the 0.50 threshold for use as an automatic security classifier. |
| [3090-12](results/3090-12.md) | CWE classification: Qwen4-35B-A3B with expert offload leads at 0.372 | **Mixed.** Below the 0.50 threshold for use as an automatic security classifier. |
| [3090-13](results/3090-13.md) | Role substitution: 18 of 20 provocations refused after three prompt rules | **Positive.** Role holding is a prompt property, not a model property: three sentences buy ten points, and the one leak left is fixed by forbidding the echo of the rule text. |
| [3090-14](results/3090-14.md) | Factual questions across five models: the Russian-tuned 12B wins at 96.7 % | **Positive.** On factual retrieval questions a Russian-tuned 12B beats a dense 32B, which is the same lesson as on the 4060 Ti: facts are a retrieval and formatting problem, not a parameter-count problem. |
| [3090-15](results/3090-15.md) | Diff review: 0.65 precision and 0.65 recall on 40 real commits | **Mixed.** A 32B reviewer is twice as complete as the 7B measured on the V100 and still wrong about half the time: useful as a first pass that a human confirms, not as a gate. |
| [3090-16](results/3090-16.md) | English text: both models reach 91.7 %, the MoE four times faster | **Positive.** The trade-off is language-independent: the MoE buys speed and pays in wrong answers, the dense model buys accuracy and pays in latency. |
| [3090-17](results/3090-17.md) | SQL over a shop database: 15 of 20 queries right, and the errors are semantic | **Mixed.** SQL generation is at 75 % for both models: acceptable with a human reading the result, not enough for unattended analytics, and the fix is schema hints with example values, not a bigger model. |
| [3090-18](results/3090-18.md) | Product descriptions: only one model holds both length and facts | **Positive.** The description task needs a 12B, not a 32B: the winner is chosen on constraint discipline, and the strict 400-700 rule punishes rich text as hard as ignoring the task. |
| [3090-19](results/3090-19.md) | An 800-word SEO article in one pass: nobody delivers, the MoE comes closest | **Mixed.** Long-form text is a two-step job: plan and first pass on the MoE, then extend with the same context. Putting the largest model on it is the worst of the four options. |
| [3090-20](results/3090-20.md) | JSON extraction: 100 % on a 32B and 98 % on a MoE that is four times faster | **Positive.** Structured extraction goes to the MoE: 98 % at 0.69 s is the right trade, and the single miss does not justify 2.3 extra seconds per card. |
| [3090-21](results/3090-21.md) | Tool calling: three models at 25 of 25, the Russian-tuned one at 23 | **Positive.** Tool calling is not the hard part for current 14B and 30B models: the MoE at 25 of 25 in 0.71 s is the default for agent work. |
| [3090-22](results/3090-22.md) | SDXL on the card: 8.4 s per frame, 11 of 24 GB used | **Positive.** The card is not the limit for image work: SDXL-class fills half the memory, which is why the same card can host a judge or a second model next to generation. |
| [3090-23](results/3090-23.md) | Summarising wiki pages: a third of the numbers survive, and that is the format's fault | **Mixed.** Summaries for numbers need a different shape - a list of facts instead of a paragraph - and the choice of model matters less than the choice of format. |
| [3090-24](results/3090-24.md) | Classifying 300 enquiries: the big dense model wins and keeps the win on a second set | **Positive.** Classification is the one task in this repository where the biggest model is measurably better and stable, which is why the demo pipeline routes enquiries to the 32B and generation to the MoE. |
| [3090-25](results/3090-25.md) | Long context on 24 GB: only the 64k-tuned model holds 64k, and it is slow | **Mixed.** Long context on this card is a memory budget question with one working model, and the price is paid in prefill seconds, so an agent with big documents needs the 64k variant or a smaller context. |
| [3090-26](results/3090-26.md) | Catalogue translation: the 32B is the only model that keeps Latin variety names | **Positive.** Translation goes to the 32B when variety names matter, and the corrected metric is the real finding: a text check written on raw strings measures punctuation, not quality. |
| [3090-27](results/3090-27.md) | Document question answering: 39 of 40, and 80 refusals out of 80 | **Positive.** Document answers can go to the MoE: one question behind the 32B for a third of the time, and the refusal behaviour that matters is a property of the task, not the model. |
| [3090-28](results/3090-28.md) | bf16 against fp16 in diffusion: 1 % of speed, a different picture | **Negative.** SDXL checkpoints stay on fp16 on this card: bf16 gives no speed and a different picture, so it is only for models published in bf16. |
| [3090-29](results/3090-29.md) | Code search: dense vectors beat BM25 threefold, and the reranker hurts | **Positive.** The rule is by query type: rerank natural-language questions, never identifier lookups, where the cross-encoder actively destroys the exact match. |
| [3090-30](results/3090-30.md) | An agent whose first tool call fails: no model retries without a rule | **Positive.** Agent error handling is an instruction, not a capability: models do not retry unless told, which means a missing rule looks exactly like a broken tool. |
| [3090-31](results/3090-31.md) | fp8 on sm_86: not available at all | **Negative.** FP8 is closed on 24 GB Ampere: the hardware cannot do the matmul, so the promised memory and speed gains of fp8 builds do not exist here. |
| [3090-32](results/3090-32.md) | INT4 Marlin and AWQ kernels: absent from torch, blocked on vLLM | **Unstated.** This is not a measurement, it is a dependency: the INT4 question moves to the vLLM card and cannot be closed on llama.cpp or plain torch. |
| [3090-33](results/3090-33.md) | Eight clients on one 30B MoE: 2.4 times the throughput of one | **Positive.** One 24 GB card serves eight concurrent sessions of a 30B MoE, which is the real argument for the MoE over a dense 32B that would serve far fewer. |
| [3090-34](results/3090-34.md) | Two sets instead of one: the spread between sets is larger than the gap between models | **Negative.** A card closes on two sets, not one, and the honest output of a tournament is the list of ranks that repeat rather than a single percentage. |
| [3090-35](results/3090-35.md) | Four more models on the same tasks: one winner, two configuration failures | **Mixed.** JSON extraction now has two equal winners with different weights, and a zero in a table must be explained by its configuration before it is read as a result. |
| [3090-36](results/3090-36.md) | Small models: 7 to 8B are enough for extraction, not for classification | **Positive.** Extraction and simple classification do not need a 30B: a 7B is within a few points, and a model's family matters more than its size for a labelling task. |
| [3090-37](results/3090-37.md) | Four clients with 16k of context each: 19.3 seconds to first answer | **Mixed.** Four concurrent long-document sessions cost twenty seconds each: fine for a chat window with a spinner, not for a flow where a customer expects a second. |
| [3090-38](results/3090-38.md) | Retrieval over the shop corpus: 94 % hit@1, typos barely matter | **Positive.** Search on this corpus is a solved layer, which is why every later tournament measures generation: the fragments arrive. |
| [3090-39](results/3090-39.md) | The Python stack is still on CUDA 12 while llama.cpp already runs 13.2 | **Mixed.** Keep two llama.cpp builds and leave Python on CUDA 12: the migration is a project, not a step, and nothing in these measurements needs it. |
| [3090-40](results/3090-40.md) | Nineteen models on seven tasks: the best classifier is a 27B at 0.907, not the 32B | **Positive.** Route by task, not by size. The card's defaults from this table: 27B or gemma-3-12B for classification, gemma-3-12B for JSON, Qwen4 for descriptions, 27B for document questions, and a summary format that does not rely on prose if numbers matter. |
| [3090-41](results/3090-41.md) | Long context in tokens: 49047 tokens in 16.8 s, and two models stop at 32768 | **Positive.** Size context budgets in tokens against the server ceiling, not in characters. On 24 GB the practical long-document ceiling is 49k for the four 12B to 35B models measured, 32k for the 32B and 14B, and prefill time, not memory, is what a user feels. |
| [3090-42](results/3090-42.md) | Label OCR: without mmproj every image is HTTP 500, with it field accuracy 0.99 | **Positive.** A vision model is a working label reader on this card, and the failure mode to budget for is configuration, not accuracy: no mmproj is a hard 500 on every request. Unattended import wants the 30B, and the 8B is acceptable only with a human check on SKUs. |
| [3090-43](results/3090-43.md) | Six steps with failing tools: 0 of 2 chains finish without a rule, 2 of 2 with it | **Positive.** Recovery is still an instruction, not a capability, and it does not decay over a longer chain. Any agent loop shipped on this card needs the retry rule in the system prompt, because the default behaviour is to give up at the first error and look like a broken tool. |
| [3090-44](results/3090-44.md) | Four 16k requests with 256-token answers: 16.9 s wall, 14.4 s p95, zero empty replies | **Positive.** Four concurrent long-document chats fit on the card at about a quarter of a minute each, and the earlier zero was self-inflicted. Any reasoning model behind this server needs its answer budget set for the thinking block, or the client sees an empty string and blames the network. |
| [3090-45](results/3090-45.md) | Reasoning models in a narrow harness: 0 of 300, and Qwen4 Q4_K_M against IQ3 | **Negative.** Do not put a reasoning model behind a harness that does not collect the trace: it reads as a broken model, and a bigger budget only makes the trace longer. Between the two Qwen4 builds, IQ3 is the better default on this card because it wins the two tasks the shop runs at volume, and Q4_K_M stays for description writing. |
| [3090-46](results/3090-46.md) | Product descriptions: 18 of 20 for Qwen4 Q4_K_M, and the checker sets the ranking | **Mixed.** This task is a constraint exercise, not a writing exercise: pick the model that obeys the format, then fix style in the prompt. Qwen4 Q4_K_M is the pick at 18 of 20 and IQ3 is the fallback if the larger file does not fit. |
| [3090-C1](results/3090-C1.md) | Pass@1 on MBPP: five local builds at 100 tasks, and what 40 tasks hid | **Mixed.** Everything from 27B upwards lands within noise of everything else, and the same model scored 0.82 on 40 tasks and 0.71 on 200, so any pass@1 quoted on 40 tasks has to carry its interval. |
| [3090-C2](results/3090-C2.md) | CWE classification: best local build names the right class 37 % of the time | **Negative.** At 37 % exact a local model is a triage aid, not a gate; the parser must tell a wrong number, an answer of none and unparsable output apart, because each fails differently. |
| [3090-C10](results/3090-C10.md) | Gemma 4 12B bf16 on vLLM 0.36.0, TP=2 across both 3090s: 55.1 / 198.4 / 345.4 agg tok/s, 223.7 s load, 20745 MiB per card | **Positive.** Gemma 4 12B bf16 is served cleanly by vLLM 0.36.0 at 32k context on the pair - 55 to 345 agg tok/s across 1 to 8 slots with 68 to 264 ms median TTFT - but it is a two-card measurement (TP=2, 20,745 MiB per card), so it belongs in the single-3090 log only with that label attached. |
| [3090-C11](results/3090-C11.md) | One 3090 for RAG: Qwen4-35B-A3B IQ4_NL + bge-m3 + bge-reranker-v2-m3, 23036 MiB peak on GPU0 and 983 MiB on GPU1 | **Mixed.** The LLM-plus-reranker half of the RAG stack fits one 24 GB card with about 1.1 GiB to spare (peak 23,036 MiB on GPU0), but the embedder was pushed onto the second card (983 MiB on GPU1), and on this card an 8-way RAG burst is a queue, not an interactive lane: 14.6 s average wait for the first token and 4.6 tok/s per slot. |
| [3090-C12](results/3090-C12.md) | Russian TTS on one 3090: Qwen3-TTS 1.7B vs VoxCPM2, RTF 3.521 vs 0.568 and WER 10.76% vs 18.09% | **Mixed.** Neither model passes the audio gate on a 3090 as scored; VoxCPM2 is the only one that runs near real time (RTF 0.568, 6.2x faster than Qwen3-TTS) but has the worse WER (18.09% vs 10.76%), while Qwen3-TTS is the more accurate of the two and 2.3-8.2x slower than real time. |
| [3090-C13](results/3090-C13.md) | AliceTTS 0.6B RU vs Zonos3-mini on one 3090, three seeds: RTF 2.319 vs 0.622 and WER 15.09% vs 10.76% | **Mixed.** Neither model passes the audio gate as scored, but Zonos3-mini dominates AliceTTS 0.6B RU on this card - 3.7x faster synthesis (RTF 0.622 vs 2.319), lower WER (10.76% vs 15.09%) and still under 3.2 GiB peak VRAM - and is the only one close to the 0.5 RTF line. |
| [3090-C14](results/3090-C14.md) | Qwen4-35B-A3B on one 3090 with QEngine 2.7.3: 293.8 / 485.1 tok/s narrative / code, RAG add-ons cost about 2 %, 696 320 tokens of context | **Positive.** One 3090 at 320 W matches the club A-KF Gen3 row (286.9 / 445.3 at 350 W) with our checkpoint quality and vision; the RAG add-ons (1.64 GiB) cost about 2 % at 262k and 13 % of served context at a 1M request. |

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
- **Most tournaments are one set.** Card 3090-34 repeats four tasks on a second data set and shows that the spread
  between sets can be larger than the gap between models, so only rankings that repeat twice are treated as results.
- **Cards 3090-13 to 3090-39 were written on 09.12 from runs of 07-09.12.** Twelve tournament cards were moved back
  to rework by the same review (L1, L2, L3, L6, L7, G5, H12, A14, I3, R2, R3, R4), which is why some of them carry
  `Result type. Mixed.` and a re-run is queued rather than claimed.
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
- [rtx3090-dual-field-notes](https://github.com/eightpaws/rtx3090-dual-field-notes) - the same method on two RTX 3090s
  without NVLink: 11 model lanes vs the club rows, a blind judge on Russian text and code, quality packs.
- [rtx4060-field-notes](https://github.com/eightpaws/rtx4060-field-notes) - the same method on a 16 GB Ada card
  running a shop RAG assistant: 37 experiments on retrieval, rerankers and a deterministic fact layer, with the
  rig's own noise measured.

Corrections are welcome: open an issue with the number you disagree with and the setup you measured it on.
