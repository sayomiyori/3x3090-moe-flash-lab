# DeepSeek-V4.1-Flash-1214 retest on 3× RTX 3090, December 24

The corrected llama.cpp b13598 run loaded Unsloth UD-IQ1_S and the Q8_0 DSpark drafter on all three GPUs. The model used layer split, 128K unified Q8_0 KV, eight slots, flash attention, host MoE weights, and automatic target layer placement. The fitter was run without `-kvu`. The server was started with `-kvu`, `--cpu-moe`, and `--moe-cache-fit`, with the target layer count left on auto.

| Engine and profile | Short code `off`, tok/s | Batch `low` 1 / 4 / 8, aggregate tok/s | Real text `off` ~83.6K, prefill / decode tok/s | Wall |
|---|---:|---:|---:|---:|
| Maya v1.2.35 TP3 p8, full P2P | 144.2 | 92.7 / 142.5 / 153.2 | 2,992 / 73.1 | 32.1 s |
| llama.cpp b13598, layer split, host experts | 29.6 | 24.7 / 28.1 / 24.9 | 182 / 23.3 | 471.4 s |
| llama.cpp b13683, same flags and weights | 58.1 | 43.1 / 72.0 / 87.7 | 718 / 34.3 | 125.2 s |

Maya used Maya-XS and llama.cpp used Unsloth UD-IQ1_S. The long-text prompts were 83,630 and 83,626 tokens respectively, both with thinking disabled and a 300-token output cap. Batch results include all completion tokens and use elapsed time per wave. No visible answer token was recorded for the b13598 batch requests under `low`, so their visible TTFT is absent even though all requests reported completion tokens and no errors.

The corrected setup used **11,417 / 11,321 / 8,403 MiB** at readiness and passed **6/7** panel cases. Maya was **4.87×** faster for short code and **6.15×** faster for batch size eight on these configurations. The b13598 log records that the DFlash context fitting warning was followed by a successful load. It also reports disabled fused DeepSeek HC-pre kernels with this layer placement.

b13683 (`d5805a310`) passed **7/7** panel cases. Its fitter sized the GPU MoE cache to **20,626 MiB**, used pinned host weights and picked a 4,096-token main microbatch while keeping the draft microbatch at 512. Compared with b13598, short-code throughput rose **1.96×**, aggregate batch-eight throughput rose **3.52×**, and the real-text request went from **471.4 s to 125.2 s**. Maya v1.2.35 finished the same corpus probe in **32.1 s**. The build includes the upstream [DFlash context-fit change](https://github.com/ggml-org/llama.cpp/pull/35189).

The [probe logs](llama-b13598/) include startup, allocation on each GPU, the fitter response and the outcome of each test. The [launch script](../../../scripts/llama-ds41-3x3090.sh) provides separate fit and serve commands.
