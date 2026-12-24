# DeepSeek-V4.1-Flash-1214 overnight on 3× RTX 3090

The pipeline ran on December 22–23, 2026 (Moscow time) and finished at **02:48 MSK**. NInfer-all completed the extended benchmark. llamAmpere completed screening and scored below the 35 tok/s gate for the extended suite. llama.cpp failed during startup, so it has no throughput or quality score.

## Configuration

All runs used the same three RTX 3090 cards and DeepSeek-V4.1-Flash-1214 checkpoint family. The weight packs differ. This is a comparison of deployment configurations.

| Engine | Weight pack | Measured configuration |
|---|---|---|
| Project Maya v1.2.35 (`51748ca0ee99`) | Maya-XS | Uneven TP3, DSpark, 128K, parallel 8, `DS4_AR_P2P=1`, `MAYA_DS4_PEER_VMM=1`, `MAYA_DS4_DRAFT_COST=1`, `--reserve-mib 1700` |
| NInfer-all 2026-12-22.2 (`caf258c`) | WaveCut GSQ-RCO IQ2_XXS, Engram IQ4_NL | TP across devices 0,1,2, 128K, max concurrency 8, DSpark, Engram in RAM and experts in pinned host memory with a VRAM cache. Both packs passed SHA-256 verification. Startup detected peer reads on all pairs. |
| llamAmpere v0.9.2.2 | Unsloth UD-IQ1_S plus Q8_0 DSpark GGUF | Layer split, 128K, 8 slots, Q8_0 KV, flash attention, `--moe-cache auto --fit on` |
| llama.cpp b13598 (`a1798caa4`) | Same GGUFs as llamAmpere | Attempted layer split, 128K, 8 slots, Q8_0 KV, flash attention, `--moe-cache-fit --fit on -ngl 99 -ngld 99` |

## Screening

Rates are tok/s. `short_code off` averages three 600-token runs. `batch low` reports total completion tokens divided by elapsed time for one, four or eight streams. Each stream has a 400-token cap.

| Probe | Maya TP3 p8, full P2P | NInfer-all TP3 | llamAmpere | llama.cpp |
|---|---:|---:|---:|---:|
| `short_code off` | **144.2** | 120.4 | 22.7 | Startup OOM |
| `batch low` 1 / 4 / 8 | 92.7 / **142.5** / 153.2 | **97.7** / 123.9 / **156.7** | 20.5 / 43.9 / 68.2 | — |
| `realdepth` prompt tokens | 83,630 | 83,656 | 83,652 | — |
| `realdepth` requested effort | off | low | low | — |
| `realdepth` effective client prefill / decode | **2,992 / 73.1** | 1,492 / 66.6 | 126 / 13.8 | — |
| `realdepth` total time | **32.1 s** | 60.6 s | 685.7 s | — |

The `realdepth` client measures prefill to the first visible answer token. Thinking and answer buffering can affect this measurement. NInfer-all's server recorded **56.0 s TTFT and 66.4 tok/s decode** for that request, and llamAmpere recorded **126.03 tok/s prompt evaluation and 13.73 tok/s decode**. Maya used `off` on this common corpus. The earlier Maya **102K** probe is a different context size.

All batch requests completed. NInfer-all led Maya by **2.3% at eight streams** against this full-P2P profile and by **1.4%** against the earlier Maya P2P p8 `reserve=600` result of **154.5**. The batch probe was run once per stream count. At four streams Maya led NInfer-all by **15.0%**. The earlier Maya p8 baseline scored **148.6** on `short_code off`, and the tuned p1 profile scored **157.9**.

## Quality and wall-clock tests

Maya quality is the earlier v1.2.35 TP3 baseline suite. The club rows use the full-P2P p8 profile, as above.

| Probe | Maya | NInfer-all | llamAmpere |
|---|---:|---:|---:|
| Panel | 7/7 | 7/7 | 6/7 |
| HumanEval `off`, passes / wall time | **161/164**, **291.9 s** | 159/164, 369.6 s | — |
| HumanEval `low`, passes / wall time | 159/164, 1,527.7 s | **162/164**, **1,228.8 s** | — |
| Agent loop serial, passes / wall time | 9/9, 210.9 s | 9/9, **196.1 s** | — |
| Agent loop p4, passes / wall time / aggregate tok/s | 9/9, 189.1 s, **79.0** | 9/9, **174.7 s**, 62.8 | — |
| Club T=0.6 narrative / code, wall tok/s | **85.0 / 117.5** | 73.3 / 82.9 | — |
| Club T=0 narrative / code, wall tok/s | **89.4 / 130.0** | 79.3 / 86.0 | — |

NInfer-all found both needle codes in a 120,425-token prompt. Its Russian long-generation probe emitted 1,500 tokens in 22.3 s (70.2 tok/s server decode). The 16,384-token B-tree output failed to compile and contained two classes. NInfer-all recorded 0/10 refusals in each of `low` and `high`. Agent output token counts differed between runs, so task completion and elapsed time are reported beside token throughput. The overnight script's panel summary said `err` because it looked for a JSON file while the probe wrote JSON to stdout. The exported panel records come from that stdout.

## Startup and timing findings

- **NInfer-all.** On `short_code low` the client counted all 600 completion tokens after the first visible answer token and printed **385.3 tok/s**. The server measured **97.2 / 105.1 / 106.5** tok/s for those three requests. The same timing issue affects headline client decode in B-tree, needle and long generation. Check the server excerpt and probe wall time for those tests.
- **llamAmpere.** The log shows **35,169 MiB** of GPU expert cache for **109,890 MiB** of host experts. It uploaded about **59–78 GiB** of expert data per 600-token `off` request. The server measured **20.92–21.15 tok/s** on the `low` requests where the client printed **46.2**. These measurements describe the tested layer-split and cache configuration.
- **llama.cpp.** `llama-fit-params` rejected `-kvu`. The server accepted its arguments but automatic fitting aborted because `-ngl 99` was already set. Its allocation of **37,534 MiB on CUDA0** then failed. The log also shows the DSpark context-fit warning. A follow-up should run fitting without `-kvu`, leave `-ngl` at its auto default, and verify host expert placement before enabling the drafter. This follow-up was not benchmarked in the overnight run.

The [probe outputs and server excerpts](./) retain timings and test outcomes. Internal paths and generated answer samples were removed from the export.

The [December 24 retest](../../ds4_dec24/retest/README.md) measured llama.cpp b13598 after correcting the startup configuration.
