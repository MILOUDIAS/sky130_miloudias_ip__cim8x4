#!/usr/bin/env bash
# Generate, LVS-check and render the transistor-level schematics. SPDX-License-Identifier: Apache-2.0
# Needs PDK_ROOT (sky130A), xschem, netgen, xvfb-run, rsvg-convert and python3 with Pillow.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out
SETUP="$PDK_ROOT/sky130A/libs.tech/netgen/sky130A_setup.tcl"
NETGEN=$(command -v netgen-lvs || command -v netgen)
# Reference netlist: cells.spice with sample_cap_4 / sample_cap_1 resolved for Netgen, plus per-column composites.
python3 - <<'PY'
from pathlib import Path
cells = Path("../analog/cells.spice").read_text()
cells_lvs = cells.replace(" params: size=4", "").replace("m={size} mf={size}", "m=4 mf=4")
cells_lvs += "\n.subckt sample_cap_1 src bus sam samb shr shrb vp vn\n"
cells_lvs += "Xsam src plate sam samb vp vn tg\n"
cells_lvs += "Xshare plate bus shr shrb vp vn tg_share\n"
cells_lvs += "Xcap plate vn sky130_fd_pr__cap_mim_m3_1 w=5 l=5 m=1 mf=1\n.ends\n"
Path("out/ref.spice").write_text(cells_lvs + Path("ref_composites.spice").read_text())
arr = Path("../analog/acim_array.spice").read_text()
arr_lvs = arr.replace("sample_cap size=4", "sample_cap").replace("sample_cap size=1", "sample_cap_1")
Path("out/ref_array.spice").write_text(cells_lvs + "\n" + arr_lvs)
PY
for cell in compare cim_cell vext_path; do
    rm -f "out/${cell}.spice" "out/lvs_${cell}.out" "out/${cell}.svg" "out/${cell}.png"
    python3 "make_${cell}.py" "${cell}.sch"
    xschem --rcfile xschemrc -x -q -n -s --tcl "set lvs_netlist 1" -o out "${cell}.sch" >/dev/null 2>&1 || true
    "$NETGEN" -batch lvs "out/ref.spice ${cell}" "out/${cell}.spice ${cell}" "$SETUP" "out/lvs_${cell}.out" >/dev/null 2>&1 || true
    if grep -q "Circuits match uniquely" "out/lvs_${cell}.out"; then echo "LVS ${cell}: match"; else echo "LVS ${cell}: FAIL"; exit 1; fi
    xvfb-run -a xschem --rcfile xschemrc --tcl "set dark_colorscheme 0" -q \
        --command "xschem zoom_full; xschem print svg out/${cell}.svg; xschem exit closewindow force" "${cell}.sch" >/dev/null 2>&1 || true
    if command -v rsvg-convert >/dev/null 2>&1; then
        rsvg-convert -w 2600 -b white "out/${cell}.svg" -o "out/${cell}.png"
    elif command -v cairosvg >/dev/null 2>&1; then
        cairosvg -W 2600 "out/${cell}.svg" -o "out/${cell}.png"
    else
        echo "Need rsvg-convert or cairosvg to render PNGs" >&2; exit 1
    fi
    python3 - "out/${cell}.png" <<'PY'
import sys
from PIL import Image, ImageChops
p = sys.argv[1]
im = Image.open(p).convert("RGBA")
bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
im = Image.alpha_composite(bg, im).convert("RGB")
box = ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox()
m = 40
if box:
    im = im.crop((max(box[0] - m, 0), max(box[1] - m, 0), min(box[2] + m, im.width), min(box[3] + m, im.height)))
im.save(p)
PY
done
# Full hierarchical 8x4 array LVS check (acim_column + acim_array)
python3 make_hierarchy.py . >/dev/null
rm -f out/acim_array.spice out/lvs_acim_array.out
xschem --rcfile xschemrc -x -q -n -s --tcl "set lvs_netlist 1" -o out acim_array.sch >/dev/null 2>&1 || true
"$NETGEN" -batch lvs "out/ref_array.spice acim_array" "out/acim_array.spice acim_array" "$SETUP" out/lvs_acim_array.out >/dev/null 2>&1 || true
if grep -q "Circuits match uniquely" out/lvs_acim_array.out; then
    echo "LVS acim_array (full 8x4 hierarchy): match"
else
    echo "LVS acim_array: FAIL"
    tail -n 30 out/lvs_acim_array.out
    exit 1
fi
