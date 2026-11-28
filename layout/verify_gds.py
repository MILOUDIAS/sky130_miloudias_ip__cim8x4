"""Unified SKY130A physical verification runner: Magic DRC, KLayout DRC, Netgen LVS, and Magic PEX.
SPDX-License-Identifier: Apache-2.0
"""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

PDK_ROOT = Path(os.environ.get("PDK_ROOT", "/foss/pdks"))
MAGICRC = PDK_ROOT / "sky130A/libs.tech/magic/sky130A.magicrc"
NETGEN_SETUP = PDK_ROOT / "sky130A/libs.tech/netgen/sky130A_setup.tcl"
KLAYOUT_DRC = PDK_ROOT / "sky130A/libs.tech/klayout/drc/sky130A_mr.drc"


def normalize_magic_diodes(spice_text: str) -> str:
    """Convert Magic sky130A.tech diode area*1e12 / perim*1e6 extraction to um^2 / um for ngspice-47 & LVS parity."""
    def fix_line(m):
        line = m.group(0)
        line = re.sub(r"area=([0-9.eE+-]+)", lambda x: f"area={float(x.group(1))/1e12:g}", line)
        line = re.sub(r"perim=([0-9.eE+-]+)", lambda x: f"perim={float(x.group(1))/1e6:g}", line)
        line = re.sub(r"pj=([0-9.eE+-]+)", lambda x: f"pj={float(x.group(1))/1e6:g}", line)
        return line
    return re.sub(r"^[XD].*sky130_fd_pr__diode_.*$", fix_line, spice_text, flags=re.M)


def run_magic(gds: Path, cell: str, work: Path, do_pex: bool = True):
    work.mkdir(parents=True, exist_ok=True)
    tcl = work / "verify.tcl"
    lvs_sp = work / f"{cell}_lvs.spice"
    pex_sp = work / f"{cell}_pex.spice"
    tcl.write_text(f"""gds flatglob *__cap_mim*
gds read {gds.resolve()}
load {cell}
select top cell
set bb [box values]
set sc [cif ostyle]
puts "BBOX_INTERNAL: $bb"
drc style drc(full)
drc on
drc check
drc catchup
set drc_cnt [drc list count total]
puts "MAGIC_DRC_TOTAL: $drc_cnt"
if {{$drc_cnt > 0}} {{
    foreach {{rule boxes}} [drc list why] {{
        puts "MAGIC_DRC_WHY: $rule ([llength $boxes])"
    }}
}}
extract all
ext2spice lvs
ext2spice -o {lvs_sp.resolve()}
quit -noprompt
""")
    proc = subprocess.run(
        ["magic", "-dnull", "-noconsole", "-rcfile", str(MAGICRC), str(tcl.resolve())],
        capture_output=True, text=True, cwd=work,
    )
    out = proc.stdout + "\n" + proc.stderr
    (work / "magic.log").write_text(out)
    m = re.search(r"MAGIC_DRC_TOTAL:\s*(\d+)", out)
    drc_total = int(m.group(1)) if m else -1
    whys = re.findall(r"MAGIC_DRC_WHY:\s*(.+)", out)
    if lvs_sp.is_file():
        lvs_sp.write_text(normalize_magic_diodes(lvs_sp.read_text()))
    if do_pex:
        # Run PEX in a fresh Magic session (never preceded by `ext2spice lvs`) to avoid Magic 8.3.685
        # in-memory node-cap table corruption when switching from `ext2spice lvs` to `cthresh 0`.
        pex_dir = work / "pex_tmp"
        pex_dir.mkdir(parents=True, exist_ok=True)
        pex_tcl = pex_dir / "pex.tcl"
        pex_tcl.write_text(f"""gds flatglob *__cap_mim*
gds read {gds.resolve()}
load {cell}
extract all
ext2spice default
ext2spice format ngspice
ext2spice scale off
ext2spice subcircuits top on
ext2spice cthresh 0
ext2spice rthresh infinite
ext2spice -o {pex_sp.resolve()}
quit -noprompt
""")
        p2 = subprocess.run(
            ["magic", "-dnull", "-noconsole", "-rcfile", str(MAGICRC), str(pex_tcl.resolve())],
            capture_output=True, text=True, cwd=pex_dir,
        )
        (work / "magic_pex.log").write_text(p2.stdout + "\n" + p2.stderr)
        if pex_sp.is_file():
            pex_sp.write_text(normalize_magic_diodes(pex_sp.read_text()))
    return drc_total, whys, lvs_sp, pex_sp


def run_klayout_drc(gds: Path, work: Path):
    report = work / "klayout_drc.lyrdb"
    if report.exists():
        report.unlink()
    proc = subprocess.run(
        [
            "klayout", "-b", "-r", str(KLAYOUT_DRC),
            "-rd", f"input={gds.resolve()}",
            "-rd", f"report={report.resolve()}",
            "-rd", "feol=true", "-rd", "beol=true", "-rd", "offgrid=true",
        ],
        capture_output=True, text=True, cwd=work,
    )
    (work / "klayout_drc.log").write_text(proc.stdout + "\n" + proc.stderr)
    if not report.is_file():
        return -1, []
    txt = report.read_text()
    items = re.findall(r"<category>'([^']+)'</category>", txt)
    counts = {}
    for cat in items:
        counts[cat] = counts.get(cat, 0) + 1
    return len(items), [f"{k} ({v})" for k, v in sorted(counts.items())]


def run_netgen_lvs(lvs_sp: Path, cell: str, ref_sp: Path, ref_cell: str, work: Path):
    lvs_out = work / f"lvs_{cell}.out"
    subprocess.run(
        [
            "netgen", "-batch", "lvs",
            f"{lvs_sp.resolve()} {cell}",
            f"{ref_sp.resolve()} {ref_cell}",
            str(NETGEN_SETUP),
            str(lvs_out.resolve()),
        ],
        capture_output=True, text=True, cwd=work,
    )
    txt = lvs_out.read_text() if lvs_out.is_file() else ""
    matched = "Circuits match uniquely" in txt
    return matched, lvs_out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("gds", type=Path)
    p.add_argument("--cell", required=True)
    p.add_argument("--ref", type=Path, required=True)
    p.add_argument("--ref-cell", default=None)
    p.add_argument("--work", type=Path, required=True)
    p.add_argument("--no-pex", action="store_true")
    p.add_argument("--no-klayout", action="store_true")
    args = p.parse_args()

    ref_cell = args.ref_cell or args.cell
    m_drc, m_whys, lvs_sp, pex_sp = run_magic(args.gds, args.cell, args.work, do_pex=not args.no_pex)
    print(f"Magic DRC ({args.cell}): {m_drc}")
    for w in m_whys[:15]:
        print(f"  Magic: {w}")
    k_drc, k_cats = (-1, []) if args.no_klayout else run_klayout_drc(args.gds, args.work)
    if not args.no_klayout:
        print(f"KLayout DRC ({args.cell}): {k_drc}")
        for c in k_cats[:15]:
            print(f"  KLayout: {c}")
    lvs_ok, lvs_out = run_netgen_lvs(lvs_sp, args.cell, args.ref, ref_cell, args.work)
    print(f"Netgen LVS ({args.cell}): {'MATCH' if lvs_ok else 'MISMATCH'} ({lvs_out})")
    return int(m_drc != 0 or (not args.no_klayout and k_drc != 0) or not lvs_ok)


if __name__ == "__main__":
    raise SystemExit(main())
