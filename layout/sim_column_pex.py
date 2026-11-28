"""Post-layout PEX ngspice verification of extracted `acim_column_pex.spice`.

Runs directed midpoint and boundary sweeps on the Magic-extracted single-column netlist
(with all ~2,550 layout parasitic capacitors!) across TT 1.80V 25C and cold SS 1.62V -40C.
SPDX-License-Identifier: Apache-2.0
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

PEX_PATH = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path("build/layout/col/v/acim_column_pex.spice").resolve()
WORK = PEX_PATH.parent
PDK_ROOT = Path("/foss/pdks")
SPINIT = PDK_ROOT / "sky130A/libs.tech/ngspice/spinit"
PDK_LIB = PDK_ROOT / "sky130A/libs.tech/ngspice/sky130.lib.spice"


def run_col_pex(corner: str, vdd: float, temp: float, freq_mhz: float = 1.0):
    (WORK / ".spiceinit").write_text(SPINIT.read_text())
    pex_txt = PEX_PATH.read_text()
    # Extract exact .subckt acim_column pin order (handles multi-line '+' continuations!)
    m = re.search(r"^\.subckt\s+acim_column\s+((?:[^\n]*\n)(?:\+[^\n]*\n)*)", pex_txt, re.M | re.I)
    assert m, "Could not find .subckt acim_column"
    raw_pins = re.sub(r"\n\+", " ", m.group(1)).split()
    n_caps = len(re.findall(r"^C", pex_txt, re.M))

    T = 1.0 / (freq_mhz * 1e6)  # 1 us at 1 MHz
    tr = 0.5e-9

    # Test sequence:
    # 1) Write W = 0xFF (all 8 rows = 1) during t in [0, 8*T] (each row write takes 1 clock, wr high in 2nd half)
    # 2) Evaluate 16 nearest midpoint boundaries (T = 0..7, k = T and k = T+1, frac = 1/2 -> fine = 0011)
    #    Each eval takes 4*T: [0..T] SAMPLE (sam high 0.5T..1.0T), [T..2T] SHARE (shr high 1.5T..3.5T),
    #    [2T..3T] COMPARE (ev high 2.0T..3.0T), [3T..4T] LATCH.
    cases = []
    for thresh in range(8):
        for k in (thresh, thresh + 1):
            x_val = (1 << k) - 1  # k ones
            cases.append((thresh, k, x_val, int(k > thresh)))

    # Build PWL waveforms for every control signal
    pwls: dict[str, list[tuple[float, float]]] = {}

    def set_pwl(net: str, segs: list[tuple[float, float]]):
        pwls[net] = segs

    def make_pwl_str(segs: list[tuple[float, float]]) -> str:
        pts = [(0.0, segs[0][1])]
        prev = segs[0][1]
        for t, val in segs:
            if t > pts[-1][0] + 2 * tr:
                pts.append((t - tr, prev))
            pts.append((t, val))
            prev = val
        return "PWL(" + " ".join(f"{t:.9g} {v:.6g}" for t, v in pts) + ")"

    # Initialize timelines
    ev_t, sam_t, shr_t = [(0.0, 0.0)], [(0.0, 0.0)], [(0.0, 0.0)]
    wr_t = {r: [(0.0, 0.0)] for r in range(8)}
    x_t = {r: [(0.0, 0.0)] for r in range(8)}
    c_t = {j: [(0.0, 0.0)] for j in range(7)}

    t_cur = 0.5 * T
    # Phase 1: Write all 8 rows with d = 1 (W = 0xFF)
    for r in range(8):
        wr_t[r].append((t_cur, vdd))
        wr_t[r].append((t_cur + 0.5 * T, 0.0))
        t_cur += T

    # Phase 2: 16 midpoint evaluations
    meas_lines = []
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
        t_samp = t0 + 2.97 * T
        meas_lines.append(f".meas tran y_{idx} FIND v(y) AT={t_samp:.9g}")
        t_cur += 4.0 * T

    t_end = t_cur + T
    # Readback check of all 8 retained weights at t_end - 0.1*T
    for r in range(8):
        meas_lines.append(f".meas tran q_{r} FIND v(q{r}) AT={t_end - 0.1*T:.9g}")

    # Generate voltage sources
    srcs = [
        f"Vvp vp 0 {vdd}",
        f"Vd d 0 {vdd}",
        f"Vvxi vxi 0 0",
        f"Vvgh vg_h 0 0",
        f"Vfine0 fine0 0 {vdd}",
        f"Vfine1 fine1 0 {vdd}",
        f"Vfine2 fine2 0 0",
        f"Vfine3 fine3 0 0",
        f"Vsam sam 0 {make_pwl_str(sam_t)}",
        f"Esamb samb 0 VALUE='({vdd}) - v(sam)'",
        f"Vshr shr 0 {make_pwl_str(shr_t)}",
        f"Eshrb shrb 0 VALUE='({vdd}) - v(shr)'",
        f"Vev ev 0 {make_pwl_str(ev_t)}",
    ]
    for r in range(8):
        srcs.append(f"Vwr{r} wr{r} 0 {make_pwl_str(wr_t[r])}")
        srcs.append(f"Ewrb{r} wr{r}b 0 VALUE='({vdd}) - v(wr{r})'")
        srcs.append(f"Vx{r} x{r} 0 {make_pwl_str(x_t[r])}")
    for j in range(7):
        srcs.append(f"Vc{j} coarse{j} 0 {make_pwl_str(c_t[j])}")

    pin_map = {p: ("0" if p == "vn" else p) for p in raw_pins}
    inst = "Xcol " + " ".join(pin_map[p] for p in raw_pins) + " acim_column"

    sp = WORK / f"sim_col_pex_{corner}.sp"
    sp.write_text("\n".join([
        f"* Post-layout PEX acim_column ({corner} {vdd}V {temp}C {freq_mhz}MHz)",
        f'.lib "{PDK_LIB}" {corner}',
        f'.include "{PEX_PATH}"',
        f".temp {temp}",
        ".options method=gear reltol=1e-4",
        *srcs,
        inst,
        f".tran {0.01*T:.9g} {t_end:.9g} 0 {0.01*T:.9g}",
        *meas_lines,
        ".end",
        "",
    ]))
    proc = subprocess.run(["ngspice", "-b", str(sp)], capture_output=True, text=True, cwd=WORK, check=True)
    vals = {k: float(v) for k, v in re.findall(r"^([yq]_\d+)\s*=\s*([-+.\deE]+)", proc.stdout, re.M)}
    passed = 0
    for idx, (thresh, k, _, exp) in enumerate(cases):
        vy = vals[f"y_{idx}"]
        ok = (vy > 0.8 * vdd) if exp else (vy < 0.2 * vdd)
        if ok:
            passed += 1
        else:
            print(f"  FAIL T={thresh} k={k} exp={exp}: v(y)={vy:.4f}V")
    ret = sum(1 for r in range(8) if vals[f"q_{r}"] > 0.8 * vdd)
    print(f"PEX acim_column ({n_caps} Cpar) {corner:2s} {vdd}V {temp:4.0f}C {freq_mhz}MHz: {passed}/{len(cases)} midpoints PASS, {ret}/8 weights retained")
    return passed == len(cases) and ret == 8


if __name__ == "__main__":
    ok1 = run_col_pex("tt", 1.80, 25, 1.0)
    ok2 = run_col_pex("ss", 1.62, -40, 1.0)
    ok3 = run_col_pex("ff", 1.98, 110, 0.5)
    raise SystemExit(0 if (ok1 and ok2 and ok3) else 1)
