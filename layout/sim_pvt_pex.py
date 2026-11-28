"""Full multi-corner PVT & local-mismatch post-layout PEX verification suite.

Runs in parallel across CPU workers:
  1. Full 45-corner PVT grid ({tt,ss,ff,sf,fs} x {1.62,1.80,1.98 V} x {-40,25,110 C}) on
     `acim_column_pex.spice` (2,624 parasitic caps): 16 nearest midpoints + 8 retained weights +
     signed pre-comparison input margin at every corner (0.5 MHz at 110 C, 1.0 MHz otherwise).
  2. 16 local-mismatch Monte Carlo runs (seeds 101..108 at TT 1.80 V/25 C and SS 1.62 V/-40 C)
     on `acim_column_pex.spice`.
  3. 5-process-corner extreme PVT verification on full 8x4 `acim_array_pex.spice` (9,628 caps):
     40 parallel 4-column decisions + 32 retained weights + post-layout burst power per corner.

SPDX-License-Identifier: Apache-2.0
"""
from __future__ import annotations

import argparse
import csv
import itertools
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PDK_ROOT = Path("/foss/pdks")
SPINIT = PDK_ROOT / "sky130A/libs.tech/ngspice/spinit"
PDK_LIB = PDK_ROOT / "sky130A/libs.tech/ngspice/sky130.lib.spice"


def make_pwl(segs: list[tuple[float, float]], tr: float = 0.5e-9) -> str:
    pts = [(0.0, segs[0][1])]
    prev = segs[0][1]
    for t, val in segs:
        if t > pts[-1][0] + 2 * tr:
            pts.append((t - tr, prev))
        pts.append((t, val))
        prev = val
    return "PWL(" + " ".join(f"{t:.9g} {v:.6g}" for t, v in pts) + ")"


def find_col_sum_ref_nodes(pex_txt: str) -> tuple[str, str]:
    """Identify the comparator `sum` (gate of Xis -> ml) and `ref` (gate of Xir -> mr) nodes."""
    # From `acim_column_pex.spice`, the 8 LVT W=1.5 L=0.35 diff-pair fingers share 2 distinct gate nets
    # and the buffer inverter (`y`) is on the `sum` (`ol`/`ml`) side; find which gate drives ml vs mr.
    gates = sorted(set(re.findall(r"^X\d+\s+\S+\s+(\S+)\s+\S+\s+vn\s+sky130_fd_pr__nfet_01v8_lvt\b.*\bw=1\.5\b.*\bl=0\.35\b", pex_txt, re.M)))
    assert len(gates) == 2, f"Expected 2 diff-pair gate nets, got {gates}"
    # Determine which gate couples to `y`'s side: check `a_n3786_4150#` (sum) vs `a_n2826_4150#` (ref) via nvx `vxi`!
    m_vxi = re.search(r"^X\d+\s+(?:vxi\s+vg_h\s+(\S+)|(\S+)\s+vg_h\s+vxi)\s+vn\s+sky130_fd_pr__nfet_g5v0d10v5", pex_txt, re.M)
    assert m_vxi, "Could not locate Xvx_ref in column PEX"
    ref_node = m_vxi.group(1) or m_vxi.group(2)
    sum_node = gates[0] if gates[1] == ref_node else gates[1]
    return sum_node, ref_node


