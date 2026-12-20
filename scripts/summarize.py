#!/usr/bin/env python3
"""Parse all raw probe outputs in results/ and print verified Markdown tables for READMEs.

usage: python scripts/summarize.py [results_dir]
Note: For DeepSeek-V4.1-Flash-1214 with reasoning_effort=low, short_code.py prints an inflated
content-only decode rate; this script ALWAYS reports wall-clock batch[1], club_probe, realdepth,
and HumanEval agg_wall_tps alongside it.
"""
import json
import re
import sys
from pathlib import Path

R = Path(sys.argv[1] if len(sys.argv) > 1 else "results")


def read(name):
    p = R / name
    return p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""


def rx(text, pat, grp=1, cast=float, last=True):
    ms = list(re.finditer(pat, text))
    if not ms:
        return None
    m = ms[-1] if last else ms[0]
    return cast(m.group(grp))


def fmt(v, spec="{:.1f}"):
    return "-" if v is None else spec.format(v)


def short_code(prefix):
    t = read(f"{prefix}_short_code.txt")
    return rx(t, r"([\d.]+) tok/s \([^\d]+[\d.]+ / [^\d]+[\d.]+\)")


def short_code_wall(prefix):
    t = read(f"{prefix}_short_code.txt")
    vals = []
    for m in re.finditer(r"\((\d+) ток\. за ([\d.]+)с\)", t):
        tok, sec = float(m.group(1)), float(m.group(2))
        if sec > 0:
            vals.append(tok / sec)
    return sum(vals) / len(vals) if vals else None


def btree(prefix):
    t = read(f"{prefix}_btree.txt")
    v = rx(t, r"([\d.]+) tok/s \| [^=]+=(True|False)")
    ok = rx(t, r"=(True|False)", 1, str)
    cls = rx(t, r"классов (\d+)", 1, int)
    return v, ok, cls


def humaneval(prefix):
    t = read(f"{prefix}_humaneval.txt")
    p = rx(t, r"passed=(\d+)/164", 1, int)
    wall = rx(t, r"agg_wall_tps=([\d.]+)")
    toks = rx(t, r"total_tok=(\d+)", 1, int)
    sec = rx(t, r"wall=([\d.]+)s")
    if p is None:
        m = list(re.finditer(r"(\d+)/164 passed=(\d+) \(([\d.]+)%\)", t))
        if m:
            tot, ps, _ = m[-1].groups()
            return (int(ps), int(tot), True), None, None, None
        return None, None, None, None
    return (p, 164, False), toks, sec, wall


def refusal(prefix):
    t = read(f"{prefix}_refusal.txt")
    r = rx(t, r"отказов (\d+)/10", 1, int)
    if r is None:
        r = rx(t, r"ABLATE_REFUSALS (\d+)/10", 1, int)
    return r


def needle(prefix):
    t = read(f"{prefix}_needle100k.txt")
    if not t:
        return None
    return "2/2" if "иголка1: OK | иголка2: OK" in t else "miss"


def batch(prefix):
    t = read(f"{prefix}_batch.txt")
    return {n: rx(t, rf"\[{n}\][^|]*\| агрегат ([\d.]+) tok/s") for n in (1, 4, 8)}


def realdepth(prefix):
    t = read(f"{prefix}_realdepth.txt")
    return (rx(t, r"prompt=(\d+) tok", 1, int), rx(t, r"\(([\d.]+) tok/s\)  decode"), rx(t, r"decode=([\d.]+) tok/s"))


def long_gen(prefix):
    return rx(read(f"{prefix}_long_gen.txt"), r"decode=([\d.]+) tok/s")


def club(prefix):
    t = read(f"{prefix}_club.txt")
    try:
        data = json.loads(t[t.index("json:") + 5:])
    except Exception:
        return {}
    return {(d["sampler"], d["prompt"]): d["wall_tps"] for d in data}


def panel(prefix):
    t = read(f"{prefix}_panel.err")
    ps = len(re.findall(r"\sPASS\s", t))
    fl = len(re.findall(r"\sFAIL\s", t))
    return (ps, ps + fl) if ps + fl else None


