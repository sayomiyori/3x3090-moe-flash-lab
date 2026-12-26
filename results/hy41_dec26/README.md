# Hy4.1-Flash (220B-A12B + 63.5B Engram) on 3× RTX 3090 (Dec 25–26, 2026)

Sanitized raw probe outputs and startup log excerpts across 6 inference engines on **3× RTX 3090 (24 GiB, `sm_86`, 3×32 GiB BAR1 P2P)** + **AMD EPYC 7543** + **503 GiB RAM**.

## Included directories

- `basalt_ampere_v011_FULL_ram/` — **overall winner** (`Basalt-Ampere v0.11.0-ampere.2`, `INT4-Q4_K` `143.9 GiB`, `--ple-io ram`, `--gpu-mode peer --kv fp8`): `65.3` short `off`, `63.6 / 127.4 / 173.8` batch (`180.3` in sweep `basalt_ampere_v011_ram/`), `1,924 / 61.0` @81.8K, `67.2` B-tree (`True`, 10 cls), `6/7` panel, `0/8` refusals, **`9/9` agent serial (`431.4 s`) & `9/9` agent p4 (`269.0 s`, `89.8 tok/s`)**, **`154/164 (93.9 %)` HumanEval `off` (`237.4 s`)**.
- `basalt_ampere_v011_direct/` & `basalt_ampere_v011_ram/` — `--ple-io direct` vs `ram` A/B sweeps (`66.0` / `171.2 @8` vs `66.9` / `180.3 @8`).
- `maya_s_FULL_tp3_p1_q8/` — **fastest single-stream** (`Project Maya v1.2.40` `maya-hy4`, `Maya-S IQ2_S` `53 GB` + `DFly2.1`, 100% VRAM `65.6 GB`, `--tp 3 --parallel 1 --kv q8`): **`112.5`** short `off`, `108.2 / 110.7 / 110.5` batch, **`1,457 / 96.3`** @81.8K, `110.5 / 110.5` `club T=0`, `109.1` B-tree (`True`, 10 cls), `6/7` panel (`off`), `3/10` empty refusals, `6/9` agent serial (`547.0 s`), `153/164 (93.3 %)` HumanEval `off` (`176.0 s`).
- `maya_s_tp3_p1_rq4/`, `maya_s_tp3_p1_nodraft/`, `maya_s_ls3_p8_rq4/`, `maya_s_tp2_p1_g12/` — Maya-S KV/drafter/parallel sweeps (`rq4` `87.4`, `nodraft` `87.6`, `ls3_p8` `49.1`, `2×3090 tp2` `illegal memory access`).
- `maya_m_FULL_ls3_p8_rq4/`, `maya_m_ls3_p8_rq4/`, `maya_m_tp3_p1_rq4/` — `Maya-M IQ3_XXS` (~77 GB, 57% experts in VRAM): `48.1` short `off`, `47.8 / 47.6 / 47.6` batch, `763 / 40.8` @81.8K, **`7/7` panel (`off`/`high`)**, `44.7` B-tree (`True`), hit `server_error` under `--parallel 8` on `agent_p4` and `HumanEval`.
- `xylo_llama_b13683/`, `xylo_rustingstrata_v189/`, `xylo_llamampere_v093/` — `llama.cpp b13683` (`36.0` solo / `139.7 @8` / `620 / 22.6` @81.8K / HTTP 400 on reasoning & tools), `RustingStrata v1.8.9` (`3.8 tok/s`), and `llamAmpere v0.9.3` (architecture `hy_v4_flash` unsupported).