def run_col_case(
    pex_path: Path,
    raw_pins: list[str],
    sum_node: str,
    ref_node: str,
    work_root: Path,
    tag: str,
    corner: str,
    vdd: float,
    temp: float,
    freq_mhz: float,
    seed: int | None = None,
) -> dict:
    work = work_root / tag
    work.mkdir(parents=True, exist_ok=True)
    (work / ".spiceinit").write_text(SPINIT.read_text())

    T = 1.0 / (freq_mhz * 1e6)
    cases = []
    for thresh in range(8):
        for k in (thresh, thresh + 1):
            cases.append((thresh, k, (1 << k) - 1, int(k > thresh)))

    ev_t, sam_t, shr_t = [(0.0, 0.0)], [(0.0, 0.0)], [(0.0, 0.0)]
    wr_t = {r: [(0.0, 0.0)] for r in range(8)}
    x_t = {r: [(0.0, 0.0)] for r in range(8)}
    c_t = {j: [(0.0, 0.0)] for j in range(7)}

    t_cur = 0.5 * T
    for r in range(8):
        wr_t[r].append((t_cur, vdd))
        wr_t[r].append((t_cur + 0.5 * T, 0.0))
        t_cur += T

    meas = []
    for idx, (thresh, k, x_val, exp) in enumerate(cases):
        t0 = t_cur
        for r in range(8):
            x_t[r].append((t0, vdd if (x_val >> r) & 1 else 0.0))
        for j in range(7):
            c_t[j].append((t0, vdd if j < thresh else 0.0))
        sam_t.append((t0 + 0.5 * T, vdd))
        sam_t.append((t0 + 1.0 * T, 0.0))
        shr_t.append((t0 + 1.5 * T, vdd))
        shr_t.append((t0 + 3.5 * T, 0.0))
        ev_t.append((t0 + 2.0 * T, vdd))
        ev_t.append((t0 + 3.0 * T, 0.0))
        t_pre = t0 + 1.99 * T
        t_samp = t0 + 2.97 * T
        meas.append(f".meas tran s_{idx} FIND v(xcol.{sum_node}) AT={t_pre:.9g}")
        meas.append(f".meas tran r_{idx} FIND v(xcol.{ref_node}) AT={t_pre:.9g}")
        meas.append(f".meas tran y_{idx} FIND v(y) AT={t_samp:.9g}")
        t_cur += 4.0 * T

    t_end = t_cur + T
    for r in range(8):
        meas.append(f".meas tran q_{r} FIND v(q{r}) AT={t_end - 0.1*T:.9g}")

    srcs = [
        f"Vvp vp 0 {vdd}",
        f"Vd d 0 {vdd}",
        "Vvxi vxi 0 0",
        "Vvgh vg_h 0 0",
        f"Vfine0 fine0 0 {vdd}",
        f"Vfine1 fine1 0 {vdd}",
        "Vfine2 fine2 0 0",
        "Vfine3 fine3 0 0",
        f"Vsam sam 0 {make_pwl(sam_t)}",
        f"Esamb samb 0 VALUE='({vdd}) - v(sam)'",
        f"Vshr shr 0 {make_pwl(shr_t)}",
        f"Eshrb shrb 0 VALUE='({vdd}) - v(shr)'",
        f"Vev ev 0 {make_pwl(ev_t)}",
    ]
    for r in range(8):
        srcs.append(f"Vwr{r} wr{r} 0 {make_pwl(wr_t[r])}")
        srcs.append(f"Ewrb{r} wr{r}b 0 VALUE='({vdd}) - v(wr{r})'")
        srcs.append(f"Vx{r} x{r} 0 {make_pwl(x_t[r])}")
    for j in range(7):
        srcs.append(f"Vc{j} coarse{j} 0 {make_pwl(c_t[j])}")

    pin_map = {p: ("0" if p == "vn" else p) for p in raw_pins}
    inst = "Xcol " + " ".join(pin_map[p] for p in raw_pins) + " acim_column"
    lib_corner = f"{corner}_mm" if seed is not None else corner
    head = [f"* PEX PVT {tag}"]
    if seed is not None:
        head.append(f".option seed={seed}")
    sp = work / "bench.sp"
    sp.write_text("\n".join([
        *head,
        f'.lib "{PDK_LIB}" {lib_corner}',
        f'.include "{pex_path}"',
        f".temp {temp}",
        ".options method=gear reltol=1e-4",
        *srcs,
        inst,
        f".save v(y) v(xcol.{sum_node}) v(xcol.{ref_node}) " + " ".join(f"v(q{r})" for r in range(8)),
        f".tran {0.01*T:.9g} {t_end:.9g} 0 {0.01*T:.9g}",
        *meas,
        ".end",
        "",
    ]))
    proc = subprocess.run(["ngspice", "-b", str(sp)], capture_output=True, text=True, cwd=work, check=True)
    vals = {k: float(v) for k, v in re.findall(r"^([ysrq]_\d+)\s*=\s*([-+.\deE]+)", proc.stdout, re.M)}

    step_v = vdd / 16.0
    passed = 0
    min_margin_steps = 1e9
    min_margin_mv = 1e9
    fails = []
    for idx, (thresh, k, _, exp) in enumerate(cases):
        vy = vals[f"y_{idx}"]
        vs = vals[f"s_{idx}"]
        vr = vals[f"r_{idx}"]
        sgn = 1.0 if exp else -1.0
        margin_v = sgn * (vs - vr)
        margin_steps = margin_v / step_v
        min_margin_steps = min(min_margin_steps, margin_steps)
        min_margin_mv = min(min_margin_mv, margin_v * 1e3)
        ok = ((vy > 0.8 * vdd) if exp else (vy < 0.2 * vdd)) and (margin_steps >= 0.20)
        if ok:
            passed += 1
        else:
            fails.append(f"T={thresh},k={k}:y={vy:.3f}V,m={margin_steps:.3f}st")
    ret = sum(1 for r in range(8) if vals[f"q_{r}"] > 0.8 * vdd)
    res = dict(
        tag=tag, corner=lib_corner, vdd=vdd, temp=temp, freq_mhz=freq_mhz,
        seed="" if seed is None else seed,
        passed=passed, total=len(cases), weights_ok=ret,
        min_margin_steps=round(min_margin_steps, 4),
        min_margin_mv=round(min_margin_mv, 2),
        ok=(passed == len(cases) and ret == 8),
        fails="; ".join(fails),
    )
    status = "PASS" if res["ok"] else "FAIL"
    print(
        f"  [COL PEX] {tag:22s} {lib_corner:5s} {vdd:4.2f}V {temp:4.0f}C {freq_mhz:3.1f}MHz: "
        f"{passed:2d}/{len(cases)} {status}, {ret}/8 W, min_margin={min_margin_steps:.3f} step ({min_margin_mv:.1f} mV)"
        + (f"  [{res['fails']}]" if fails else ""),
        flush=True,
    )
    return res


