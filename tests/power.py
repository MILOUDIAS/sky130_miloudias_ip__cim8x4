"""Measure whole-core 4-column analog burst power, energy per evaluation, and idle power. SPDX-License-Identifier: Apache-2.0"""
import argparse
import csv
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analog"))
from generate import array, names, instance


def simulate_power(pdk: Path, ngspice: str, work: Path, corner: str, vdd: float, temp: float, mhz: float = 1.0):
    work = work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    spinit = pdk.resolve().parent / "spinit"
    if spinit.is_file():
        (work / ".spiceinit").write_text(spinit.read_text())
    (work / "array.spice").write_text(array(4))

    masks = [0x55, 0xAA, 0x55, 0xAA]
    period = 1000.0 / mhz
    signals = {s: {} for s in ["sam", "shr", "ev", "vsel", "vg"] + names("x", 8) + names("wr", 8)
               + names("d", 4) + names("coarse", 7) + names("fine", 4)}

    def put(name, t, val):
        signals[name][t] = int(val)

    for row in range(8):
        st = 10 + 40 * row
        for c, m in enumerate(masks):
            put(f"d{c}", st, (m >> row) & 1)
        put(f"wr{row}", st + 6, 1)
        put(f"wr{row}", st + 28, 0)

    n_frames = 6
    for i in range(n_frames):
        t = 400 + i * 4 * period
        x = 0x55 if i % 2 == 0 else 0xAA
        for r in range(8):
            put(f"x{r}", t, (x >> r) & 1)
        for j in range(7):
            put(f"coarse{j}", t, j < 3)
        for j in range(4):
            put(f"fine{j}", t, j < 2)
        for nm, r0, f0 in [("sam", 0.5, 1.0), ("shr", 1.5, 3.5), ("ev", 2.0, 3.0)]:
            put(nm, t + r0 * period, 1)
            put(nm, t + f0 * period, 0)

    stop = 400 + n_frames * 4 * period + 4 * period
    nodes = (["vp", "0", "sam", "shr", "ev"] + names("x", 8) + names("wr", 8) + names("d", 4)
             + names("coarse", 7) + names("fine", 4) + names("y", 4) + names("q", 32)
             + ["vpa", "vext", "vsel", "vg"])
    lines = [
        "Whole-core 4-column burst and idle power",
        f'.lib "{pdk.resolve()}" {corner}',
        f'.include "{ROOT / "analog/cells.spice"}"',
        f'.include "{work / "array.spice"}"',
        f".temp {temp}",
        ".options method=gear reltol=1e-4",
        f"Vsupply vp 0 {vdd}",
        "Vanalog vpa 0 3.3",
        "Vext vext 0 3.3",
        instance("dut", nodes, "acim_array"),
    ]
    for nm, ch in signals.items():
        val = 0
        pairs = ["0 0"]
        for tm, nw in sorted(ch.items()):
            if nw != val:
                pairs.extend([f"{tm:.4f}n {val * vdd:g}", f"{tm + 0.5:.4f}n {nw * vdd:g}"])
                val = nw
        lines.append(f"V_{nm} {nm} 0 PWL(" + " ".join(pairs) + ")")

    # Steady-state burst over last 4 frames, then idle after 1 period settle
    t_b0 = 400 + 2 * 4 * period
    t_b1 = 400 + n_frames * 4 * period
    t_i0 = t_b1 + period
    t_i1 = stop
    lines += [
        f".tran 10n {stop:.4f}n 0 12n",
        f".meas tran i_burst AVG i(Vsupply) FROM={t_b0:.4f}n TO={t_b1:.4f}n",
        f".meas tran i_vpa AVG i(Vanalog) FROM={t_b0:.4f}n TO={t_b1:.4f}n",
        f".meas tran i_idle AVG i(Vsupply) FROM={t_i0:.4f}n TO={t_i1:.4f}n",
        ".end",
        "",
    ]
    deck = work / "power.sp"
    deck.write_text("\n".join(lines))
    sim = shutil.which(ngspice)
    if not sim:
        raise SystemExit("ngspice not found")
    cmd = [str(Path(sim).resolve()), "-b", str(deck)]
    if not spinit.is_file():
        cmd.insert(1, "-n")
    out = subprocess.run(cmd, capture_output=True, text=True, cwd=work, check=True).stdout
    (work / "ngspice.log").write_text(out)
    vals = {k: float(v) for k, v in re.findall(r"^(i_[a-z_]+)\s*=\s*([-+.\deE]+)", out, re.M)}
    p_burst = -vals["i_burst"] * vdd * 1e6
    p_vpa = -vals["i_vpa"] * 3.3 * 1e6
    p_idle = -vals["i_idle"] * vdd * 1e6
    e_eval = p_burst * (4.0 / mhz)
    return dict(
        corner=corner, vdd_V=vdd, temp_C=temp, mhz=mhz,
        burst_uW=round(p_burst, 3), energy_pJ_per_eval=round(e_eval, 2),
        vdda_uW=round(p_vpa, 5), idle_uW=round(p_idle, 5),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pdk", type=Path, required=True)
    p.add_argument("--ngspice", default="ngspice")
    p.add_argument("--work", type=Path, default=Path("build/power"))
    args = p.parse_args()
    corners = [("tt", 1.80, 25), ("ss", 1.62, -40), ("ff", 1.98, 110)]
    rows = [simulate_power(args.pdk, args.ngspice, args.work / f"{c}_{v}_{t}", c, v, t) for c, v, t in corners]
    args.work.mkdir(parents=True, exist_ok=True)
    with (args.work / "power_results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(f"{r['corner']} {r['vdd_V']}V {r['temp_C']}C: burst={r['burst_uW']:.2f} uW "
              f"({r['energy_pJ_per_eval']:.1f} pJ/eval), idle={r['idle_uW']:.5f} uW, VDDA={r['vdda_uW']:.5f} uW")
    bad = any(r["burst_uW"] > 100.0 or r["idle_uW"] > 20.0 for r in rows)
    return int(bad)


if __name__ == "__main__":
    raise SystemExit(main())
