"""Benchmark 1A: Clocked dynamic comparator (`compare`) using gdsfactory 9.x + sky130 1.0.0.

Features:
- Exact mirror symmetry about X = 0 across all 15 MOSFETs and 2 MIM capacitors
- ABBA common-centroid LVT differential input pair (Xis, Xir: W=6, L=0.35 -> 2x2 fingers each)
- LVT tail switch (Xtail: W=2, L=0.35 -> 2 fingers)
- Symmetric cross-coupled latch (Xnl/Xnr, Xpl/Xpr) and 4 precharge PMOS (Xrl/Xrr/Xrml/Xrmr)
- Matched output inverter (Xbuffer) and dummy load inverter (Xdummy) with L=0.25 low-leakage devices
- Matched 2x2 um M3-M4 MIM regeneration-slowing loads on ol / oright over a grounded M3 shield
SPDX-License-Identifier: Apache-2.0
"""
from __future__ import annotations

import sys
from pathlib import Path
import gdsfactory as gf
from sky130.layers import LAYER

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gf_common import (
    snap, rect, wire,
    via_m1_m2, via_m2_m3, via_m3_m4, via_m1_m3,
    add_pin, tap_bar, place_mos, add_mim_cap_on_m3,
)


def build_compare(name: str = "compare") -> gf.Component:
    c = gf.Component(name)

    x_rail_min, x_rail_max = -12.6, 12.6

    # 1. Bottom VN substrate tap + rail
    y_vn_bot = -7.6
    tap_bar(c, x_rail_min, x_rail_max, y_vn_bot, kind="ptap", rail_w=0.50)

    # 2. Xtail (nfet_01v8_lvt, W=1.0 x 2 = 2.0, L=0.35) at (0, -5.4)
    y_tail_dev = -5.4
    mtail = place_mos(c, "sky130_fd_pr__nfet_01v8_lvt", w=1.0, l=0.35, nf=2, cx=0.0, cy=y_tail_dev)
    # mtail S (center at X=0, Y=y_tail_dev - 0.35) drops on met2 straight down to VN rail
    via_m1_m2(c, 0.0, y_tail_dev - 0.35)
    wire(c, LAYER.met2drawing, 0.0, y_tail_dev - 0.35, 0.0, y_vn_bot, 0.24)
    via_m1_m2(c, 0.0, y_vn_bot)

    # 3. ABBA common-centroid differential pair at Y = 0.0
    # Each unit is nfet_01v8_lvt(W=1.5, L=0.35, nf=2 -> W=3.0), so A1+A2 = W=6.0 (Xis), B1+B2 = W=6.0 (Xir)
    y_in = 0.0
    xs_abba = [-5.4, -1.8, 1.8, 5.4]
    a1 = place_mos(c, "sky130_fd_pr__nfet_01v8_lvt", w=1.5, l=0.35, nf=2, cx=xs_abba[0], cy=y_in)
    b1 = place_mos(c, "sky130_fd_pr__nfet_01v8_lvt", w=1.5, l=0.35, nf=2, cx=xs_abba[1], cy=y_in)
    b2 = place_mos(c, "sky130_fd_pr__nfet_01v8_lvt", w=1.5, l=0.35, nf=2, cx=xs_abba[2], cy=y_in, mirror_x=True)
    a2 = place_mos(c, "sky130_fd_pr__nfet_01v8_lvt", w=1.5, l=0.35, nf=2, cx=xs_abba[3], cy=y_in, mirror_x=True)

    # Tail bus (met2 horizontal at Y = -3.75): connect all 4 ABBA center S fingers straight down on met2 to mtail D
    y_tail = -3.75
    for u in (a1, b1, b2, a2):
        sx = u["S_xs"][0]
        via_m1_m2(c, sx, y_in - 0.35)
        wire(c, LAYER.met2drawing, sx, y_in - 0.35, sx, y_tail, 0.24)
    wire(c, LAYER.met2drawing, xs_abba[0], y_tail, xs_abba[3], y_tail, 0.28)
    wire(c, LAYER.met2drawing, 0.0, y_tail, 0.0, mtail["D"][1], 0.28)

    # ABBA gates on met3 horizontal buses (1.0 um pitch: y_sig = -1.80, y_ref = -2.80)
    # Offset gate tap +-0.58 from cx on met1 (clear of center S met2 vertical at cx by 0.24+ um!)
    y_sig = -1.80
    y_ref = -2.80
    for u, dx_g, y_bus in ((a1, -0.58, y_sig), (a2, +0.58, y_sig), (b1, -0.58, y_ref), (b2, +0.58, y_ref)):
        gx0, gy0 = u["G_bot"]
        gx = snap(gx0 + dx_g)
        wire(c, LAYER.met1drawing, gx0, gy0, gx, gy0, 0.22)
        wire(c, LAYER.met1drawing, gx, gy0, gx, y_bus, 0.22)
        via_m1_m3(c, gx, y_bus)
    # Symmetric equal-length sig/ref M3 buses [-5.98, +5.98] for matched input capacitance
    wire(c, LAYER.met3drawing, xs_abba[0] - 0.58, y_sig, xs_abba[3] + 0.58, y_sig, 0.34)
    wire(c, LAYER.met3drawing, xs_abba[0] - 0.58, y_ref, xs_abba[3] + 0.58, y_ref, 0.34)

    # ABBA drains on symmetric equal-length met3 buses [-10.42, +10.42] (eliminates ml/mr C mismatch!)
    y_ml = 2.00
    y_mr = 3.00
    for u, y_bus in ((a1, y_ml), (a2, y_ml), (b1, y_mr), (b2, y_mr)):
        dx, dy = u["D"]
        wire(c, LAYER.met2drawing, dx, dy, dx, y_bus, 0.24)
        via_m2_m3(c, dx, y_bus)
    wire(c, LAYER.met3drawing, -10.42, y_ml, +10.42, y_ml, 0.50)
    wire(c, LAYER.met3drawing, -10.42, y_mr, +10.42, y_mr, 0.50)

    # 4. Row 2 (Y = +5.20): Cross-coupled NMOS latch (Xnl, Xnr) + low-leakage L=0.25 buffer/dummy NMOS (Xbuf_n, Xdmy_n)
    y_n2 = 5.20
    mnl = place_mos(c, "sky130_fd_pr__nfet_01v8", w=1.0, l=0.15, nf=1, cx=-2.8, cy=y_n2)
    mnr = place_mos(c, "sky130_fd_pr__nfet_01v8", w=1.0, l=0.15, nf=1, cx=+2.8, cy=y_n2, mirror_x=True)
    mbn = place_mos(c, "sky130_fd_pr__nfet_01v8", w=1.0, l=0.25, nf=1, cx=-7.8, cy=y_n2)
    mdn = place_mos(c, "sky130_fd_pr__nfet_01v8", w=1.0, l=0.25, nf=1, cx=+7.8, cy=y_n2, mirror_x=True)

    # Middle P-tap VN bar at Y = +7.00 (met1 rail)
    y_vn_mid = 7.00
    tap_bar(c, x_rail_min, x_rail_max, y_vn_mid, kind="ptap", rail_w=0.46)
    # Connect mbn["S"] and mdn["S"] to y_vn_mid stepping outward on met1 (clear of G_top pads!)
    for m, x_step in ((mbn, -6.50), (mdn, +6.50)):
        sx, sy = m["S"]
        wire(c, LAYER.met1drawing, sx, sy, x_step, sy, 0.22)
        wire(c, LAYER.met1drawing, x_step, sy, x_step, y_vn_mid, 0.22)

    # Left & right vertical VN met2 straps tying y_vn_bot to y_vn_mid (at X = +-12.2)
    for x_str in (-12.2, 12.2):
        via_m1_m2(c, x_str, y_vn_bot)
        via_m1_m2(c, x_str, y_vn_mid)
        wire(c, LAYER.met2drawing, x_str, y_vn_bot, x_str, y_vn_mid, 0.36)

    # Connect mnl["S"] -> ml bus (y_ml=2.00) and mnr["S"] -> mr bus (y_mr=3.00)
    # Stagger S via at Y = y_n2 - 0.30 (4.90) so it has >0.5 um diagonal clearance from D via at Y = y_n2 + 0.30 (5.50)
    for m, y_bus in ((mnl, y_ml), (mnr, y_mr)):
        sx = m["S"][0]
        via_m1_m2(c, sx, y_n2 - 0.30)
        wire(c, LAYER.met2drawing, sx, y_n2 - 0.30, sx, y_bus, 0.24)
        via_m2_m3(c, sx, y_bus)

    # 5. Row 3 (Y = +11.20): PMOS latch, precharge, and L=0.25 buffer/dummy in ONE continuous N-well
    y_p = 11.20
    mpl = place_mos(c, "sky130_fd_pr__pfet_01v8", w=1.0, l=0.30, nf=1, cx=-2.8, cy=y_p)
    mpr = place_mos(c, "sky130_fd_pr__pfet_01v8", w=1.0, l=0.30, nf=1, cx=+2.8, cy=y_p, mirror_x=True)
    mrl = place_mos(c, "sky130_fd_pr__pfet_01v8", w=1.0, l=0.15, nf=1, cx=-5.4, cy=y_p)
    mrr = place_mos(c, "sky130_fd_pr__pfet_01v8", w=1.0, l=0.15, nf=1, cx=+5.4, cy=y_p, mirror_x=True)
    mbp = place_mos(c, "sky130_fd_pr__pfet_01v8", w=2.0, l=0.25, nf=1, cx=-7.8, cy=y_p)
    mdp = place_mos(c, "sky130_fd_pr__pfet_01v8", w=2.0, l=0.25, nf=1, cx=+7.8, cy=y_p, mirror_x=True)
    mrml = place_mos(c, "sky130_fd_pr__pfet_01v8", w=1.0, l=0.15, nf=1, cx=-10.2, cy=y_p)
    mrmr = place_mos(c, "sky130_fd_pr__pfet_01v8", w=1.0, l=0.15, nf=1, cx=+10.2, cy=y_p, mirror_x=True)

    # Continuous N-well enclosing all PMOS + top N-tap VP rail at Y = +14.20
    y_vp = 14.20
    rect(c, LAYER.nwelldrawing, x_rail_min - 0.18, y_p - 1.65, x_rail_max + 0.18, y_vp + 0.50)
    tap_bar(c, x_rail_min, x_rail_max, y_vp, kind="ntap", rail_w=0.50, add_nwell=False)

    # Connect ALL PMOS sources UP to VP on met1, stepping outward by 0.72 um from cx to clear every G_top & S met1 pad!
    for m, sgn in (
        (mpl, +1), (mpr, -1), (mrl, +1), (mrr, -1),
        (mbp, +1), (mdp, -1), (mrml, +1), (mrmr, -1),
    ):
        sx, sy = m["S"]
        x_up = snap(m["G_top"][0] + sgn * 0.74)
        wire(c, LAYER.met1drawing, sx, sy, x_up, sy, 0.22)
        wire(c, LAYER.met1drawing, x_up, sy, x_up, y_vp, 0.22)

    # 6. `ol` (met3 at Y = 7.75) and `oright` (met3 at Y = 8.75) — 1.00 um pitch, zero crossings!
    y_ol = 7.75
    y_or = 8.75
    for mn, mp, mr, x_trk, y_bus in (
        (mnl, mpl, mrl, -3.095, y_ol),
        (mnr, mpr, mrr, +3.095, y_or),
    ):
        # mn["D"] staggered at y_n2 + 0.30 (5.50), mp["D"] at y_p - 0.20 (11.00)
        via_m1_m2(c, mn["D"][0], y_n2 + 0.30)
        wire(c, LAYER.met2drawing, mn["D"][0], y_n2 + 0.30, x_trk, y_n2 + 0.30, 0.22)
        via_m1_m2(c, mp["D"][0], y_p - 0.20)
        wire(c, LAYER.met2drawing, mp["D"][0], y_p - 0.20, x_trk, y_p - 0.20, 0.22)
        wire(c, LAYER.met2drawing, x_trk, y_n2 + 0.30, x_trk, y_p - 0.20, 0.24)
        # Precharge drain mrl/mrr["D"] down to y_bus on met2
        via_m1_m2(c, mr["D"][0], y_p - 0.20)
        wire(c, LAYER.met2drawing, mr["D"][0], y_p - 0.20, mr["D"][0], y_bus, 0.22)

    # Vertical met2 gate trunks for cross-coupled latch and buffer/dummy inverters
    # Choose x_g well clear of all D/S vertical met2 tracks (>= 0.8 um spacing!)
    for mn_g, mp_g, x_g in (
        (mnl, mpl, -1.55),   # left latch gates -> oright
        (mnr, mpr, +1.55),   # right latch gates -> ol
        (mbn, mbp, -7.10),   # buffer inverter gates -> ol
        (mdn, mdp, +7.10),   # dummy inverter gates -> oright
    ):
        gx_n, gy_n = mn_g["G_top"]
        wire(c, LAYER.met1drawing, gx_n, gy_n, x_g, gy_n, 0.22)
        via_m1_m2(c, x_g, gy_n)
        gx_p, gy_p = mp_g["G_bot"]
        wire(c, LAYER.met1drawing, gx_p, gy_p, x_g, gy_p, 0.22)
        via_m1_m2(c, x_g, gy_p)
        wire(c, LAYER.met2drawing, x_g, gy_n, x_g, gy_p, 0.22)

    # Tap `ol` (met3 at Y = 7.75) and `oright` (met3 at Y = 8.75) with identical symmetric [-7.10, +7.10] span!
    for x_t in (-7.10, mrl["D"][0], -3.095, +1.55):
        via_m2_m3(c, x_t, y_ol)
    wire(c, LAYER.met3drawing, -7.10, y_ol, +7.10, y_ol, 0.34)
    for x_t in (-1.55, +3.095, mrr["D"][0], +7.10):
        via_m2_m3(c, x_t, y_or)
    wire(c, LAYER.met3drawing, -7.10, y_or, +7.10, y_or, 0.34)

    # 7. Connect precharge drains mrml["D"] -> ml (Y = 2.00) and mrmr["D"] -> mr (Y = 3.00) on outer met2 channels
    for mr_m, y_bus, x_end in ((mrml, y_ml, xs_abba[0]), (mrmr, y_mr, xs_abba[2])):
        dx = mr_m["D"][0]
        via_m1_m2(c, dx, y_p - 0.20)
        wire(c, LAYER.met2drawing, dx, y_p - 0.20, dx, y_bus, 0.24)
        via_m2_m3(c, dx, y_bus)
        wire(c, LAYER.met3drawing, dx, y_bus, x_end, y_bus, 0.50)

    # 8. Connect buffer output `decision` (mbn["D"] to mbp["D"]) and dummy output `dummy` (mdn["D"] to mdp["D"])
    # Both at X = +-8.07 on met2 (0.97 um clear of gate vertical at +-7.10!)
    for mn_o, mp_o in ((mbn, mbp), (mdn, mdp)):
        dx = mn_o["D"][0]
        via_m1_m2(c, dx, y_n2)
        via_m1_m2(c, dx, y_p)
        wire(c, LAYER.met2drawing, dx, y_n2, dx, y_p, 0.24)

    # 9. Connect `ev` clock: mtail["G_bot"], mrl["G_top"], mrr["G_top"], mrml["G_top"], mrmr["G_top"]
    # Horizontal `ev` bus on met2 at Y = 12.90 (between precharge G_top at 12.02 and VP at 14.20)
    y_ev_top = 12.90
    for mp_ev in (mrl, mrr, mrml, mrmr):
        gx, gy = mp_ev["G_top"]
        via_m1_m2(c, gx, gy)
        wire(c, LAYER.met2drawing, gx, gy, gx, y_ev_top, 0.22)
    wire(c, LAYER.met2drawing, mrml["G_top"][0], y_ev_top, mrmr["G_top"][0], y_ev_top, 0.26)
    # Route `ev` down along X = -11.30 on met3 (clear of mrml["D"] via2 pad at -10.67 by 0.46 um!) to mtail["G_bot"]
    x_ev = -11.30
    via_m2_m3(c, mrml["G_top"][0], y_ev_top)
    wire(c, LAYER.met3drawing, mrml["G_top"][0], y_ev_top, x_ev, y_ev_top, 0.34)
    y_tail_g = mtail["G_bot"][1]
    wire(c, LAYER.met3drawing, x_ev, y_ev_top, x_ev, y_tail_g, 0.34)
    via_m1_m3(c, x_ev, y_tail_g)
    wire(c, LAYER.met1drawing, x_ev, y_tail_g, mtail["G_bot"][0], y_tail_g, 0.22)

    # 10. Matched 2x2 um MIM capacitors `Xolcap` (-3.10, +16.80) and `Xorcap` (+3.10, +16.80) on shared grounded M3 plate!
    y_mim = 16.80
    rect(c, LAYER.met3drawing, -5.00, y_mim - 1.35, 5.00, y_mim + 1.35)
    add_mim_cap_on_m3(c, -3.10, y_mim, w=2.0, l=2.0, draw_m3=False)
    add_mim_cap_on_m3(c, +3.10, y_mim, w=2.0, l=2.0, draw_m3=False)
    # Connect shared M3 bottom plate to VN straps at both sides (X = +-12.2) symmetrically!
    for x_str, x_m3 in ((-12.2, -4.70), (+12.2, +4.70)):
        wire(c, LAYER.met2drawing, x_str, y_vn_mid, x_str, y_mim, 0.36)
        wire(c, LAYER.met2drawing, x_str, y_mim, x_m3, y_mim, 0.36)
        via_m2_m3(c, x_m3, y_mim)
    # Connect `ol` (met3 at (-3.095, y_ol)) -> cap_l top (met4) and `oright` (met3 at (+3.095, y_or)) -> cap_r top (met4)
    via_m3_m4(c, -3.095, y_ol)
    wire(c, LAYER.met4drawing, -3.095, y_ol, -3.10, y_ol, 0.36)
    wire(c, LAYER.met4drawing, -3.10, y_ol, -3.10, y_mim, 0.36)
    via_m3_m4(c, +3.095, y_or)
    wire(c, LAYER.met4drawing, +3.095, y_or, +3.10, y_or, 0.36)
    wire(c, LAYER.met4drawing, +3.10, y_or, +3.10, y_mim, 0.36)

    # 11. Top-level LVS pins: sig, ref, ev, decision, vp, vn
    add_pin(c, "sig", xs_abba[0] - 0.58, y_sig, metal="met3", size=0.34)
    add_pin(c, "ref", xs_abba[2] + 0.58, y_ref, metal="met3", size=0.34)
    add_pin(c, "ev", x_ev, y_ev_top, metal="met3", size=0.34)
    add_pin(c, "decision", mbn["D"][0], y_vn_mid, metal="met2", size=0.30)
    add_pin(c, "vp", 0.0, y_vp, metal="met1", size=0.40)
    add_pin(c, "vn", 0.0, y_vn_bot, metal="met1", size=0.40)

    return c


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("build/bench/gf/compare.gds")
    out.parent.mkdir(parents=True, exist_ok=True)
    comp = build_compare("compare")
    comp.write_gds(out)
    bb = comp.dbbox()
    print(f"gdsfactory compare: {bb.width():.2f} x {bb.height():.2f} um = {bb.width()*bb.height():.1f} um^2 -> {out}")