def run_arr_case(
    pex_path: Path,
    raw_pins: list[str],
    work_root: Path,
    tag: str,
    corner: str,
    vdd: float,
    temp: float,
    freq_mhz: float,
) -> dict:
    work = work_root / tag
    work.mkdir(parents=True, exist_ok=True)
    (work / ".spiceinit").write_text(SPINIT.read_text())

    T = 1.0 / (freq_mhz * 1e6)
    weights = [0x0F, 0x33, 0x55, 0xF0]
    vectors = [
        (0x0F, 0), (0x0F, 2), (0x0F, 3), (0x0F, 4),
        (0xFF, 3), (0xFF, 4), (0x55, 1), (0x55, 2),
        (0xF0, 3), (0xAA, 1),
    ]
    sam_t, shr_t, ev_t = [(0.0, 0.0)], [(0.0, 0.0)], [(0.0, 0.0)]
    wr_t = {r: [(0.0, 0.0)] for r in range(8)}
    d_t = {c: [(0.0, 0.0)] for c in range(4)}
    x_t = {r: [(0.0, 0.0)] for r in range(8)}
    c_t = {j: [(0.0, 0.0)] for j in range(7)}

    t_cur = 0.5 * T
    for r in range(8):
        for col in range(4):
            d_t[col].append((t_cur - 0.2 * T, vdd if (weights[col] >> r) & 1 else 0.0))
        wr_t[r].append((t_cur, vdd))
        wr_t[r].append((t_cur + 0.5 * T, 0.0))
        t_cur += T

    t_eval_start = t_cur
    meas = []
    for idx, (xv, th) in enumerate(vectors):
        t0 = t_cur
        for r in range(8):
            x_t[r].append((t0, vdd if (xv >> r) & 1 else 0.0))
        for j in range(7):
            c_t[j].append((t0, vdd if j < th else 0.0))
        sam_t.append((t0 + 0.5 * T, vdd))
        sam_t.append((t0 + 1.0 * T, 0.0))
        shr_t.append((t0 + 1.5 * T, vdd))
        shr_t.append((t0 + 3.5 * T, 0.0))
        ev_t.append((t0 + 2.0 * T, vdd))
        ev_t.append((t0 + 3.0 * T, 0.0))
        ts = t0 + 2.97 * T
        for col in range(4):
            meas.append(f".meas tran y_{idx}_{col} FIND v(y{col}) AT={ts:.9g}")
        t_cur += 4.0 * T

    t_eval_end = t_cur
    t_end = t_cur + T
    meas.append(f".meas tran avg_i_vp AVG i(Vvp) FROM={t_eval_start:.9g} TO={t_eval_end:.9g}")
    for q in range(32):
        meas.append(f".meas tran q_{q} FIND v(q{q}) AT={t_end - 0.1*T:.9g}")

    srcs = [
        f"Vvp vp 0 {vdd}", "Vvpa vpa 0 3.3", "Vvext vext 0 3.3",
        "Vvsel vsel 0 0", "Vvg vg 0 0",
        f"Vfine0 fine0 0 {vdd}", f"Vfine1 fine1 0 {vdd}",
        "Vfine2 fine2 0 0", "Vfine3 fine3 0 0",
        f"Vsam sam 0 {make_pwl(sam_t)}",
        f"Vshr shr 0 {make_pwl(shr_t)}",
        f"Vev ev 0 {make_pwl(ev_t)}",
    ]
    for col in range(4):
        srcs.append(f"Vd{col} d{col} 0 {make_pwl(d_t[col])}")
    for r in range(8):
        srcs.append(f"Vwr{r} wr{r} 0 {make_pwl(wr_t[r])}")
        srcs.append(f"Vx{r} x{r} 0 {make_pwl(x_t[r])}")
    for j in range(7):
        srcs.append(f"Vc{j} coarse{j} 0 {make_pwl(c_t[j])}")

    pin_map = {p: ("0" if p == "vn" else p) for p in raw_pins}
    inst = "Xarr " + " ".join(pin_map[p] for p in raw_pins) + " acim_array"
    sp = work / "bench.sp"
    sp.write_text("\n".join([
        f"* Full 8x4 PEX PVT {tag}",
        f'.lib "{PDK_LIB}" {corner}',
        f'.include "{pex_path}"',
        f".temp {temp}",
        ".options method=gear reltol=1e-3",
        *srcs,
        inst,
        ".save i(Vvp) " + " ".join(f"v(y{c})" for c in range(4)) + " " + " ".join(f"v(q{q})" for q in range(32)),
        f".tran {0.02*T:.9g} {t_end:.9g} 0 {0.02*T:.9g}",
        *meas,
        ".end",
        "",
    ]))
    proc = subprocess.run(["ngspice", "-b", str(sp)], capture_output=True, text=True, cwd=work, check=True)
    vals = {k: float(v) for k, v in re.findall(r"^([yq]_\d+(?:_\d+)?|avg_i_vp)\s*=\s*([-+.\deE]+)", proc.stdout, re.M)}

    dec_ok, dec_tot = 0, 0
    for idx, (xv, th) in enumerate(vectors):
        for col in range(4):
            dec_tot += 1
            exp = int(bin(xv & weights[col]).count("1") > th)
            vy = vals[f"y_{idx}_{col}"]
            if (vy > 0.8 * vdd) if exp else (vy < 0.2 * vdd):
                dec_ok += 1
    q_ok = sum(
        1
        for r in range(8)
        for col in range(4)
        if ((vals[f"q_{r*4+col}"] > 0.8 * vdd) if ((weights[col] >> r) & 1) else (vals[f"q_{r*4+col}"] < 0.2 * vdd))
    )
    p_uw = abs(vals["avg_i_vp"]) * vdd * 1e6
    e_pj = p_uw * 4.0 / freq_mhz
    ok = (dec_ok == dec_tot and q_ok == 32)
    print(
        f"  [ARR PEX] {tag:18s} {corner:2s} {vdd:4.2f}V {temp:4.0f}C {freq_mhz:3.1f}MHz: "
        f"{dec_ok:2d}/{dec_tot} {'PASS' if ok else 'FAIL'}, {q_ok}/32 W, P_burst={p_uw:.2f} uW ({e_pj:.1f} pJ/eval)",
        flush=True,
    )
    return dict(
        tag=tag, corner=corner, vdd=vdd, temp=temp, freq_mhz=freq_mhz,
        passed=dec_ok, total=dec_tot, weights_ok=q_ok,
        p_burst_uw=round(p_uw, 3), e_eval_pj=round(e_pj, 2), ok=ok,
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jobs", type=int, default=10)
    p.add_argument("--col-pex", type=Path, default=ROOT / "build/layout/col/v/acim_column_pex.spice")
    p.add_argument("--arr-pex", type=Path, default=ROOT / "build/layout/array/v/acim_array_pex.spice")
    p.add_argument("--work", type=Path, default=ROOT / "build/pex_pvt")
    args = p.parse_args()

    col_txt = args.col_pex.read_text()
    m_c = re.search(r"^\.subckt\s+acim_column\s+((?:[^\n]*\n)(?:\+[^\n]*\n)*)", col_txt, re.M | re.I)
    assert m_c
    col_pins = re.sub(r"\n\+", " ", m_c.group(1)).split()
    sum_node, ref_node = find_col_sum_ref_nodes(col_txt)
    print(f"Column PEX ({args.col_pex.name}): sum={sum_node}, ref={ref_node}")

    arr_txt = args.arr_pex.read_text()
    m_a = re.search(r"^\.subckt\s+acim_array\s+((?:[^\n]*\n)(?:\+[^\n]*\n)*)", arr_txt, re.M | re.I)
    assert m_a
    arr_pins = re.sub(r"\n\+", " ", m_a.group(1)).split()

    # 1. Full 45-corner PVT grid + 16 local-mismatch runs on acim_column_pex.spice
    col_jobs = []
    for corner, vdd, temp in itertools.product(("tt", "ss", "ff", "sf", "fs"), (1.62, 1.80, 1.98), (-40.0, 25.0, 110.0)):
        freq = 0.5 if temp > 80 else 1.0
        tag = f"pvt_{corner}_{vdd:.2f}V_{int(temp)}C"
        col_jobs.append((tag, corner, vdd, temp, freq, None))
    for seed in range(101, 109):
        col_jobs.append((f"mm_tt_s{seed}", "tt", 1.80, 25.0, 1.0, seed))
        col_jobs.append((f"mm_ss_s{seed}", "ss", 1.62, -40.0, 1.0, seed))

    # 2. 5-process-corner extreme PVT matrix on full 8x4 acim_array_pex.spice (9,628 caps, VEXT held at 3.3V!)
    arr_jobs = [
        ("arr_tt_nom",  "tt", 1.80,  25.0, 1.0),
        ("arr_ss_cold", "ss", 1.62, -40.0, 1.0),
        ("arr_ff_hot",  "ff", 1.98, 110.0, 0.5),
        ("arr_sf_cold", "sf", 1.62, -40.0, 1.0),
        ("arr_fs_hot",  "fs", 1.98, 110.0, 0.5),
    ]

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        col_futs = [
            pool.submit(run_col_case, args.col_pex.resolve(), col_pins, sum_node, ref_node, args.work, *j)
            for j in col_jobs
        ]
        arr_futs = [
            pool.submit(run_arr_case, args.arr_pex.resolve(), arr_pins, args.work, *j)
            for j in arr_jobs
        ]
        col_res = [f.result() for f in col_futs]
        arr_res = [f.result() for f in arr_futs]

    # Write CSV reports to docs/
    col_csv = ROOT / "docs/pex_pvt_column.csv"
    with col_csv.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(col_res[0].keys()))
        w.writeheader()
        w.writerows(col_res)

    arr_csv = ROOT / "docs/pex_pvt_array.csv"
    with arr_csv.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(arr_res[0].keys()))
        w.writeheader()
        w.writerows(arr_res)

    col_pvt = [r for r in col_res if r["seed"] == ""]
    col_mm = [r for r in col_res if r["seed"] != ""]
    pvt_pass = sum(r["ok"] for r in col_pvt)
    mm_pass = sum(r["ok"] for r in col_mm)
    arr_pass = sum(r["ok"] for r in arr_res)
    worst_pvt_m = min(r["min_margin_steps"] for r in col_pvt)
    worst_mm_m = min(r["min_margin_steps"] for r in col_mm)
    print("\n=== POST-LAYOUT PEX PVT & MISMATCH SUMMARY ===")
    print(f"Column PEX 45-corner PVT grid:   {pvt_pass}/{len(col_pvt)} corners PASS ({sum(r['passed'] for r in col_pvt)}/{sum(r['total'] for r in col_pvt)} midpoints), worst margin = {worst_pvt_m:.4f} step")
    print(f"Column PEX 16-seed mismatch MC:  {mm_pass}/{len(col_mm)} seeds PASS ({sum(r['passed'] for r in col_mm)}/{sum(r['total'] for r in col_mm)} midpoints), worst margin = {worst_mm_m:.4f} step")
    print(f"Full 8x4 Array PEX 5-corner PVT: {arr_pass}/{len(arr_res)} corners PASS ({sum(r['passed'] for r in arr_res)}/{sum(r['total'] for r in arr_res)} decisions)")
    print(f"CSVs written -> {col_csv}, {arr_csv}")
    return int(pvt_pass != len(col_pvt) or mm_pass != len(col_mm) or arr_pass != len(arr_res))


if __name__ == "__main__":
    raise SystemExit(main())
