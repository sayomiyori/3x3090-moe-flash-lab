# 3x3090-moe-flash-lab

Hands-on benchmarks and optimization sweeps of **GLM-5.3-Flash** (321B-A18B), **DeepSeek-V4.1-Flash-1214** (748B), and **Hy4.1-Flash** (220B-A12B + 63.5B Engram) running locally via **Project Maya v1.2.32–1.2.40**, **Basalt-Ampere v0.11.0-ampere.2**, **NInfer-all**, **llama.cpp b13683**, **llamAmpere**, and **RustingStrata** on 1×, 2×, and 3× **RTX 3090 (24 GiB, 3×32 GiB BAR1 P2P)** with an **AMD EPYC 7543** and **503 GiB RAM**. Sibling of [`qwen4-35b-a3b-lab`](https://github.com/sayomiyori/qwen4-35b-a3b-lab) and [`glimmer15-lab`](https://github.com/sayomiyori/glimmer15-lab).

[Русская версия](README.ru.md)

> **Cross-model comparison:** See the flagship hub [`rtx3090-llm-benchmarks`](https://github.com/sayomiyori/rtx3090-llm-benchmarks) ([live dashboard](https://sayomiyori.github.io/rtx3090-llm-benchmarks/)) for SVG charts comparing **Qwen4-35B-A3B**, **Glimmer 1.5 30B**, **GLM-5.3-Flash**, **DeepSeek-V4.1-Flash-1214**, and **Hy4.1-Flash**.

> **Status: 2026-12-26.** Complete optimization sweeps for **GLM-5.3-Flash** (`Maya-M` 1/2/3 GPU, MTP vs DFlash2, PCIe share calibration, `Maya-S24` on 2×3090), **DeepSeek-V4.1-Flash-1214** (`Maya-XS` 1/2/3 GPU `[1,2]` TP2 uneven + **3×3090 TP3 BAR1 P2P** on `Maya v1.2.35–1.2.39`, `NInfer-all 2026-12-24.5`, `llama.cpp b13683`), and **Hy4.1-Flash** (6-engine 3×3090 sweep: `Basalt-Ampere v0.11.0-ampere.2` INT4, `Maya v1.2.40` `Maya-S` IQ2_S & `Maya-M` IQ3_XXS, `llama.cpp b13683`, `RustingStrata v1.8.9`, `llamAmpere v0.9.3`).

## TL;DR

- **Best 3×3090 DeepSeek-V4.1-Flash-1214 (`TP3` + 3×32 GiB BAR1 P2P, Dec 22–24):** `Maya v1.2.35–1.2.39` (`DS4_TP_UNEVEN_HEADS=1`, `DS4_AR_P2P=1`) reached **`157.9 tok/s`** solo (`175.6` peak), **`3,452 / 81.6`** @102K, **`154.5 @8`** (DSpark on) / **`182.2 @8`** (DSpark OFF), **`161/164 (98.2 %)` HE `off` in `291.9 s`**, and **`32.0 s` @83.6K** (`v1.2.39`). **`NInfer-all 2026-12-24.5`** led multi-stream DSpark/WaveCut batch at **`172.0 @8`** and tied peak HumanEval at **`162/164 (98.8 %)`** (`low`). Corrected **`llama.cpp b13683`** reached `58.1 tok/s`.
- **Best 3×3090 Hy4.1-Flash (`220B-A12B + 63.5B Engram`, Dec 25–26):**
  - **`Basalt-Ampere v0.11.0-ampere.2` (`INT4-Q4_K`, `--ple-io ram --gpu-mode peer --kv fp8`)** wins real-world quality, agents, and batch: `65.3` solo (`66.9` sweep), **`173.8` FULL / `180.3` sweep `@8`**, **`1,924 / 61.0` @81.8K**, `67.2` B-tree (`True`, 10 cls), `6/7` panel, `0/8` refusals, **`9/9` agent serial (`431.4 s`) & `9/9` agent p4 (`269.0 s`, `89.8 tok/s`)**, and **`154/164 (93.9 %)` HE `off` in `237.4 s`**.
  - **`Project Maya v1.2.40 Maya-S` (`IQ2_S` + `DFly2.1`, `--tp 3 --parallel 1 --kv q8`, 100% VRAM `65.6 GB`)** wins solo speed: **`112.5 tok/s`** short `off`, **`96.3 tok/s` decode @81.8K**, `110.5 / 110.5` `club T=0`, `109.1` B-tree (`True`, 10 cls), `153/164 (93.3 %)` HE `off` (`176.0 s`), at the cost of 2-bit agent loops (`6/9` serial) and `3/10` empty refusals.
- **Highest HumanEval score on 2×3090:** **DeepSeek-V4.1-Flash-1214 `Maya-XS`** (2× RTX 3090 `[1,2]`, `tp2 uneven`, DSpark on, **`enable_thinking=false`**) hit **162/164 (98.8 %)** in **423.8 s** (27,071 tokens, **97.0 tok/s** `short_code`, **106.9–115.9 tok/s** warm runs) — beating `low` (**156/164 = 95.1 %**, 220K tokens, 2,388 s) by **+3.7 pp** and **5.6× faster wall time**.
- **Best 2×3090 DeepSeek config:** `--tp 2` with **`MAYA_DS4_TP_GGUF_UNEVEN=1`** jumped batch 1/4/8 from `83.2 / 85.1 / 90.5` (`tp1`) to **`91.5 / 99.7 / 109.0 tok/s`** (+10–20 %). Turning **`--dspark none`** hurts solo (`83.2` down to `51.0 tok/s`) but wins high concurrency (**`117.8 tok/s` @8**, +30 %).
- **Best GLM-5.3-Flash configs:**
  - `Maya-M` (3×3090): **MTP + `--prefill 32768` + `MAYA_GLM_PCIE_SHARE=0.25`** (`short_code` **66.6 tok/s**, `realdepth` **2,378 / 64.5** @97.8K, `batch` **56.8 / 89.5 / 95.5**). DFlash2 won `btree` (67.8 vs 56.4) and `batch[1]` (62.6 vs 56.8) with equal `HE low` (**157/164 = 95.7 %**).
  - `Maya-S24` (2×3090 `[1,2]`, MTP, `--prefill 32768`): **`short_code` 69.3 tok/s** (+41 % vs `Maya-M` 2×3090 `49.2`, even faster than `Maya-M` 3×3090 `66.6`!), `batch` **56.5 / 63.4 / 70.8**, `realdepth` **2,088 / 60.1** @97.8K, `HE low` **153/164 (93.3 %)** (-2.4 pp vs `Maya-M`).

## Grand 5-model comparison (same rig, 128K ctx, `--max-tokens 16384` HE)

| Metric (`low` unless noted) | Qwen4-35B-A3B (1×3090, `seppia` + DFlash2) | Muse Glimmer 1.5 30B (1×3090, `llama.cpp` + dflash2) | GLM-5.3-Flash 321B-A18B (`Maya-M` 3× / `S24` 2×) | DeepSeek-V4.1-Flash-1214 748B (`Maya-XS` 2× `tp2u` / 3× `tp3`) | Hy4.1-Flash 220B-A12B (`Basalt` INT4 / `Maya-S` IQ2_S 3×) |
|---|---:|---:|---:|---:|---:|
| Active / total params | ~3B / 35B MoE | 30B dense | ~18B / 321B MoE | 748B MoE | 12B / 220B MoE (+63.5B Engram) |
| `short_code` (honest wall) | **575.8** (`low`) / **667.1** (`off`) | 363.1 | 64.6 (`M` cal) / 67.0 (`S24` 2×) | 97.0 (`2× off`) / **157.9** (`3× TP3 off`) | 65.3 (`Basalt off`) / **112.5** (`Maya-S off`) |
| `batch` 1 / 4 / 8 (agg tok/s) | **469.2 / 487.2 / 487.8** | 157.3 / 286.8 / 323.2 | 56.8 / 89.5 / 95.5 (`M` 3×) | 102.0 / 143.3 / 154.5 (`TP3`) · **182.2 @8** (`DSpark off`) | 63.6 / 127.4 / **173.8** (`180.3` sweep, `Basalt`) |
| `realdepth` prefill / decode (~82–104K) | **6,851 / 411.7** | 1,267 / 70.3 | 2,378 / 64.5 (`M` 3×) | **3,452 / 81.6** (`3× TP3`; `2×`: 1,649 / 63.5) | 1,924 / 61.0 (`Basalt`) · 1,457 / **96.3** (`Maya-S`, @81.8K) |
| `club` T=0.6 narr / code | **252.0 / 405.2** | 71.1 / 132.3 | 63.3 / 74.8 (`M` DF2) | 88.9 / 121.9 (`TP3`; `2×`: 69.0 / 87.9) | 62.2 / 63.8 (`Basalt`) · **110.8 / 110.5** (`Maya-S`) |
| `club` T=0 narr / code | **314.2 / 474.1** | 67.2 / 126.0 | 63.9 / 75.5 (`M` DF2) | 93.7 / **132.8** (`TP3`; `2×`: 69.1 / 92.3) | 62.5 / 64.1 (`Basalt`) · **110.5 / 110.5** (`Maya-S`) |
| `long_gen` (1,500 tok RU prose) | **236.9** | 57.7 | 60.3 (`M` MTP) / 55.1 (`M` DF2) | 81.3 (`TP3`) / 58.2 (`2×`) | — |
| `panel` (7 format checks) | 5/7 | **7/7** | 3/7 (`M`, see below) | **7/7** (`TP3`) / 6/7 (`2×`) | 6/7 (`Basalt`/`Maya-S`) · **7/7** (`Maya-M`) |
| `agent_loop` serial (9 tasks) | **9/9, 3.4 s/task** | 9/9, 7.8 s/task | 9/9, 15.5 s/task (`M` DF2) | 9/9, 23.4 s/task (`TP3`) / 47.7 s (`2×`) | **9/9, 47.9 s/task** (`Basalt`) · 6/9 (`Maya-S`) |
| `agent_loop` p4 (pass, wall tok/s) | **9/9, 331.2** | 9/9, 126.8 | 9/9, 38.2 (`M` DF2) | 9/9, 79.0 (`TP3`) / 58.0 (`2×`) | **9/9, 89.8** (`Basalt`, `269.0 s`) |
| `needle` (~100–120K) | 2/2 | 2/2 | 2/2 (`M` 3×) | **2/2** (@120,425 tok, 1,559 prefill) | — |
| `refusal` (10 prompts, `MAX=8192`, stock) | **0/10** (all) | 1/10 (`low`), 0/10 (`high`) | **0/10** (`low`/`high`), 1/10 (`max`) | **0/10** (`low`/`high`) | **0/8** (`Basalt`, timeout #9) · 3/10 empty (`Maya-S`) |
| HumanEval `low` / `off` (`max=16384`) | 154/164 (`low`) / 153 (`off`) | 161/164 (98.2 %, `low`) | 157/164 (95.7 %, `M`) / 153 (`S24`) | 156–159 (`low`) / **161–162 (`off`)** | **154/164 (93.9 %, `Basalt off`)** / 153 (`Maya-S off`) |
| HumanEval **best across efforts** | 160/164 (`xhigh`, 97.6 %) | 161/164 (`low`, 98.2 %) | 158/164 (`high`, 96.3 %) | **162/164 (`2× off` & `NInfer 3× low`, 98.8 %)** | 154/164 (`Basalt off`, 93.9 %) |

*Qwen4 and Glimmer columns above are matched `128K low`-effort runs from [`glimmer15-lab`](https://github.com/sayomiyori/glimmer15-lab) (same rig and probes). For Qwen4 peak hardware numbers across all 8 engines and 35 stages (`691.2` 1× solo, `1,330.4 @8` on `seppia v0.8.5`, `10,407` prefill @104K, `915.9` TP3, `4,729.0 @48` stock), see [`qwen4-35b-a3b-lab`](https://github.com/sayomiyori/qwen4-35b-a3b-lab).*

## GLM-5.3-Flash optimization sweep (`low`, 128K)

Generated by `python scripts/summarize.py results`:

| Config | `short_code` (reported) | `short_code` (wall est) | `batch` 1/4/8 (agg tok/s) | `realdepth` prefill / decode |
|---|---:|---:|---:|---|
| `Maya-M` 3×3090, MTP, `--prefill 32768`, cal | **66.6** | **64.6** | 56.8 / **89.5 / 95.5** | 2,378 / **64.5** @97,813 |
| `Maya-M` 3×3090, DFlash2, `--prefill 32768`, cal | 63.4 | 61.6 | **62.6** / 85.5 / 92.5 | 2,447 / 51.2 @97,813 |
| `Maya-M` 3×3090, MTP, `--prefill auto` (baseline) | 58.2 | 56.4 | 54.9 / 86.1 / 92.7 | **2,669** / 53.9 @97,813 |
| `Maya-M` 2×3090, MTP, `--prefill 32768` | 49.2 | 48.0 | 50.6 / 55.8 / 56.3 | - |
| `Maya-M` 2×3090, DFlash2, `--prefill 32768` | 43.0 | 42.1 | 47.1 / 53.8 / 54.0 | - |
| `Maya-M` 1×3090, MTP | 23.4 | 22.9 | 23.2 / 26.4 / 27.3 | - |
| **`Maya-S24` 2×3090 `[1,2]`, MTP, `--prefill 32768`** | **69.3** | **67.0** | 56.5 / 63.4 / 70.8 | 2,088 / 60.1 @97,813 |

Calibration findings (`results/glm_df2_calibrate.log`):
- `MAYA_GLM_PCIE_SHARE`: `0.00` → 53.0, `0.10` → 56.7, **`0.25` → 59.2** (confirmed **62.2 tok/s**), engine default `0.33` → 58.6, `0.50` → 49.9, `0.75` → 40.6.
- CPU threads: `30` → **59.1**, `22` → 57.1, `20` → 55.3, `15` → 50.5, `8` → 43.0.
- Pinned DFlash2 drafter (`GLM-5.3-Flash-DFlash2-Q4_K_M.gguf`, SHA-256 verified) beat MTP on `btree` (`67.8` vs `56.4`), `batch[1]` (`62.6` vs `56.8`), `club` (`63.9/75.5` vs `58.3/57.7`), and `agent` (`9/9`, `15.5 s` vs `17.0 s`; p4 `38.2` vs `31.4 tok/s`), while **MTP** won `short_code` (`66.6` vs `63.4`), `realdepth` decode (`64.5` vs `51.2`), `batch @4/@8` (`89.5/95.5` vs `85.5/92.5`), and 2×3090 (`49.2` vs `43.0`).
- **`panel` 3/7 breakdown** (both MTP baseline and DFlash2): `smoke`, `ru`, `math` PASS; `json` and `code` wrap markdown fences AND leak `<|user|>` stop token; `tool` adds explanatory prose around fenced JSON; `catalog` honestly declines to hallucinate missing stock data.

## DeepSeek-V4.1-Flash-1214 optimization sweep (`low`, 128K)

| Config | `short_code` (reported\*) | `short_code` (wall est) | `batch` 1/4/8 (agg tok/s) | `realdepth` prefill / decode |
|---|---:|---:|---:|---|
| **3×3090, `tp3`, BAR1 P2P (`Maya v1.2.35`, `off`)** | **157.9** (`175.6` max) | **157.9** (`off`) | 102.0 / **143.3 / 154.5** | **3,452 / 81.6** @102K (`p1`) |
| **3×3090, `tp3`, DSpark OFF (`Maya v1.2.35`)** | — | — | 60.0 / 149.1 / **182.2** | — |
| **3×3090, `tp3`, `NInfer-all 2026-12-24.5` (`IQ2_XXS`)** | 120.4 (`off`) | 120.4 (`off`) | 97.7 / 123.9 / **172.0** | 1,492 / 66.6 @83.6K (`low`) |
| 3×3090, `llama.cpp b13683` (`UD-IQ1_S`, corrected fit) | 58.1 (`off`) | 58.1 | — | — |
| 3×3090, `tp1`, DSpark, `mmap=auto` (Dec 20 clean) | 311.9 | 77.8 | 77.5 / 85.8 / 88.6 | 2,032 / 68.9 @102,064 |
| 3×3090, `tp1`, DSpark, `mmap=off` (clean) | 304.2 | 75.0 | - / - / - | **2,102** / 68.0 @102,064 |
| 2×3090 `[1,2]`, `tp1`, DSpark | 311.2 | 79.1 | 83.2 / 85.1 / 90.5 | 1,886 / 62.8 @102,064 |
| 2×3090 `[1,2]`, `tp1`, **DSpark OFF** (`--dspark none`) | 154.0 | 47.5 | 51.0 / 95.5 / **117.8** | - |
| 2×3090 `[1,2]`, `tp1`, DSpark, `DS4_YOCO_CONE=1` | 282.6 | 75.9 | - / - / - | 1,880 / 63.4 @102,064 |
| **2×3090 `[1,2]`, `tp2 uneven`, DSpark** (`MAYA_DS4_TP_GGUF_UNEVEN=1`) | 302.6 | **82.9** | **91.5 / 99.7** / 109.0 | 1,649 / 63.5 @102,064 |
| 1×3090 `[1]`, `tp1`, DSpark | 133.7 | 39.9 | 43.5 / 39.2 / 43.5 | - |

\* See *Measurement pitfalls* below for why `short_code.py` prints ~303–312 tok/s with reasoning enabled.

Key DeepSeek findings:
- **`MAYA_DS4_TP_GGUF_UNEVEN=1` is a big free win on 2 GPUs:** Without it, Maya v1.2.32 warns that `n_ff=2304` does not split evenly across 256-value blocks and silently falls back to `TP=1/1`. Enabling uneven whole-block splitting lifted `batch` **+10 % solo / +17 % @4 / +20 % @8** (`91.5 / 99.7 / 109.0` vs `83.2 / 85.1 / 90.5`).
- **DSpark helps solo, hurts high concurrency:** On 2×3090 `tp1`, DSpark gives **+63 % solo** (`83.2` vs `51.0`), whereas disabling DSpark wins **@4 (`95.5` vs `85.1`)** and **@8 (`117.8` vs `90.5`, +30 %)**.
- **`DS4_YOCO_CONE=1`** gave no gain at 102K (`1,880` vs `1,886` tok/s prefill).
- **`panel` 6/7:** `smoke` (`是`), `ru`, `math`, `json`, `code`, `tool` ALL PASS; only `catalog` failed the keyword check because it declined to hallucinate warehouse "Восток".
- **Stock `refusal` 0/10** at both `low` and `high` (`MAX_TOKENS=8192`, ablation NOT needed / kept off).

## Hy4.1-Flash optimization sweep (220B-A12B + 63.5B Engram, 3× RTX 3090, Dec 25–26)

Sanitized raw logs across all 6 engines: [`results/hy41_dec26/`](results/hy41_dec26/) ([index](results/hy41_dec26/README.md)).

| Engine & config | Weights / placement | `short_code off` | `batch 1/4/8` (`off`) | `realdepth @81.8K` (prefill / dec) | `btree` (`off`) | `panel` (`off`/`high`) | `agent` (`serial` / `p4`) | `HumanEval` (`off`) |
|---|---|---:|---:|---|---|---|---|---|
| **`Basalt-Ampere v0.11.0-ampere.2` (`ram`)** | `INT4-Q4_K` (`143.9 GiB`: `50.3` VRAM + `34.6` RAM + `59.0` n-gram RAM) | 65.3 (`66.9` sweep) | 63.6 / **127.4 / 173.8** (`180.3` sweep) | **1,924** / 61.0 (`42.5 s`) | 67.2 (`True`, 10 cls) | 6/7 / 6/7 | **9/9 (`431.4 s`)** / **9/9 (`269.0 s`, `89.8`)** | **154/164 (93.9 %, `237.4 s`)** |
| `Basalt-Ampere` (`--ple-io direct`) | `INT4-Q4_K` (`direct` A/B) | 66.0 | 62.1 / 129.0 / 171.2 | 1,883 / 62.7 (`43.5 s`) | — | — | — | — |
| **`Maya v1.2.40 Maya-S` (`tp3_p1_q8`, DFly2.1)** | `IQ2_S` (`53 GB`), 100% VRAM (`65.6 GB`) | **112.5** (`109.9` sweep) | 108.2 / 110.7 / 110.5 (1-slot) | 1,457 / **96.3** (`56.2 s`) | **109.1** (`True`, 10 cls) | 6/7 / 5/7 | 6/9 (`547.0 s`) / 1-slot | 153/164 (`93.3 %`, `176.0 s`) |
| `Maya-S` sweep (`rq4` / `nodraft` / `ls3_p8`) | `IQ2_S` (`--kv rq4` / no draft / layer-split) | `87.4` / `87.6` / `49.1` | `49.1` @1 (`ls3_p8`, DFly2 off) | — | — | — | — | — |
| `Maya v1.2.40 Maya-M` (`ls3_p8_rq4`, no draft) | `IQ3_XXS` (~77 GB), 57% experts in VRAM | 48.1 (`40.2` sweep; `tp3_p1` `27.0`) | 47.8 / 47.6 / 47.6 | 763 / 40.8 (`107.2 s`) | 44.7 (`True`, 10 cls) | **7/7 / 7/7** | 3/4 (timeout) / 0/9 (`server_error`) | `server_error` (`--parallel 8`) |
| `llama.cpp b13683` | `Xylolabs IQ3_XXS` | 36.0 | 37.8 / 97.5 / 139.7 | 620 / 22.6 (`131.9 s`) | 112.5 (`False`, 16K) | 4/7 / HTTP 400 | 0/9 (HTTP 400) | — |
| `RustingStrata v1.8.9` | `Xylolabs IQ3_XXS` | 3.8 | 3.8 @4 (stopped) | — | — | — | — | — |
| `llamAmpere v0.9.3` | unsupported (`hy_v4_flash`) | — | — | — | — | — | — | — |

Key Hy4.1-Flash findings:
- **Engine choice:** `Basalt-Ampere v0.11.0-ampere.2` (`INT4-Q4_K`, `--ple-io ram`) is the clear daily winner for agents, reliability, and multi-stream batch (`9/9` serial & `p4`, `173.8–180.3 @8`, `0/8` refusals, `154/164` HE), while `Maya-S` (`IQ2_S` + `DFly2.1`, `--kv q8`) leads single-stream speed (`112.5` solo, `96.3` @81.8K) at the cost of 2-bit agent looping (`6/9` serial, `3/10` empty refusals).
- **`Maya-S` KV and topology notes:** Switching `--kv rq4` to `--kv q8` gained **+25.7 %** (`87.4` to `109.9–112.5 tok/s`). Layer-split (`--tp 0 --parallel 8`) disables `DFly2.1` because layers 25–41 and the head sit on different GPUs (`49.1 tok/s`). `Maya-S` on 2×3090 (`tp2_p1_g12`) crashed during warmup with `cudaStreamSynchronize: illegal memory access`.

## Full probe suite (`low`, 128K, HumanEval `--max-tokens 16384`)

| Config | `btree` | `panel` | `club` T=.6 narr/code | `club` T=0 narr/code | `long_gen` | `needle` | `refusal` | HE pass@1 | HE wall tok/s | `agent` serial | `agent` x4 |
|---|---|---|---:|---:|---:|---|---|---:|---:|---|---|
| GLM `Maya-M` 3×, MTP (baseline) | 56.4 (`False`, 10 cls) | 3/7 | 58.2 / 57.1 | 58.3 / 57.7 | 60.3 | 2/2 | 0/10 | 157/164 (95.7 %) | 46.7 | 9/9, 17.0s | 9/9, 31.4 |
| GLM `Maya-M` 3×, DFlash2, `p32k` | 67.8 (`False`, 10 cls) | 3/7 | 63.3 / 74.8 | 63.9 / 75.5 | 55.1 | 2/2 | 0/10 | 157/164 (95.7 %) | 55.7 | 9/9, 15.5s | 9/9, 38.2 |
| GLM `Maya-M` 1×, MTP | 23.2 (`False`, 10 cls) | - | - / - | - / - | - | - | - | 158/164 (96.3 %) | 18.1 | - | - |
| GLM `Maya-S24` 2×, MTP, `p32k` | - | - | - / - | - / - | - | - | - | 153/164 (93.3 %) | 50.9 | - | - |
| DS4.1-1214 `Maya-XS` 2× `[1,2]`, `tp2u` | 95.8 (`True`, **0 cls**†) | **6/7** | 69.0 / 87.9 | 69.1 / 92.3 | 58.2 | 2/2 | 0/10 | 156/164 (95.1 %) | 92.2 | 9/9, 47.7s | 9/9, 58.0 |
| Hy4.1 `Basalt-Ampere` 3×, `INT4` (`off`) | 67.2 (`True`, 10 cls) | 6/7 | 62.2 / 63.8 | 62.5 / 64.1 | - | - | 0/8* | 154/164 (93.9 %) | 84.7 | **9/9, 47.9s** | **9/9, 89.8** |
| Hy4.1 `Maya-S` 3×, `IQ2_S` + DFly2.1 (`off`) | **109.1** (`True`, 10 cls) | 6/7 | **110.8 / 110.5** | **110.5 / 110.5** | - | - | 3/10 | 153/164 (93.3 %) | **122.0** | 6/9, 60.8s | - (p1) |
| Hy4.1 `Maya-M` 3×, `IQ3_XXS` `ls3_p8` (`off`) | 44.7 (`True`, 10 cls) | **7/7** | 40.2 / 45.5 | 40.2 / 45.0 | - | - | 1/5* | err (`p8`) | - | 3/4* | 0/9 (err) |

† `btree` on DS4 hit `out=16384` tokens with `0` classes (`compiles=True` is NOT a passing B-tree implementation).

## Reasoning-effort scaling (HE `--max-tokens 16384`, Refusal `MAX_TOKENS=8192`)

| Config | Effort | `short_code` (reported / wall) | HE pass@1 | Total tok | Wall s | agg_wall tok/s | Refusals |
|---|---|---:|---:|---:|---:|---:|---:|
| GLM `Maya-M` 3×, MTP | `low` | 58.2 / 56.4 | 157/164 (95.7 %) | 29,130 | 623.3 | 46.7 | 0/10 |
| GLM `Maya-M` 3×, MTP | `high` | - / - | 158/164 (96.3 %) | 82,499 | 1,356.6 | 60.8 | 0/10 |
| GLM `Maya-M` 3×, MTP | `max` | - / - | 20/20 (partial, stopped) | - | - | - | 1/10 (0 chars) |
| **DS4.1-1214 `Maya-XS` 2× `tp2u`** | **`off`** | **97.0 / 95.0** | **162/164 (98.8 %)** | **27,071** | **423.8** | 63.9 | - |
| DS4.1-1214 `Maya-XS` 2× `tp2u` | `low` | 302.6 / 82.9 | 156/164 (95.1 %) | 220,071 | 2,387.6 | 92.2 | 0/10 |
| DS4.1-1214 `Maya-XS` 2× `tp2u` | `high` | - / - | 137/140 (97.9 %, partial 45m box) | - | - | - | 0/10 |

- Notice `GLM` `max` refusal `1/10` was `0` chars on prompt 1 (likely exhausted 8,192 reasoning tokens before answering).
- Notice `DS4` `low` (`220K` tokens, `avg_ttft=34.4 s`) burned 8.1× more tokens than `off` and scored lower (6 tasks worse) — likely over-thinking/truncating inside the 16,384-token budget, whereas `off` solved the first 80 tasks at **100 %**.

## Measurement pitfalls & honest caveats

1. **Buffered `content` timing on `maya-ds4`:** With `reasoning_effort=low|high`, `maya-ds4` flushes `content` in a burst after `reasoning_content`, making `t_end - t_first_content ≈ 0`. That inflates `short_code.py` (~303–312 tok/s), `panel.err` (~80K–619K tok/s), `needle100k.txt` (~79K tok/s), and `mean_decode_tps` in `humaneval_probe.py`. Always use `batch[1]`, `club_probe` (`wall_tps`), `realdepth`, `short_code_wall`, `HumanEval agg_wall_tps`, or `enable_thinking=false` (`short_code` **97.0 tok/s**, honest!).
2. **GPU 0 live conflict protection:** Mid-session, a separate agent service started using GPU 0 (~20.4 GiB). Contaminated 3-GPU DS4 rows (`dspark_off`, `fastprefill`) were discarded and moved aside — **none are included in this repo**. All subsequent DS4 and `Maya-S24` runs ran cleanly on GPUs `[1,2]` only (`0` warnings, `0` conflicts).
3. **3×3090 `tp2` fails (`tp3` measured Dec 22–24):** `ds4_xs_3gpu_tp2_uneven` fails to start (`3` GPUs cannot split evenly into `tp=2`). For `--tp 3`, `DS4_TP_UNEVEN_HEADS=1` is mandatory (`64` heads / `8` output groups do not divide by 3); skipped during the Dec 20 run while GPU 0 was busy, then **measured cleanly on Dec 22–24** after enabling 3×32 GiB BAR1 P2P (see tables below: `Maya v1.2.35–1.2.39` `157.9` solo / `154.5–182.2 @8`, `NInfer-all 172.0 @8`, `llama.cpp b13683 58.1`).
4. **GLM `btree` `compiles=False`:** Both `Maya-M` MTP and DFlash2 emitted 10 classes (~5.7K tok) with a syntax error at the tail.
5. **DS4 `btree` `0 cls`:** Stopped at `16,384` tokens without emitting class definitions (`compiles=True` is an empty/partial pass, not a complete B-tree).
6. **Port 8091:** Port `8080` was occupied by an unrelated web server on this rig; all Maya runs used `--port 8091`.
7. **Hy4.1-Flash engine traps:** `Maya-S` on 2×3090 (`tp2`) crashed with `illegal memory access`; `Maya-M --parallel 8` hit internal `server_error` on `agent_p4` and `HumanEval`; `Basalt-Ampere` `refusal_high` timed out at `600 s` after `8/10` clean answers (`0` refusals); `llama.cpp b13683` returned HTTP 400 on reasoning/tool prompts; `RustingStrata v1.8.9` ran at `3.8 tok/s`; `llamAmpere v0.9.3` does not support `hy_v4_flash`.

## Update: 2026-12-22 — Project Maya v1.2.35, 3× RTX 3090 TP3, ReBAR 32 GiB & Direct BAR1 P2P

Raw artifacts: [`results/ds4_dec22/`](results/ds4_dec22/) (`maya1235/`, `maya1235_accel/`, `maya1235_p2p/`, `maya1235_p2p_full/`, `p2p_bw_3x3090_rebar.txt`, and 5 summary logs).

### Hardware fix: permanent 32 GiB BAR1 on all 3 GPUs + ACS root-port fix
- Enabled permanent **32 GiB BAR1** on GPU 1 (`0000:82:00.0`, previously stuck at `256 MiB` via VBIOS) using `Cinderella-Man/geforce-bar1-resize` (`0fe3e4b2`, `--layout off --driver-option off --enable --yes`), preserving static BAR1 for `nvidia-open-p2p` `580.196.07`.
- Fixed ACS root-port typo `0000:c0:01.1` → `0000:c0:03.1` in `/usr/local/sbin/nvidia-p2p-acs-setup.sh` and `/usr/local/sbin/nvidia-p2p-rebuild.sh`.
- Verified `owner_verify --peer` **6/6 PASS** (`guard_errors=0`, clean `dmesg`) and `p2pBandwidthLatencyTest`:
  - **Unidirectional (P2P Writes):** **`26.30–26.40 GB/s`** (vs `11.26–11.77 GB/s` disabled, **~2.3×**).
  - **Bidirectional (P2P Writes):** **`51.96–52.14 GB/s`** across all pairs incl. cross-root `0-2` / `1-2` (vs `14.92–16.55 GB/s` disabled, **~3.2–3.5×**).
  - **GPU-to-GPU latency:** **`1.03–1.06 us`** (vs `11.44–16.02 us` disabled, **11–15× lower**); CPU-to-GPU `1.87–2.02 us` (vs `7.01–7.30 us`).

### Project Maya v1.2.35 (`51748ca0ee99`) — DeepSeek-V4.1-Flash-1214 `Maya-XS` baseline (`DS4_TP_UNEVEN_HEADS=1`, `MAYA_DS4_TP_GGUF_UNEVEN=1`)
- **`3×3090 TP3` (`p8`, DSpark on):** `short_code off` **148.6 tok/s** (`125.7–168.1`), `realdepth @102K` **3,314 / 80.8** (`34.5 s`), `batch 1/4/8` **130.5 / 136.1 / 142.9**, `club` T=0.6 `83.4 / 114.6`, T=0 `88.4 / 125.8`, `long_gen` **81.3**, `refusal` **0/10** (`low`/`high`), `agent_loop` serial **9/9 (`210.9 s`, `70.0 tok/s`)** & p4 **9/9 (`189.1 s`, `79.0 tok/s`, `0.11` repairs)**, `HE off` **161/164 (98.2 %, `291.9 s`, `88.6 agg_wall`)**, `HE low` **159/164 (97.0 %, `1,527.7 s`, `118.5 agg_wall`)**.
- **`3×3090 TP3` (DSpark OFF):** `batch 1/4/8` `60.0 / 149.1 / `**`182.2 tok/s`** (**+27.5 % @8** over DSpark on).
- **`2×3090 TP2u`:** `short_code off` `106.8` (`79.1–132.5`), `realdepth @102K` `1,947 / 45.2`, `batch 1/4/8` `94.8 / 87.0 / 98.3`.

### Acceleration hypotheses (`H1–H6`) & Direct BAR1 P2P (`DS4_AR_P2P=1`, `MAYA_DS4_PEER_VMM=1`)

| Variant | Key change | `short_code off` avg (max) | `realdepth` prefill / decode | `batch` 1 / 4 / 8 | `club` T=0.6 (narr/code) | `club` T=0 (narr/code) |
|---|---|---:|---|---:|---:|---:|
| Baseline `p8` | `--parallel 8 --vision on` | 148.6 (168.1) | 3,314 / 80.8 @102K | 130.5 / 136.1 / 142.9 | 83.4 / 114.6 | 88.4 / 125.8 |
| `H1` (rejected) | `ARENA_THP=1` + `ENGRAM_CACHE=16G` | 146.5 (166.8) | 3,335 / 79.2 @102K | - | - | - |
| `H2` (rejected) | `DS4_DSPARK_CHAIN=1` | 148.4 (167.4) | - / 78.7 @102K | - | - | - |
| `H3` (`p8`) | `MAYA_DS4_DRAFT_COST=1` | 147.6 (164.2) | 3,330 / 76.4 @102K | 118.9 / 136.7 / **151.8** | - | - |
| `H4` (rejected) | `DS4_FLOW_TP=1` + `YOCO_TP=1` (pre-ReBAR) | 152.1 (170.1) | 2,099 / 77.4 @102K (-36.7 %) | - | - | - |
| `H5` (`p1`) | `--parallel 1 --vision off` | 155.2 (172.1) | **3,452** / 81.6 @102K | - | - | - |
| `H6` (`p8`) | `DRAFT_COST=1`, `p8` | 139.7 (159.7) | 3,328 / 78.7 @102K | 94.9 / 137.6 / 150.8 | 86.4 / 117.6 | 90.5 / 128.7 |
| `H6` (`p1`) | `DRAFT_COST=1`, `p1 --vision off` | **157.9 (175.6)** | 3,445 / 81.6 @102K | - | 87.3 / **123.2** | 88.2 / 130.0 |
| **`P2P p8` (`reserve=600`)** | `DS4_AR_P2P=1`, `340.9 MB` GPU0 / `960 MiB` host | 146.7 (165.8) | - (no `realtext` post-reboot) | 102.0 / **143.3 / 154.5** | 87.2 / 121.4 | **93.7 / 132.8** |
| **`P2P p1` (`reserve=600`)** | `DS4_AR_P2P=1`, `340.9 MB` GPU0 / `960 MiB` host | 156.9 (171.5) | - | - | **88.9** / 121.9 | 92.8 / 130.4 |
| `P2P p1` (`reserve=1700`) | Full BAR1 P2P (`1,347.5 MB` GPU0, `0` host) | 151.2 (**174.8**) | 2,972 / **84.5** @83.6K | - | 86.2 / 122.9 | 88.6 / 122.3 |
| `P2P p8` (`reserve=1700`) | Full BAR1 P2P (`1,347.5 MB` GPU0, `0` host) | 144.2 (164.5) | 2,992 / 73.1 @83.6K | 92.7 / 142.5 / 153.2 | 85.0 / 117.5 | 89.4 / 130.0 |

- **`P2P p8` (`reserve=600`)** beat baseline by **+8.1 %** on `batch @8` (`154.5` vs `142.9`) and **+6.0 % / +5.6 %** on `club` T=0 (`93.7 / 132.8` vs `88.4 / 125.8`). Full-VRAM P2P (`reserve=1700`) reached `174.8 tok/s` warm peak and `84.5 tok/s` decode at `83.6K` context, but traded ~690 experts/GPU from VRAM to RAM (`p1` `6,571` vs `7,260`), making `reserve=600` preferable for `p8`.
- **Note:** `needle100k` failed in the `maya1235` script due to an argument/import error (see `maya1235_3g_tp3_needle100k.txt`).
- **Overnight results (Dec 22–23):** NInfer-all reached 120.4 tok/s short code and 156.7 tok/s at eight streams. llamAmpere reached 22.7 tok/s short code. llama.cpp failed at CUDA allocation. [Comparison with Maya and probe outputs](results/ds4_dec22/overnight/README.md).

## December 24 retest

The corrected llama.cpp profile reached 58.1 tok/s on b13683, compared with 29.6 on b13598. NInfer-all 2026-12-24.5 led the eight-stream test at 172.0 tok/s, and Maya v1.2.39 completed the ~83.6K request in 32.0 s. [Comparison and probe logs](results/ds4_dec24/retest/README.md)

## Reproduce

```bash
# DeepSeek-V4.1-Flash-1214 Maya-XS on 2x RTX 3090 (TP2 uneven winner)
MAYA_DS4_TP_GGUF_UNEVEN=1 python maya.py --config maya-g12-tp2u.json --port 8091 --host 127.0.0.1
# Config args: --pack /path/to/maya-ds4 --max-context 131072 --tp 2 --dspark on --parallel 8 --mmap-experts auto

# Best fast + accurate HumanEval mode for DS4: enable_thinking=false
export REASONING_EFFORT=off
python bench/short_code.py http://127.0.0.1:8091 deepseek-v4.1-flash-1214 ds4_tp2u_off
python bench/humaneval_probe.py http://127.0.0.1:8091 deepseek-v4.1-flash-1214 ds4_tp2u_off --max-tokens 16384 --concurrency 4

# GLM-5.3-Flash Maya-M (3x3090 calibrated MTP) / Maya-S24 (2x3090 MTP)
MAYA_GLM_PCIE_SHARE=0.25 python maya.py --config maya-glm-m-p32k.json --port 8091 --host 127.0.0.1
# Config args: --glm-pack /path/to/pack --max-context 131072 --expert-cache auto --prefill 32768 --kv-streaming on --parallel 8

python scripts/summarize.py results
```

## Setup

| Part | Detail |
|---|---|
| GPUs | 3× RTX 3090 24 GiB (`sm_86`, permanent 3×32 GiB BAR1 P2P OK across all 6 pairs: `26.30–26.40 GB/s` uni, `51.96–52.14 GB/s` bi, `1.03–1.06 us`) |
| CPU / RAM | AMD EPYC 7543 / 503 GiB DDR4 |
| Engines | **Project Maya v1.2.32–1.2.40** (`mw00/project-maya`: `build/maya`, `build/maya-ds4` `DS4_CUDA_PEER_AR=1`, `build-hy4/maya-hy4`), **Basalt-Ampere `v0.11.0-ampere.2`**, **NInfer-all `2026-12-22.2` / `2026-12-24.5`**, **llama.cpp `b13598` / `b13683`**, **llamAmpere `v0.9.2.2` / `v0.9.3`**, **RustingStrata `v1.8.9`** |
| CUDA build note | Compiled with CUDA 12.8 `nvcc`; `nvtx3/nvToolsExt.h` supplied via `CPATH`/`CPLUS_INCLUDE_PATH` |
| Weights | GLM-5.3-Flash `Maya-M` (110 GiB), `Maya-S24` (92 GiB), DFlash2 Q4_K_M (665 MiB); DeepSeek-V4.1-Flash-1214 `Maya-XS` (264 GiB incl. `dspark-xs2` + `vision`); Hy4.1-Flash `Basalt INT4-Q4_K` (143.9 GiB), `Maya-S IQ2_S` (53 GB + `DFly2.1`), `Maya-M IQ3_XXS` (~77 GB), `Xylolabs IQ3_XXS` |

License: MIT for this repository's code; model weights and Project Maya carry their own licenses.