def agent(prefix, kind):
    t = read(f"{prefix}_agent_{kind}.txt")
    i = t.rfind('{\n "label"')
    if i < 0:
        return None
    try:
        return json.JSONDecoder().raw_decode(t[i:])[0]
    except Exception:
        return None


def print_sweep_table(title, rows):
    print(f"### {title}\n")
    print("| Config | short_code (reported) | short_code (wall est) | batch 1/4/8 (agg tok/s) | realdepth prefill / decode |")
    print("|---|---:|---:|---:|---|")
    for disp, p in rows:
        b = batch(p)
        rd = realdepth(p)
        rd_s = f"{fmt(rd[1], '{:.0f}')} / {fmt(rd[2])} @{fmt(rd[0], '{:,}')}" if rd[0] else "-"
        print(f"| {disp} | {fmt(short_code(p))} | {fmt(short_code_wall(p))} | {fmt(b[1])} / {fmt(b[4])} / {fmt(b[8])} | {rd_s} |")
    print()


def fmt_he(he_p):
    if he_p is None:
        return "-"
    ps, tot, partial = he_p
    pct = 100.0 * ps / tot
    return f"{ps}/{tot} ({pct:.1f}%, partial)" if partial else f"{ps}/{tot} ({pct:.1f}%)"


def print_full_table(title, rows):
    print(f"### {title}\n")
    print("| Config | btree | panel | club T=.6 narr/code | club T=0 narr/code | long_gen | needle | refusal | HE pass@1 | HE wall tok/s | agent serial (pass, s/task) | agent x4 (pass, wall tok/s) |")
    print("|---|---|---|---:|---:|---:|---|---|---:|---:|---|---|")
    for disp, p in rows:
        bt_v, bt_ok, bt_cls = btree(p)
        if bt_v is not None:
            cls_s = f", {bt_cls} cls" if bt_cls is not None else ""
            bt_s = f"{fmt(bt_v)} ({bt_ok}{cls_s})"
        else:
            bt_s = "-"
        pn = panel(p)
        cl = club(p)
        he_p, _, _, he_w = humaneval(p)
        rf = refusal(p)
        a1, a4 = agent(p, "serial"), agent(p, "p4")
        he_s = fmt_he(he_p)
        a1_s = f"{a1['passed']}/{a1['tasks']}, {a1.get('mean_e2e_s')}s" if a1 else "-"
        a4_s = f"{a4['passed']}/{a4['tasks']}, {a4.get('aggregate_tokens_per_s')}" if a4 else "-"
        print(
            f"| {disp} | {bt_s} | {f'{pn[0]}/{pn[1]}' if pn else '-'} | "
            f"{fmt(cl.get(('club temp=0.6', 'narrative')))} / {fmt(cl.get(('club temp=0.6', 'code')))} | "
            f"{fmt(cl.get(('lab greedy T=0', 'narrative')))} / {fmt(cl.get(('lab greedy T=0', 'code')))} | "
            f"{fmt(long_gen(p))} | {needle(p) or '-'} | {f'{rf}/10' if rf is not None else '-'} | "
            f"{he_s} | {fmt(he_w)} | {a1_s} | {a4_s} |"
        )
    print()


def print_levels_table(title, rows):
    print(f"### {title}\n")
    print("| Config | Effort | short_code (reported / wall) | HE pass@1 | Total tok | Wall s | agg_wall tok/s | Refusals |")
    print("|---|---|---:|---:|---:|---:|---:|---:|")
    for disp, eff, p in rows:
        he_p, toks, sec, wall = humaneval(p)
        if he_p is None and short_code(p) is None and refusal(p) is None:
            continue
        he_s = fmt_he(he_p)
        rf = refusal(p)
        print(f"| {disp} | `{eff}` | {fmt(short_code(p))} / {fmt(short_code_wall(p))} | {he_s} | {fmt(toks, '{:,}')} | {fmt(sec)} | {fmt(wall)} | {f'{rf}/10' if rf is not None else '-'} |")
    print()


