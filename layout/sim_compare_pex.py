"""Simulate post-layout PEX extracted comparator (TT 1.8V 25C and SS 1.62V -40C, +-5 mV & offset check)."""
import re
import subprocess
import sys
from pathlib import Path

pex_path = Path(sys.argv[1]).resolve()
work = pex_path.parent
(work / ".spiceinit").write_text(Path("/foss/pdks/sky130A/libs.tech/ngspice/spinit").read_text())
pex = pex_path.read_text()
m = re.search(r"^\.subckt\s+compare\s+(.+)$", pex, re.M | re.I)
pins = m.group(1).split()
n_caps = len(re.findall(r"^C", pex, re.M))
print(f"PEX {pex_path.name}: pins={pins}, extracted_parasitic_caps={n_caps}")

for corner, vdd, temp, cm in [("tt", 1.80, 25, 0.90), ("ss", 1.62, -40, 0.405), ("ss", 1.62, -40, 0.81), ("ff", 1.98, 110, 1.35)]:
    hi = {"sig": "s_hi", "ref": "r_hi", "ev": "ev", "decision": "y_hi", "vp": "vp", "vn": "0"}
    lo = {"sig": "s_lo", "ref": "r_lo", "ev": "ev", "decision": "y_lo", "vp": "vp", "vn": "0"}
    inst_hi = "Xhi " + " ".join(hi[p] for p in pins) + " compare"
    inst_lo = "Xlo " + " ".join(lo[p] for p in pins) + " compare"
    # Sweep +-2 mV, +-5 mV, +-10 mV to bracket exact systematic PEX offset
    for diff_mv in (2, 5, 10):
        dv = diff_mv * 0.5e-3
        sp = work / f"pex_{corner}_{int(cm*1000)}_{diff_mv}mv.sp"
        sp.write_text(f"""* PEX compare {corner}
.lib "/foss/pdks/sky130A/libs.tech/ngspice/sky130.lib.spice" {corner}
.include "{pex_path}"
.temp {temp}
.options method=gear reltol=1e-4
Vdd vp 0 {vdd}
Vs1 s_hi 0 {cm + dv}
Vr1 r_hi 0 {cm - dv}
Vs2 s_lo 0 {cm - dv}
Vr2 r_lo 0 {cm + dv}
Vev ev 0 PULSE(0 {vdd} 500n 0.5n 0.5n 1000n 4000n)
{inst_hi}
{inst_lo}
.tran 5n 1600n 0 5n
.meas tran y_hi_v FIND v(y_hi) AT=1470n
.meas tran y_lo_v FIND v(y_lo) AT=1470n
.end
""")
        out = subprocess.run(["ngspice", "-b", str(sp)], capture_output=True, text=True, cwd=work, check=True).stdout
        vals = {k: float(v) for k, v in re.findall(r"^(y_(?:hi|lo)_v)\s*=\s*([-+.\deE]+)", out, re.M)}
        ok = vals["y_hi_v"] > 0.8 * vdd and vals["y_lo_v"] < 0.2 * vdd
        print(f"  PEX {corner:2s} {vdd}V {temp:4d}C cm={cm:.3f}V (+-{diff_mv:2d}mV): y_hi={vals['y_hi_v']:.3f}V y_lo={vals['y_lo_v']:.3f}V -> {'PASS' if ok else 'FAIL'}")
        if ok:
            break
