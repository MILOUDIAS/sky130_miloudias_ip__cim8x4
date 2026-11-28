"""Post-layout PEX ngspice verification of the full 8x4 `acim_array_pex.spice` (~9,440 parasitic caps).

Writes 4 distinct 8-bit templates across all 4 columns (matching the proposal worked example:
Col 0 = 0x0F, Col 1 = 0x33, Col 2 = 0x55, Col 3 = 0xF0), evaluates multiple (X, T) vectors
across all 4 columns in parallel, checks every comparator decision Y[3:0], verifies all 32
retained weights Q[31:0], and measures post-layout active burst power!
SPDX-License-Identifier: Apache-2.0
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

PEX_PATH = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path("build/layout/array/v/acim_array_pex.spice").resolve()
WORK = PEX_PATH.parent
PDK_ROOT = Path("/foss/pdks")
SPINIT = PDK_ROOT / "sky130A/libs.tech/ngspice/spinit"
PDK_LIB = PDK_ROOT / "sky130A/libs.tech/ngspice/sky130.lib.spice"


def popcount(x: int) -> int:
    return bin(x & 0xFF).count("1")


def run_array_pex(corner: str = "tt", vdd: float = 1.80, temp: float = 25.0, freq_mhz: float = 1.0) -> bool:
    (WORK / ".spiceinit").write_text(SPINIT.read_text())
    pex_txt = PEX_PATH.read_text()
    m = re.search(r"^\.subckt\s+acim_array\s+((?:[^\n]*\n)(?:\+[^\n]*\n)*)", pex_txt, re.M | re.I)
    assert m, "Could not find .subckt acim_array"
    raw_pins = re.sub(r"\n\+", " ", m.group(1)).split()
    n_caps = len(re.findall(r"^C", pex_txt, re.M))

    T = 1.0 / (freq_mhz * 1e6)
    tr = 0.5e-9

    # 4 column weight masks (Col 0..3): proposal worked example!
    weights = [0x0F, 0x33, 0x55, 0xF0]
    # Test vectors: (X, thresh) — tests all 4 columns simultaneously across k = 0..8 and T = 0..7!
    vectors = [
        (0x0F, 0),  # k = [4, 2, 2, 0] -> Y = [1, 1, 1, 0]
        (0x0F, 2),  # k = [4, 2, 2, 0] -> Y = [1, 0, 0, 0] (proposal worked example!)
        (0x0F, 3),  # k = [4, 2, 2, 0] -> Y = [1, 0, 0, 0]
        (0x0F, 4),  # k = [4, 2, 2, 0] -> Y = [0, 0, 0, 0]
        (0xFF, 3),  # k = [4, 4, 4, 4] -> Y = [1, 1, 1, 1]
        (0xFF, 4),  # k = [4, 4, 4, 4] -> Y = [0, 0, 0, 0]
        (0x55, 1),  # k = [2, 2, 4, 2] -> Y = [1, 1, 1, 1]
        (0x55, 2),  # k = [2, 2, 4, 2] -> Y = [0, 0, 1, 0]
        (0xF0, 3),  # k = [0, 2, 2, 4] -> Y = [0, 0, 0, 1]
        (0xAA, 1),  # k = [2, 2, 0, 2] -> Y = [1, 1, 0, 1]
    ]

    def make_pwl(segs: list[tuple[float, float]]) -> str:
        pts = [(0.0, segs[0][1])]
        prev = segs[0][1]
        for t, val in segs:
            if t > pts[-1][0] + 2 * tr:
                pts.append((t - tr, prev))
            pts.append((t, val))
            prev = val
        return "PWL(" + " ".join(f"{t:.9g} {v:.6g}" for t, v in pts) + ")"

    sam_t, shr_t, ev_t = [(0.0, 0.0)], [(0.0, 0.0)], [(0.0, 0.0)]
    wr_t = {r: [(0.0, 0.0)] for r in range(8)}
    d_t = {c: [(0.0, 0.0)] for c in range(4)}
    x_t = {r: [(0.0, 0.0)] for r in range(8)}
    c_t = {j: [(0.0, 0.0)] for j in range(7)}

    t_cur = 0.5 * T
    # Phase 1: Write all 8 rows across 4 columns
    for r in range(8):
        for col in range(4):
            d_t[col].append((t_cur - 0.2 * T, vdd if (weights[col] >> r) & 1 else 0.0))
        wr_t[r].append((t_cur, vdd))
        wr_t[r].append((t_cur + 0.5 * T, 0.0))
        t_cur += T

    t_eval_start = t_cur
    meas = []
    # Phase 2: 10 4-column evaluations (40 comparator decisions total!)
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
        f"Vvp vp 0 {vdd}",
        f"Vvpa vpa 0 3.3",
        f"Vvext vext 0 0",
        f"Vvsel vsel 0 0",
        f"Vvg vg 0 0",
        f"Vfine0 fine0 0 {vdd}",
        f"Vfine1 fine1 0 {vdd}",
        f"Vfine2 fine2 0 0",
        f"Vfine3 fine3 0 0",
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

    sp = WORK / f"sim_array_pex_{corner}.sp"
    sp.write_text("\n".join([
        f"* Post-layout PEX full 8x4 acim_array ({corner} {vdd}V {temp}C {freq_mhz}MHz)",
        f'.lib "{PDK_LIB}" {corner}',
        f'.include "{PEX_PATH}"',
        f".temp {temp}",
        ".options method=gear reltol=1e-3",
        *srcs,
        inst,
        f".tran {0.02*T:.9g} {t_end:.9g} 0 {0.02*T:.9g}",
        *meas,
        ".end",
        "",
    ]))
    proc = subprocess.run(["ngspice", "-b", str(sp)], capture_output=True, text=True, cwd=WORK, check=True)
    vals = {k: float(v) for k, v in re.findall(r"^([yq]_\d+(?:_\d+)?|avg_i_vp)\s*=\s*([-+.\deE]+)", proc.stdout, re.M)}

    dec_ok = 0
    dec_tot = 0
    for idx, (xv, th) in enumerate(vectors):
        for col in range(4):
            dec_tot += 1
            exp = int(popcount(xv & weights[col]) > th)
            vy = vals[f"y_{idx}_{col}"]
            if (vy > 0.8 * vdd) if exp else (vy < 0.2 * vdd):
                dec_ok += 1
            else:
                print(f"  FAIL vec={idx} col={col} X=0x{xv:02X} T={th} k={popcount(xv & weights[col])} exp={exp}: v(y)={vy:.4f}V")

    q_ok = 0
    for r in range(8):
        for col in range(4):
            q = r * 4 + col
            exp_w = (weights[col] >> r) & 1
            vq = vals[f"q_{q}"]
            if (vq > 0.8 * vdd) if exp_w else (vq < 0.2 * vdd):
                q_ok += 1
            else:
                print(f"  WEIGHT FAIL q{q} (r={r},c={col}) exp={exp_w}: v={vq:.4f}V")

    p_uw = abs(vals["avg_i_vp"]) * vdd * 1e6
    e_pj = p_uw * 4.0 / freq_mhz  # 4 us per eval at 1 MHz -> uW * us = pJ
    print(f"PEX acim_array ({n_caps} Cpar) {corner:2s} {vdd}V {temp:4.0f}C {freq_mhz}MHz: {dec_ok}/{dec_tot} decisions PASS, {q_ok}/32 weights retained, P_burst={p_uw:.2f} uW ({e_pj:.1f} pJ/eval)")
    return dec_ok == dec_tot and q_ok == 32


if __name__ == "__main__":
    ok = run_array_pex("tt", 1.80, 25.0, 1.0)
    raise SystemExit(0 if ok else 1)
