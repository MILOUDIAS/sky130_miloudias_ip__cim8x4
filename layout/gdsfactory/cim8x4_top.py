"""Full mixed-signal top-level macro `sky130_miloudias_ip__cim8x4` (230.0 x 239.1 um <= 240 x 240 um ceiling).

Integrates:
  - `acim_array` (204.0 x 191.5 um, gdsfactory 9.x custom analog 8x4 CIM array, 0/0 DRC, LVS MATCH)
    at (0.0, 0.0) spanning X in [-102.0, +102.0], Y in [-45.1, +146.4]
  - `acim_ctrl`  (230.0 x 43.0 um, LibreLane hardened digital controller, 0/0 DRC, 0 LVS, +295 ns setup)
    at (-118.0, +151.0) spanning X in [-118.0, +112.0], Y in [+151.0, +194.0]

All 72 internal mixed-signal nets + VDD/VSS power rails are routed deterministically with zero digital
routing over any active MIM capacitor:
  - Left channel (X in [-116.8, -102.9], met2): 30 array controls (x0..7, wr0..7, coarse0..6, fine0..3, sam, shr, ev)
  - Bottom/Right channel (Y in [-43.6, -34.2] met3 -> X in [+103.5, +109.5] met2): y0..3, vsel, vg
  - Top channel (Y in [136.5, 145.5] under Row-17 grounded dummy shield + [146.5, 150.4] open gap):
    greedy interval-packed horizontal met1 + met3 tracks joining all 72 nets to `acim_ctrl` South pins
  - Power: `acim_ctrl` VPWR#1 (-95.70) -> met4 left strap (-117.40) -> met3 into `acim_array` vp (-31.80 & -8.00);
    `acim_ctrl` VGND#1 (-92.40) -> met4 straight down onto `acim_array` solid met3 vn shield (Y = +145.80).

SPDX-License-Identifier: Apache-2.0
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
import gdsfactory as gf
from sky130.layers import LAYER

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gf_common import (
    snap, rect, wire,
    via_m1_m2, via_m2_m3, via_m3_m4, via_m1_m3,
    add_pin,
)
from acim_array import build_acim_array, emit_ref_array_spice, COL_XS
from acim_column import X_D, X_QS

ROOT = Path(__file__).resolve().parents[2]
CTRL_RUN = ROOT / "librelane/acim_ctrl/runs/run1/final"
CTRL_GDS = CTRL_RUN / "gds/acim_ctrl.gds"
CTRL_LEF = CTRL_RUN / "lef/acim_ctrl.lef"
CTRL_SPICE = CTRL_RUN / "spice/acim_ctrl.spice"

X0_CTRL = -118.00
Y0_CTRL = +151.00


def parse_ctrl_lef(lef_path: Path) -> tuple[dict[str, tuple[float, float]], dict[str, tuple[float, float]]]:
    """Return (south_pins, north_pins) mapping pin_name -> (x_top, y_top) in top-level coordinates."""
    txt = lef_path.read_text()
    pins = re.findall(r"PIN\s+(\S+)(.*?)END\s+\1", txt, re.S)
    south, north = {}, {}
    for nm, body in pins:
        if nm in ("VPWR", "VGND"):
            continue
        m = re.search(r"RECT\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)", body)
        if not m:
            continue
        x0, y0, x1, y1 = map(float, m.groups())
        cx = snap(X0_CTRL + (x0 + x1) / 2.0)
        cy = snap(Y0_CTRL + (y0 + y1) / 2.0)
        if (y0 + y1) / 2.0 < 20.0:
            south[nm] = (cx, cy)
        else:
            north[nm] = (cx, cy)
    return south, north


def build_cim8x4_top(name: str = "sky130_miloudias_ip__cim8x4") -> tuple[gf.Component, dict]:
    c = gf.Component(name)

    # 1. Place `acim_array` hierarchically at (0, 0)
    arr_comp, arr_meta = build_acim_array("acim_array", add_pins=True)
    c.add_ref(arr_comp)
    arr_pins = arr_meta["pin_locs"]

    # 2. Place LibreLane hardened `acim_ctrl` hierarchically at (X0_CTRL, Y0_CTRL)
    ctrl_comp = gf.import_gds(CTRL_GDS)
    ctrl_ref = c.add_ref(ctrl_comp)
    ctrl_ref.dmove((X0_CTRL, Y0_CTRL))

    south_pins, north_pins = parse_ctrl_lef(CTRL_LEF)
    assert len(south_pins) == 72 and len(north_pins) == 32, (len(south_pins), len(north_pins))

    # 3. Left routing channel (30 signals: x0..7, wr0..7, coarse0..6, fine0..3, sam, shr, ev)
    #    Vertical met2 tracks in X in [-116.30, -103.25] (pitch 0.45 um: 29*0.45 = 13.05 um -> clear of -117.40 VDD M4!)
    left_map = (
        [(f"x_o[{i}]", f"x{i}") for i in range(8)]
        + [(f"wr_o[{i}]", f"wr{i}") for i in range(8)]
        + [(f"coarse_o[{i}]", f"coarse{i}") for i in range(7)]
        + [(f"fine_o[{i}]", f"fine{i}") for i in range(4)]
        + [("sample_o", "sam"), ("share_o", "shr"), ("compare_o", "ev")]
    )
    # Assign `ev` to rightmost track (-103.25) so its met3 horizontal exit never crosses any other left track!
    left_non_ev = [p for p in left_map if p[1] != "ev"]
    # Sort non-ev tracks left-to-right by their target acim_ctrl X (minimizes crossings)
    left_non_ev.sort(key=lambda p: south_pins[p[0]][0])
    left_order = left_non_ev + [("compare_o", "ev")]

    # Compute exact vertical entry X and top-channel entry Y for all 72 nets
    entry_x: dict[str, float] = {}   # ctrl_pin_name -> X entering top channel (on met2)
    entry_y0: dict[str, float] = {}  # ctrl_pin_name -> starting Y of vertical met2 wire
    is_q_net: set[str] = set()

    for idx, (cnm, anm) in enumerate(left_order):
        # 29 non-ev tracks at -116.50 .. -103.90 (0.45 um pitch), ev at -103.00 (0.90 um clear for via_m2_m3!)
        x_trk = -103.00 if anm == "ev" else snap(-116.50 + idx * 0.45)
        ax, ay, ametal = arr_pins[anm]
        if anm == "ev":
            # ev exits acim_array at (-95.50, -9.30) on met3 -> extend left on met3 to x_trk, drop via_m2_m3!
            wire(c, LAYER.met3drawing, x_trk, ay, ax, ay, 0.34)
            via_m2_m3(c, x_trk, ay)
        else:
            # All 29 other left pins exit at X = -101.40 on met1 -> extend left on met1 to x_trk, via_m1_m2!
            wire(c, LAYER.met1drawing, x_trk, ay, ax, ay, 0.18)
            via_m1_m2(c, x_trk, ay)
        entry_x[cnm] = x_trk
        entry_y0[cnm] = ay

    # 4. Bottom & Right routing channel (6 signals: y0..3, vsel, vg)
    #    y0..3: met4 down from -30.50 to Y=-34.20..-36.60 -> via_m3_m4 -> met3 right to X=+103.6..+107.2 -> via_m2_m3 -> met2 UP
    #    vsel (-35.20, -43.625) & vg (+28.80, -42.80): met2 tap inside ls_hv -> via_m2_m3 -> met3 right to X=+108.4, +109.6 -> met2 UP
    right_specs = [
        ("cmp_i[0]", "y0",   -34.20, +103.60),
        ("cmp_i[1]", "y1",   -35.00, +104.80),
        ("cmp_i[2]", "y2",   -35.80, +106.00),
        ("cmp_i[3]", "y3",   -36.60, +107.20),
        ("vsel_o",   "vsel", -43.625, +108.40),
        ("vgate_o",  "vg",   -42.80, +109.60),
    ]
    for cnm, anm, y_bus, x_trk in right_specs:
        ax, ay, ametal = arr_pins[anm]
        if anm.startswith("y"):
            wire(c, LAYER.met4drawing, ax, ay, ax, y_bus, 0.36)
            via_m3_m4(c, ax, y_bus)
            wire(c, LAYER.met3drawing, ax, y_bus, x_trk, y_bus, 0.34)
            via_m2_m3(c, x_trk, y_bus)
        else:
            # Tap existing met2 on ls_hv `a` net (runs from y_lsv+2.55=-41.95 down to y_lsv+0.875=-43.625 at ax!)
            via_m2_m3(c, ax, y_bus)
            wire(c, LAYER.met3drawing, ax, y_bus, x_trk, y_bus, 0.34)
            via_m2_m3(c, x_trk, y_bus)
        entry_x[cnm] = x_trk
        entry_y0[cnm] = y_bus

    # 5. Middle 36 column signals (`d0..3`, `q0..31`) exiting top of `acim_array` on met2 up to Y = 145.90
    array_m2_spines: list[float] = []
    for col, xc in enumerate(COL_XS):
        dx_d = snap(xc + X_D)
        array_m2_spines.append(dx_d)
        cnm_d = f"data_o[{col}]"
        entry_x[cnm_d] = dx_d
        entry_y0[cnm_d] = arr_pins[f"d{col}"][1]
        for row in range(8):
            qx = snap(xc + X_QS[row])
            array_m2_spines.append(qx)
            cnm_q = f"stored_i[{row * 4 + col}]"
            entry_x[cnm_q] = qx
            entry_y0[cnm_q] = arr_pins[f"q{row * 4 + col}"][1]
            is_q_net.add(cnm_q)

    # 6. Top routing channel (greedy interval packing onto two DRC-clean track pools!)
    #    - Lower pool (19 met1 tracks, Y = 136.50 .. 145.50, pitch 0.50 um, under Row-17 grounded met3 shield):
    #      ONLY accepts nets whose `acim_ctrl` pin `cx` is >= 0.45 um clear of ALL `acim_array` met2 spines!
    #    - Upper pool (Y = 146.60 .. 150.10, 100% open gap between acim_array top 146.40 and acim_ctrl bot 151.00):
    #      * 8 met1 tracks: 146.60, 147.10, 147.60, 148.10, 148.60, 149.10, 149.60, 150.10 (pitch 0.50 um)
    #      * 4 met3 tracks: 147.15, 148.00, 148.85, 149.70 (pitch 0.85 um -> 0.35 > 0.30 m3.2 via-to-via,
    #        and 147.15 - 0.25 - 146.40 = 0.50 > 0.40 m3.3cd above solid met3 vn shield!)
    lower_tracks = [("met1", snap(136.50 + 0.50 * i)) for i in range(19)]
    upper_m1_tracks = [("met1", snap(146.60 + 0.50 * i)) for i in range(8)]
    upper_m3_tracks = [("met3", snap(147.15 + 0.85 * i)) for i in range(4)]

    def cx_clears_spines(cx: float) -> bool:
        return all(abs(cx - sx) >= 0.45 for sx in array_m2_spines)

    # Direct met2-only L-jog for any column net whose source `ax` and target `cx` are < 0.50 um apart
    # (avoids two adjacent via_m1_m2 pads creating an m1.2/m2.2 notch!)
    direct_m2: set[str] = set()
    must_upper = []
    can_lower_col = []
    can_lower_other = []
    for cnm in south_pins:
        ax = entry_x[cnm]
        cx = south_pins[cnm][0]
        if (cnm in is_q_net or cnm.startswith("data_o")) and abs(cx - ax) < 0.50:
            direct_m2.add(cnm)
            continue
        rec = (min(ax, cx), max(ax, cx), cnm)
        if not cx_clears_spines(cx):
            must_upper.append(rec)
        elif cnm in is_q_net or cnm.startswith("data_o"):
            can_lower_col.append(rec)
        else:
            can_lower_other.append(rec)

    lower_occ: list[list[tuple[float, float]]] = [[] for _ in lower_tracks]
    upper_m1_occ: list[list[tuple[float, float]]] = [[] for _ in upper_m1_tracks]
    upper_m3_occ: list[list[tuple[float, float]]] = [[] for _ in upper_m3_tracks]
    placed_vias: list[tuple[float, float, float]] = []  # (x, y, m2_half_pad)

    def vias_clear(pts: list[tuple[float, float, float]]) -> bool:
        for x, y, hp in pts:
            for px, py, php in placed_vias:
                if abs(x - px) < (hp + php + 0.16) and abs(y - py) < (hp + php + 0.16):
                    return False
        return True

    def try_pack(tracks, occ, x0, x1, ax, cx, gap=0.60, hp=0.17):
        for i, (lyr, yt) in enumerate(tracks):
            if all(x1 + gap <= a or x0 >= b + gap for a, b in occ[i]):
                vpts = [(ax, yt, hp), (cx, yt, hp)]
                if not vias_clear(vpts):
                    continue
                occ[i].append((x0, x1))
                placed_vias.extend(vpts)
                return (lyr, yt)
        return None

    assigned: dict[str, tuple[str, float]] = {}

    # 1) Pack ALL column nets that can live in lower_tracks FIRST so their met2 spines never enter the upper gap!
    for x0, x1, cnm in sorted(can_lower_col):
        ax, cx = entry_x[cnm], south_pins[cnm][0]
        res = try_pack(lower_tracks, lower_occ, x0, x1, ax, cx, gap=0.60, hp=0.17)
        if res is None:
            res = try_pack(upper_m1_tracks, upper_m1_occ, x0, x1, ax, cx, gap=0.60, hp=0.17)
        assert res is not None, f"Failed to pack col net {cnm} [{x0}, {x1}]"
        assigned[cnm] = res

    # 2) Pack must_upper nets (whose `cx` overlaps an array spine) into upper_m3 (non-Q) / upper_m1
    for x0, x1, cnm in sorted(must_upper):
        ax, cx = entry_x[cnm], south_pins[cnm][0]
        res = None
        if cnm not in is_q_net:
            res = try_pack(upper_m3_tracks, upper_m3_occ, x0, x1, ax, cx, gap=0.90, hp=0.19)
        if res is None:
            res = try_pack(upper_m1_tracks, upper_m1_occ, x0, x1, ax, cx, gap=0.60, hp=0.17)
        assert res is not None, f"Failed to pack must_upper net {cnm} [{x0}, {x1}]"
        assigned[cnm] = res

    # 3) Pack remaining left/right nets: lower_tracks first, then upper_m3, then upper_m1
    for x0, x1, cnm in sorted(can_lower_other):
        ax, cx = entry_x[cnm], south_pins[cnm][0]
        res = try_pack(lower_tracks, lower_occ, x0, x1, ax, cx, gap=0.60, hp=0.17)
        if res is None:
            res = try_pack(upper_m3_tracks, upper_m3_occ, x0, x1, ax, cx, gap=0.90, hp=0.19)
        if res is None:
            res = try_pack(upper_m1_tracks, upper_m1_occ, x0, x1, ax, cx, gap=0.60, hp=0.17)
        assert res is not None, f"Failed to pack other net {cnm} [{x0}, {x1}]"
        assigned[cnm] = res

    # Realize all 72 top-channel routes!
    for cnm, (cx, cy_ctrl) in south_pins.items():
        ax = entry_x[cnm]
        ay0 = entry_y0[cnm]
        if cnm in direct_m2:
            # Pure met2 L-jog right above acim_array top (Y = 146.30, clear of all other spines!)
            y_jog = 146.30
            wire(c, LAYER.met2drawing, ax, ay0, ax, y_jog, 0.20)
            wire(c, LAYER.met2drawing, ax, y_jog, cx, y_jog, 0.20)
            wire(c, LAYER.met2drawing, cx, y_jog, cx, cy_ctrl, 0.20)
            continue

        h_lyr, yt = assigned[cnm]
        if yt > ay0:
            wire(c, LAYER.met2drawing, ax, ay0, ax, yt, 0.20)
        elif abs(ay0 - yt) > 1e-4 and cnm not in is_q_net and not cnm.startswith("data_o"):
            wire(c, LAYER.met2drawing, ax, ay0, ax, yt, 0.20)

        if h_lyr == "met1":
            via_m1_m2(c, ax, yt)
            wire(c, LAYER.met1drawing, ax, yt, cx, yt, 0.18)
            via_m1_m2(c, cx, yt)
        else:
            via_m2_m3(c, ax, yt)
            wire(c, LAYER.met3drawing, ax, yt, cx, yt, 0.34)
            via_m2_m3(c, cx, yt)

        wire(c, LAYER.met2drawing, cx, yt, cx, cy_ctrl, 0.20)

    # 7. Power distribution tying `acim_ctrl` VPWR/VGND solidly to `acim_array` vp/vn!
    #    - VGND#1: x_local = 25.60 -> top X = -92.40 (strictly left of acim_ctrl met4 OBS >= 26.975!)
    #      Use exact rect [145.30, Y0_CTRL+2.60] so bottom edge is 0.60 um > 0.40 m4.5ab clear of Row-17 dummy M4 (144.70)!
    x_vgnd1 = snap(X0_CTRL + 25.60)  # -92.40
    rect(c, LAYER.met4drawing, x_vgnd1 - 0.80, 145.30, x_vgnd1 + 0.80, snap(Y0_CTRL + 2.60))
    via_m3_m4(c, x_vgnd1, 145.80, nx=3, ny=2)

    #    - VPWR#1: x_local = 22.30 -> top X = -95.70 (1.70 um left of VGND#1!)
    #      Drop DOWN on met4 to Y = 148.50 -> LEFT to X = -117.40 -> straight DOWN on met4 to Y = -31.80
    #      -> via_m3_m4 -> RIGHT on met3 at Y = -31.80 directly into acim_array `vp` bus at (-35.20, -31.80)!
    #      Also dual-feed into acim_array left VP rail at (-101.70, -8.00) via met3!
    x_vpwr1 = snap(X0_CTRL + 22.30)  # -95.70
    x_vdd_l = -117.40
    wire(c, LAYER.met4drawing, x_vpwr1, 148.50, x_vpwr1, snap(Y0_CTRL + 2.60), 1.60)
    wire(c, LAYER.met4drawing, x_vdd_l, 148.50, x_vpwr1, 148.50, 1.20)
    wire(c, LAYER.met4drawing, x_vdd_l, -31.80, x_vdd_l, 148.50, 1.20)
    via_m3_m4(c, x_vdd_l, -31.80, nx=2, ny=2)
    wire(c, LAYER.met3drawing, x_vdd_l, -31.80, -35.20, -31.80, 0.50)
    via_m3_m4(c, x_vdd_l, -8.00, nx=2, ny=1)
    wire(c, LAYER.met3drawing, x_vdd_l, -8.00, -101.70, -8.00, 0.44)
    via_m1_m3(c, -101.70, -8.00)

    # 8. Expose all 36 external top-level pins on `sky130_miloudias_ip__cim8x4`!
    for nm, (px, py) in north_pins.items():
        add_pin(c, nm, px, py, metal="met2", size=0.28)
    # Supplies & external analog test pin
    add_pin(c, "vdd", x_vdd_l, 148.50, metal="met4", size=1.00)
    add_pin(c, "vss", x_vgnd1, 145.80, metal="met4", size=1.00)
    vx_x, vx_y, vx_m = arr_pins["vext"]
    add_pin(c, "vext", vx_x, vx_y, metal=vx_m, size=0.36)
    va_x, va_y, va_m = arr_pins["vpa"]
    add_pin(c, "vdda", va_x, va_y, metal=va_m, size=0.44)

    used_lower = sum(1 for o in lower_occ if o)
    used_um1 = sum(1 for o in upper_m1_occ if o)
    used_um3 = sum(1 for o in upper_m3_occ if o)
    return c, dict(used_lower=used_lower, used_um1=used_um1, used_um3=used_um3, north_pins=north_pins)


def emit_ref_top_spice(path: Path) -> None:
    """Emit complete mixed-signal reference SPICE for Netgen LVS of `sky130_miloudias_ip__cim8x4`."""
    arr_tmp = path.parent / "_tmp_arr_ref.spice"
    emit_ref_array_spice(arr_tmp)
    arr_sp = arr_tmp.read_text()
    arr_tmp.unlink()
    ctrl_sp = CTRL_SPICE.read_text()

    # Read exact port orders from acim_ctrl.spice and acim_array.spice
    m_ctrl = re.search(r"^\.subckt\s+acim_ctrl\s+((?:[^\n]*\n)(?:\+[^\n]*\n)*)", ctrl_sp, re.M | re.I)
    assert m_ctrl
    ctrl_ports = re.sub(r"\n\+", " ", m_ctrl.group(1)).split()

    m_arr = re.search(r"^\.subckt\s+acim_array\s+((?:[^\n]*\n)(?:\+[^\n]*\n)*)", arr_sp, re.M | re.I)
    assert m_arr
    arr_ports = re.sub(r"\n\+", " ", m_arr.group(1)).split()

    # Map acim_ctrl port -> internal/external net name
    ctrl_to_net = {
        "VPWR": "vdd", "VGND": "vss",
        "sample_o": "int_sam", "share_o": "int_shr", "compare_o": "int_ev",
        "vsel_o": "int_vsel", "vgate_o": "int_vg",
    }
    for i in range(8):
        ctrl_to_net[f"x_o[{i}]"] = f"int_x{i}"
        ctrl_to_net[f"wr_o[{i}]"] = f"int_wr{i}"
    for i in range(7):
        ctrl_to_net[f"coarse_o[{i}]"] = f"int_coarse{i}"
    for i in range(4):
        ctrl_to_net[f"fine_o[{i}]"] = f"int_fine{i}"
        ctrl_to_net[f"data_o[{i}]"] = f"int_d{i}"
        ctrl_to_net[f"cmp_i[{i}]"] = f"int_y{i}"
    for i in range(32):
        ctrl_to_net[f"stored_i[{i}]"] = f"int_q{i}"

    # Map acim_array port -> internal/external net name
    arr_to_net = {
        "vp": "vdd", "vn": "vss", "vpa": "vdda", "vext": "vext",
        "sam": "int_sam", "shr": "int_shr", "ev": "int_ev",
        "vsel": "int_vsel", "vg": "int_vg",
    }
    for i in range(8):
        arr_to_net[f"x{i}"] = f"int_x{i}"
        arr_to_net[f"wr{i}"] = f"int_wr{i}"
    for i in range(7):
        arr_to_net[f"coarse{i}"] = f"int_coarse{i}"
    for i in range(4):
        arr_to_net[f"fine{i}"] = f"int_fine{i}"
        arr_to_net[f"d{i}"] = f"int_d{i}"
        arr_to_net[f"y{i}"] = f"int_y{i}"
    for i in range(32):
        arr_to_net[f"q{i}"] = f"int_q{i}"

    top_ports = (
        ["vdd", "vss", "vdda", "vext", "clk_i", "reset_ni", "req_i", "ack_o", "err_o"]
        + [f"cmd_i[{i}]" for i in range(3)]
        + [f"frac_i[{i}]" for i in range(2)]
        + [f"d_i[{i}]" for i in range(8)]
        + [f"row_i[{i}]" for i in range(3)]
        + [f"t_i[{i}]" for i in range(3)]
        + [f"y_o[{i}]" for i in range(4)]
        + [f"rdo_o[{i}]" for i in range(4)]
    )
    ctrl_conns = [ctrl_to_net.get(p, p) for p in ctrl_ports]
    arr_conns = [arr_to_net[p] for p in arr_ports]

    top_sub = "\n".join([
        "* Full mixed-signal top-level macro reference netlist for Netgen LVS",
        '.include "/foss/pdks/sky130A/libs.ref/sky130_fd_sc_hd/spice/sky130_fd_sc_hd.spice"',
        "",
        arr_sp,
        "",
        ctrl_sp,
        "",
        f".subckt sky130_miloudias_ip__cim8x4 {' '.join(top_ports)}",
        f"Xctrl {' '.join(ctrl_conns)} acim_ctrl",
        f"Xarr {' '.join(arr_conns)} acim_array",
        ".ends sky130_miloudias_ip__cim8x4",
        "",
    ])
    path.write_text(top_sub)


if __name__ == "__main__":
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("build/layout/top")
    out_dir.mkdir(parents=True, exist_ok=True)
    comp, meta = build_cim8x4_top("sky130_miloudias_ip__cim8x4")
    gds = out_dir / "sky130_miloudias_ip__cim8x4.gds"
    comp.write_gds(gds)
    emit_ref_top_spice(out_dir / "ref_top.spice")
    bb = comp.dbbox()
    print(
        f"sky130_miloudias_ip__cim8x4: {bb.width():.2f} x {bb.height():.2f} um = {bb.width()*bb.height():.1f} um^2 "
        f"(bbox X=[{bb.left:.2f}, {bb.right:.2f}] Y=[{bb.bottom:.2f}, {bb.top:.2f}])"
    )
    print(f"  Top channel tracks used: lower_m1={meta['used_lower']}/19, upper_m1={meta['used_um1']}/8, upper_m3={meta['used_um3']}/4")
    print(f"  GDS -> {gds}")
