# DeepSeek-V4.1-Flash-1214 retest on 3× RTX 3090, December 24

The corrected llama.cpp b13598 run loaded Unsloth UD-IQ1_S and the Q8_0 DSpark drafter on all three GPUs. The model used layer split, 128K unified Q8_0 KV, eight slots, flash attention, host MoE weights, and automatic target layer placement. The fitter was run without `-kvu`. The server was started with `-kvu`, `--cpu-moe`, and `--moe-cache-fit`, with the target layer count left on auto.

| Engine and profile | Short code `off`, tok/s | Batch `low` 1 / 4 / 8, aggregate tok/s | Real text `off` ~83.6K, prefill / decode tok/s | Wall |
|---|---:|---:|---:|---:|
| Maya v1.2.35 TP3 p8, full P2P | 144.2 | 92.7 / 142.5 / 153.2 | 2,992 / 73.1 | 32.1 s |
| Maya v1.2.39 TP3 p8, full P2P | 148.3 | 94.0 / 139.1 / 148.9 | 2,940 / 84.5 | 32.0 s |
| NInfer-all 2026-12-24.5 TP3 | 129.3 | 78.6 / 124.3 / 172.0 | 1,616 / 79.6 | 55.5 s |
| llama.cpp b13598, layer split, host experts | 29.6 | 24.7 / 28.1 / 24.9 | 182 / 23.3 | 471.4 s |
| llama.cpp b13683, same flags and weights | 58.1 | 43.1 / 72.0 / 87.7 | 718 / 34.3 | 125.2 s |
| llamAmpere v0.9.3, layer split, host experts | 22.6 | 18.2 / 43.6 / 62.4 | — | — |

Maya used Maya-XS, llama.cpp and llamAmpere used Unsloth UD-IQ1_S, and NInfer-all used WaveCut IQ2_XXS with IQ4_NL Engram in RAM. The long-text prompts range from 83,626 to 83,630 tokens, with thinking disabled and a 300-token output cap. Batch results include all completion tokens and use elapsed time per wave. The llama.cpp batch requests under `low` reported completion tokens and no errors, with no first visible answer token recorded.

The corrected setup used **11,417 / 11,321 / 8,403 MiB** at readiness and passed **6/7** panel cases. Maya was **4.87×** faster for short code and **6.15×** faster for batch size eight on these configurations. The b13598 log records that the DFlash context fitting warning was followed by a successful load. It also reports disabled fused DeepSeek HC-pre kernels with this layer placement.

b13683 (`d5805a310`) passed **7/7** panel cases. Its fitter sized the GPU MoE cache to **20,626 MiB**, used pinned host weights and picked a 4,096-token main microbatch while keeping the draft microbatch at 512. Compared with b13598, short-code throughput rose **1.96×**, aggregate batch-eight throughput rose **3.52×**, and the real-text request went from **471.4 s to 125.2 s**. Maya v1.2.35 finished the same corpus probe in **32.1 s**. The build includes the upstream [DFlash context-fit change](https://github.com/ggml-org/llama.cpp/pull/35189).

## Other engine updates

- **Maya v1.2.39 (`cc01646`).** The same Maya-XS TP3 p8 profile with DSpark used **1,347.5 MB** of direct P2P all-reduce buffers. The wrapper detected insufficient free VRAM on the first startup and restarted with another **1,024 MiB** of headroom on CUDA0. Short-code decode improved from 144.2 to 148.3 tok/s, and long-text decode improved from 73.1 to 84.5 tok/s. Batch-eight throughput fell from 153.2 to 148.9 tok/s. Panel **7/7**. [Upstream release](https://github.com/mw00/project-maya/releases/tag/v1.2.39)
- **NInfer-all 2026-12-24.5 (`5ee8ce9`).** TP3, host experts, RAM Engram and DSpark on up to two concurrent decode requests. Short-code decode rose from 120.4 to 129.3 tok/s and batch eight rose from 156.7 to **172.0 tok/s** (+9.8%) versus 2026-12-22.2. Panel **7/7**. The older NInfer-all long-text run used `low`, while this run used `off`. [Upstream release](https://github.com/iamwavecut/ninfer-all/releases/tag/2026-12-24.5)
- **llamAmpere v0.9.3 (`11715125e`).** Layer split, host MoE weights and a 35,169 MiB automatic GPU expert cache. Short code held at 22.6 tok/s versus 22.7 on v0.9.2.2, and batch eight fell from 68.2 to 62.4 tok/s. Panel **6/7**. The v0.9.3 run covered screening and panel only. [Upstream release](https://github.com/JakeATX/llamAmpere/releases/tag/v0.9.3)

The [probe logs](llama-b13598/) include startup, allocation on each GPU, the fitter response and the outcome of each test. The [launch script](../../../scripts/llama-ds41-3x3090.sh) provides separate fit and serve commands.