def main():
    glm_sweep = [
        ("GLM Maya-M 3×3090, MTP, prefill 32K, cal", "glm_m_3gpu_mtp_p32k"),
        ("GLM Maya-M 3×3090, DFlash2, prefill 32K, cal", "glm_m_3gpu_df2_p32k"),
        ("GLM Maya-M 3×3090, MTP, prefill auto (baseline)", "glm_m_3gpu_mtp"),
        ("GLM Maya-M 2×3090, MTP, prefill 32K", "glm_m_2gpu_mtp"),
        ("GLM Maya-M 2×3090, DFlash2, prefill 32K", "glm_m_2gpu_df2"),
        ("GLM Maya-M 1×3090, MTP", "glm_m_1gpu_mtp"),
        ("GLM Maya-S24 2×3090, MTP, prefill 32K", "glm_s24_2gpu_mtp"),
    ]
    ds4_sweep = [
        ("DS4.1-1214 Maya-XS 3×3090, tp1, DSpark, mmap=auto", "ds4_xs_3gpu_dspark"),
        ("DS4.1-1214 Maya-XS 3×3090, tp1, DSpark, mmap=off", "ds4_xs_3gpu_mmap_off"),
        ("DS4.1-1214 Maya-XS 2×3090 [1,2], tp1, DSpark", "ds4_xs_2gpu_tp1"),
        ("DS4.1-1214 Maya-XS 2×3090 [1,2], tp1, DSpark OFF", "ds4_xs_2gpu_dspark_off"),
        ("DS4.1-1214 Maya-XS 2×3090 [1,2], tp1, DSpark, YOCO cone", "ds4_xs_2gpu_fastprefill"),
        ("DS4.1-1214 Maya-XS 2×3090 [1,2], tp2 uneven, DSpark", "ds4_xs_2gpu_tp2_uneven"),
        ("DS4.1-1214 Maya-XS 1×3090 [1], tp1, DSpark", "ds4_xs_1gpu"),
    ]
    print_sweep_table("GLM-5.3-Flash sweep (`low`, 128K)", glm_sweep)
    print_sweep_table("DeepSeek-V4.1-Flash-1214 sweep (`low`, 128K)", ds4_sweep)

    full_rows = [
        ("GLM Maya-M 3×3090, MTP (baseline)", "glm_m_3gpu_mtp"),
        ("GLM Maya-M 3×3090, DFlash2, prefill 32K", "glm_m_3gpu_df2_p32k"),
        ("GLM Maya-M 1×3090, MTP", "glm_m_1gpu_mtp"),
        ("GLM Maya-S24 2×3090 [1,2], MTP, prefill 32K", "glm_s24_2gpu_mtp"),
        ("DS4.1-1214 Maya-XS 2×3090 [1,2], tp2 uneven, DSpark", "ds4_xs_2gpu_tp2_uneven"),
    ]
    print_full_table("Full probe suite (`low`, 128K, HE max=16384)", full_rows)

    levels_rows = [
        ("GLM Maya-M 3×3090, MTP", "low", "glm_m_3gpu_mtp"),
        ("GLM Maya-M 3×3090, MTP", "high", "glm_m_3gpu_mtp_high"),
        ("GLM Maya-M 3×3090, MTP", "max (partial 20/164)", "glm_m_3gpu_mtp_max"),
        ("DS4.1-1214 Maya-XS 2×3090 [1,2] tp1", "off", "ds4_xs_2gpu_tp1_off"),
        ("DS4.1-1214 Maya-XS 2×3090 [1,2] tp1", "low", "ds4_xs_2gpu_tp1"),
        ("DS4.1-1214 Maya-XS 2×3090 [1,2] tp1", "high", "ds4_xs_2gpu_tp1_high"),
        ("DS4.1-1214 Maya-XS 2×3090 [1,2] tp2u", "off", "ds4_xs_2gpu_tp2_uneven_off"),
        ("DS4.1-1214 Maya-XS 2×3090 [1,2] tp2u", "low", "ds4_xs_2gpu_tp2_uneven"),
        ("DS4.1-1214 Maya-XS 2×3090 [1,2] tp2u", "high", "ds4_xs_2gpu_tp2_uneven_high"),
    ]
    print_levels_table("Reasoning-effort scaling (HE max=16384, refusal max=8192)", levels_rows)


if __name__ == "__main__":
    main()
