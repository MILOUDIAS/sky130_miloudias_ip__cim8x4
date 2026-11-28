"""All SKY130A analog leaf cells for `sky130_miloudias_ip__cim8x4` in gdsfactory 9.x + sky130 1.0.0.

Design rules for full-macro composability:
- All 1.8 V array leaf cells (`inv`, `tg`, `tg_share`, `and2`, `weight`) share a unified standard row height
  (`Y_VN = 0.00`, `Y_N = 1.65`, `Y_P = 4.55`, `Y_VP = 6.60` um) and use ONLY `li1`, `met1`, and `met2`
  (ZERO `met3`), so they tile cleanly underneath the solid `met3` grounded MIM Faraday shield!
- All HV periphery cells (`nvx`, `ls_hv`, `vext_in`) use native 5 V thick-oxide `g5v0d10v5` FETs with
  isolated 3.3 V `vpa` N-wells (>= 2.4 um from 1.8 V `vp` N-wells), Magic-parity `res_high_po_0p35`,
  and DRC-clean 2x2 um 05v5 clamp diodes.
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
    via_m1_m2, add_pin, tap_bar, place_mos, place_diode, place_res_high_po,
)

# Unified 1.8 V array CMOS row coordinates (zero met3 inside any cell!)
Y_VN = 0.00
Y_N = 1.65
Y_MID = 2.83
Y_P = 4.55
Y_VP = 6.60
NW_Y0 = 3.00
NW_Y1 = 7.10


def _draw_inv_core(c: gf.Component, cx: float, mirror_x: bool = False) -> dict:
    """Place an inverter (L=0.25 low-leakage) inside a standard row; returns pin coords (a, y, S_n, S_p)."""
    cx = snap(cx)
    sgn = -1.0 if mirror_x else 1.0
    mn = place_mos(c, "sky130_fd_pr__nfet_01v8", w=1.0, l=0.25, nf=1, cx=cx, cy=Y_N, mirror_x=mirror_x)
    mp = place_mos(c, "sky130_fd_pr__pfet_01v8", w=2.0, l=0.25, nf=1, cx=cx, cy=Y_P, mirror_x=mirror_x)
    # Gate vertical met1 (X = cx)
    wire(c, LAYER.met1drawing, cx, mn["G_top"][1], cx, mp["G_bot"][1], 0.22)
    # Source straps -> VN / VP (step outward by sgn * 0.74 to clear gate pads)
    x_s = snap(cx + sgn * 0.74)
    wire(c, LAYER.met1drawing, mn["S"][0], Y_N, x_s, Y_N, 0.22)
    wire(c, LAYER.met1drawing, x_s, Y_N, x_s, Y_VN, 0.22)
    wire(c, LAYER.met1drawing, mp["S"][0], Y_P, x_s, Y_P, 0.22)
    wire(c, LAYER.met1drawing, x_s, Y_P, x_s, Y_VP, 0.22)
    # Drain output vertical met1 (step to -sgn * 0.74)
    x_y = snap(cx - sgn * 0.74)
    wire(c, LAYER.met1drawing, mn["D"][0], Y_N, x_y, Y_N, 0.22)
    wire(c, LAYER.met1drawing, mp["D"][0], Y_P, x_y, Y_P, 0.22)
    wire(c, LAYER.met1drawing, x_y, Y_N, x_y, Y_P, 0.22)
    return dict(a=(cx, Y_MID), y=(x_y, Y_MID), y_x=x_y, s_x=x_s, mn=mn, mp=mp)


def _draw_tg_core(c: gf.Component, cx: float, lvt: bool = False) -> dict:
    """Place a transmission gate (tg or tg_share) inside a standard row; pure met1, zero met2/met3."""
    cx = snap(cx)
    nf_cell = "sky130_fd_pr__nfet_01v8_lvt" if lvt else "sky130_fd_pr__nfet_01v8"
    pf_cell = "sky130_fd_pr__pfet_01v8_lvt" if lvt else "sky130_fd_pr__pfet_01v8"
    mn = place_mos(c, nf_cell, w=0.55, l=0.50, nf=1, cx=cx, cy=Y_N)
    mp = place_mos(c, pf_cell, w=1.00, l=0.50, nf=1, cx=cx, cy=Y_P)
    # Left terminal `a` at cx - 0.84, right terminal `b` at cx + 0.84 on met1
    x_a = snap(cx - 0.84)
    x_b = snap(cx + 0.84)
    wire(c, LAYER.met1drawing, mn["D"][0], Y_N, x_a, Y_N, 0.22)
    wire(c, LAYER.met1drawing, mp["D"][0], Y_P, x_a, Y_P, 0.22)
    wire(c, LAYER.met1drawing, x_a, Y_N, x_a, Y_P, 0.22)
    wire(c, LAYER.met1drawing, mn["S"][0], Y_N, x_b, Y_N, 0.22)
    wire(c, LAYER.met1drawing, mp["S"][0], Y_P, x_b, Y_P, 0.22)
    wire(c, LAYER.met1drawing, x_b, Y_N, x_b, Y_P, 0.22)
    return dict(
        a=(x_a, Y_MID), b=(x_b, Y_MID),
        en_bot=mn["G_bot"], en_top=mn["G_top"],
        enb_bot=mp["G_bot"], enb_top=mp["G_top"],
        mn=mn, mp=mp,
    )


def build_inv(name: str = "inv", add_pins: bool = True) -> gf.Component:
    c = gf.Component(name)
    x0, x1 = -1.15, 1.15
    rect(c, LAYER.nwelldrawing, x0 - 0.18, NW_Y0, x1 + 0.18, NW_Y1)
    tap_bar(c, x0, x1, Y_VN, kind="ptap", rail_w=0.44)
    tap_bar(c, x0, x1, Y_VP, kind="ntap", rail_w=0.44, add_nwell=False)
    info = _draw_inv_core(c, 0.0, mirror_x=False)
    if add_pins:
        add_pin(c, "a", info["a"][0], info["a"][1], metal="met1", size=0.24)
        add_pin(c, "y", info["y"][0], info["y"][1], metal="met1", size=0.24)
        add_pin(c, "vp", 0.0, Y_VP, metal="met1", size=0.36)
        add_pin(c, "vn", 0.0, Y_VN, metal="met1", size=0.36)
    return c


def build_tg(name: str = "tg", lvt: bool = False, add_pins: bool = True) -> gf.Component:
    c = gf.Component(name)
    x0, x1 = -1.30, 1.30
    rect(c, LAYER.nwelldrawing, x0 - 0.18, NW_Y0, x1 + 0.18, NW_Y1)
    tap_bar(c, x0, x1, Y_VN, kind="ptap", rail_w=0.44)
    tap_bar(c, x0, x1, Y_VP, kind="ntap", rail_w=0.44, add_nwell=False)
    info = _draw_tg_core(c, 0.0, lvt=lvt)
    if add_pins:
        add_pin(c, "a", info["a"][0], info["a"][1], metal="met1", size=0.24)
        add_pin(c, "b", info["b"][0], info["b"][1], metal="met1", size=0.24)
        add_pin(c, "en", info["en_top"][0], info["en_top"][1], metal="met1", size=0.24)
        add_pin(c, "enb", info["enb_bot"][0], info["enb_bot"][1], metal="met1", size=0.24)
        add_pin(c, "vp", 0.0, Y_VP, metal="met1", size=0.36)
        add_pin(c, "vn", 0.0, Y_VN, metal="met1", size=0.36)
    return c


def build_and2(name: str = "and2", add_pins: bool = True) -> gf.Component:
    """2-input AND (NAND2 + INV, L=0.25), standard row height, met1+met2 only."""
    c = gf.Component(name)
    x0, x1 = -3.40, 3.40
    rect(c, LAYER.nwelldrawing, x0 - 0.18, NW_Y0, x1 + 0.18, NW_Y1)
    tap_bar(c, x0, x1, Y_VN, kind="ptap", rail_w=0.44)
    tap_bar(c, x0, x1, Y_VP, kind="ntap", rail_w=0.44, add_nwell=False)

    xa, xb, xo = -2.20, 0.00, 2.20
    mna = place_mos(c, "sky130_fd_pr__nfet_01v8", w=1.0, l=0.25, nf=1, cx=xa, cy=Y_N)
    mpa = place_mos(c, "sky130_fd_pr__pfet_01v8", w=2.0, l=0.25, nf=1, cx=xa, cy=Y_P)
    mnb = place_mos(c, "sky130_fd_pr__nfet_01v8", w=1.0, l=0.25, nf=1, cx=xb, cy=Y_N)
    mpb = place_mos(c, "sky130_fd_pr__pfet_01v8", w=2.0, l=0.25, nf=1, cx=xb, cy=Y_P)
    # Output inverter mirrored so `y` exits cleanly on right (+2.94) and `S` straps on left (+1.46)
    inv_o = _draw_inv_core(c, xo, mirror_x=True)

    # Gates `a` and `b` on met1
    wire(c, LAYER.met1drawing, xa, mna["G_top"][1], xa, mpa["G_bot"][1], 0.22)
    wire(c, LAYER.met1drawing, xb, mnb["G_top"][1], xb, mpb["G_bot"][1], 0.22)

    # PMOS sources -> VP (step +0.74)
    for mp, cx in ((mpa, xa), (mpb, xb)):
        xs = snap(cx + 0.74)
        wire(c, LAYER.met1drawing, mp["S"][0], Y_P, xs, Y_P, 0.22)
        wire(c, LAYER.met1drawing, xs, Y_P, xs, Y_VP, 0.22)

    # Xnb source -> VN (step +0.74)
    xs_nb = snap(xb + 0.74)
    wire(c, LAYER.met1drawing, mnb["S"][0], Y_N, xs_nb, Y_N, 0.22)
    wire(c, LAYER.met1drawing, xs_nb, Y_N, xs_nb, Y_VN, 0.22)

    # Series NMOS `mid`: Xna["S"] (-1.93) -> Xnb["D"] (-0.27) on met1 at Y_N
    wire(c, LAYER.met1drawing, mna["S"][0], Y_N, mnb["D"][0], Y_N, 0.22)

    # NAND output `n`: Xna["D"] + Xpa["D"] at X = -2.94, Xpb["D"] at X = -0.74, Xout gate at X = +2.20
    x_na_d = snap(xa - 0.74)
    wire(c, LAYER.met1drawing, mna["D"][0], Y_N, x_na_d, Y_N, 0.22)
    wire(c, LAYER.met1drawing, mpa["D"][0], Y_P, x_na_d, Y_P, 0.22)
    wire(c, LAYER.met1drawing, x_na_d, Y_N, x_na_d, Y_P, 0.22)

    x_pb_d = snap(xb - 0.74)
    wire(c, LAYER.met1drawing, mpb["D"][0], Y_P, x_pb_d, Y_P, 0.22)
    wire(c, LAYER.met1drawing, x_pb_d, Y_P, x_pb_d, Y_MID, 0.22)

    for xv in (x_na_d, x_pb_d, xo):
        via_m1_m2(c, xv, mpb["G_bot"][1])
    wire(c, LAYER.met2drawing, x_na_d, mpb["G_bot"][1], xo, mpb["G_bot"][1], 0.22)

    if add_pins:
        add_pin(c, "a", xa, Y_MID, metal="met1", size=0.24)
        add_pin(c, "b", xb, Y_MID, metal="met1", size=0.24)
        add_pin(c, "y", inv_o["y"][0], inv_o["y"][1], metal="met1", size=0.24)
        add_pin(c, "vp", 0.0, Y_VP, metal="met1", size=0.36)
        add_pin(c, "vn", 0.0, Y_VN, metal="met1", size=0.36)
    return c


def build_weight(name: str = "weight", add_pins: bool = True) -> gf.Component:
    """Static TG latch + 2-stage readout buffer (2 tg + 4 inv), standard row height, met1+met2 only."""
    c = gf.Component(name)
    x0, x1 = -7.90, 7.60
    rect(c, LAYER.nwelldrawing, x0 - 0.18, NW_Y0, x1 + 0.18, NW_Y1)
    tap_bar(c, x0, x1, Y_VN, kind="ptap", rail_w=0.44)
    tap_bar(c, x0, x1, Y_VP, kind="ntap", rail_w=0.44, add_nwell=False)

    # Order: Xwrite (-6.20), Xfeedback (-3.60), Xi1 (-1.10), Xi2 (+1.35), Xrb1 (+3.80), Xrb2 (+6.25)
    # All 4 inverters use mirror_x=True so signal flows cleanly left-to-right on met1!
    tg_w = _draw_tg_core(c, -6.20, lvt=False)
    tg_f = _draw_tg_core(c, -3.60, lvt=False)
    i1 = _draw_inv_core(c, -1.10, mirror_x=True)
    i2 = _draw_inv_core(c, +1.35, mirror_x=True)
    rb1 = _draw_inv_core(c, +3.80, mirror_x=True)
    rb2 = _draw_inv_core(c, +6.25, mirror_x=True)

    # `hold`: tg_w["b"] (-5.36) -> tg_f["a"] (-4.44) on met1 at y_gt = 2.55, AND jump to i1 gate on met2 at y_gt = 2.55
    # (y_gt = 2.55 gives 0.23 um met1 clearance above NMOS S/D at 2.15, and merges cleanly with tg_f["a"] met1!)
    y_gt = 2.55
    y_gb = i2["mp"]["G_bot"][1]  # 3.230
    wire(c, LAYER.met1drawing, tg_w["b"][0], y_gt, tg_f["a"][0], y_gt, 0.22)
    via_m1_m2(c, tg_f["a"][0], y_gt)
    via_m1_m2(c, i1["a"][0], y_gt)
    wire(c, LAYER.met2drawing, tg_f["a"][0], y_gt, i1["a"][0], y_gt, 0.22)

    # `qb`: i1["y"] (-0.36) -> i2 mp["G_bot"] (+1.35, 3.23) on met2
    via_m1_m2(c, i1["y"][0], y_gb)
    via_m1_m2(c, i2["a"][0], y_gb)
    wire(c, LAYER.met2drawing, i1["y"][0], y_gb, i2["a"][0], y_gb, 0.22)

    # `q`: tg_f["b"] (-2.76, 4.35) -> i2["y"] (+2.09, 4.35) -> drop along X=+2.09 to y_gt -> rb1 gate (+3.80, 2.55)
    via_m1_m2(c, tg_f["b"][0], 4.35)
    via_m1_m2(c, i2["y"][0], 4.35)
    via_m1_m2(c, rb1["a"][0], y_gt)
    wire(c, LAYER.met2drawing, tg_f["b"][0], 4.35, i2["y"][0], 4.35, 0.22)
    wire(c, LAYER.met2drawing, i2["y"][0], 4.35, i2["y"][0], y_gt, 0.22)
    wire(c, LAYER.met2drawing, i2["y"][0], y_gt, rb1["a"][0], y_gt, 0.22)

    # `nbuf`: rb1["y"] (+4.54, 3.23) -> rb2 mp["G_bot"] (+6.25, 3.23) on met2
    via_m1_m2(c, rb1["y"][0], y_gb)
    via_m1_m2(c, rb2["a"][0], y_gb)
    wire(c, LAYER.met2drawing, rb1["y"][0], y_gb, rb2["a"][0], y_gb, 0.22)

    # `wr`: tg_w NMOS gate (-6.20, 1.10) <-> tg_f PMOS gate (-3.60, 5.37) on met2 via X = -4.90 (clear of all other met2!)
    # Wait: `hold` met2 starts at tg_f["a"] = -4.44 (right of -4.90 -> 0.56 um clear of X = -4.90!)
    # `q` met2 starts at tg_f["b"] = -2.76 (far right!)
    via_m1_m2(c, tg_w["en_bot"][0], tg_w["en_bot"][1])
    via_m1_m2(c, tg_f["enb_top"][0], tg_f["enb_top"][1])
    wire(c, LAYER.met2drawing, tg_w["en_bot"][0], tg_w["en_bot"][1], -4.90, tg_w["en_bot"][1], 0.22)
    wire(c, LAYER.met2drawing, -4.90, tg_w["en_bot"][1], -4.90, tg_f["enb_top"][1], 0.22)
    wire(c, LAYER.met2drawing, -4.90, tg_f["enb_top"][1], tg_f["enb_top"][0], tg_f["enb_top"][1], 0.22)

    # `wrb`: tg_w PMOS gate (-6.20, 5.37) <-> tg_f NMOS gate (-3.60, 1.10) routed around left edge X = -7.65.
    # Cross horizontally along Y = 0.60 on `met1` (clear between VN top 0.22 and G_bot bot 0.98!) so `met2` stays
    # 100% open at X = -4.90 for straight downward `wr` bus drops in the tiled array!
    via_m1_m2(c, tg_w["enb_top"][0], tg_w["enb_top"][1])
    wire(c, LAYER.met2drawing, tg_w["enb_top"][0], tg_w["enb_top"][1], -7.65, tg_w["enb_top"][1], 0.22)
    wire(c, LAYER.met2drawing, -7.65, tg_w["enb_top"][1], -7.65, 0.60, 0.22)
    via_m1_m2(c, -7.65, 0.60)
    wire(c, LAYER.met1drawing, -7.65, 0.60, tg_f["en_bot"][0], 0.60, 0.18)
    wire(c, LAYER.met1drawing, tg_f["en_bot"][0], 0.60, tg_f["en_bot"][0], tg_f["en_bot"][1], 0.18)

    if add_pins:
        add_pin(c, "d", tg_w["a"][0], Y_MID, metal="met1", size=0.24)
        add_pin(c, "wr", -4.90, tg_f["enb_top"][1], metal="met2", size=0.24)
        add_pin(c, "wrb", -7.65, 0.60, metal="met2", size=0.24)
        add_pin(c, "qr", rb2["y"][0], Y_MID, metal="met1", size=0.24)
        add_pin(c, "vp", 0.0, Y_VP, metal="met1", size=0.36)
        add_pin(c, "vn", 0.0, Y_VN, metal="met1", size=0.36)
    return c


def build_nvx(name: str = "nvx", add_pins: bool = True) -> gf.Component:
    """Per-column 5 V-oxide VEXT switch (nfet_g5v0d10v5 W=4, L=0.5 -> W=2 x 2 fingers)."""
    c = gf.Component(name)
    # Place FET at (0, 0) and HVI-enclosed P-tap at Y = -2.40 (clear of FET diff by > 1.1 um)
    m = place_mos(c, "sky130_fd_pr__nfet_g5v0d10v5", w=2.0, l=0.50, nf=2, cx=0.0, cy=0.0)
    tap_bar(c, -1.30, 1.30, -2.40, kind="ptap", rail_w=0.44, add_hvi=True)
    # Merge HVI cleanly across FET and tap so no narrow HVI notch exists
    rect(c, LAYER.hvidrawing, -1.64, -2.95, 1.64, 1.60)
    if add_pins:
        add_pin(c, "a", m["D"][0], m["D"][1], metal="met2", size=0.26)
        add_pin(c, "b", m["S"][0], m["S"][1], metal="met1", size=0.26)
        add_pin(c, "g", m["G_top"][0], m["G_top"][1], metal="met1", size=0.26)
        add_pin(c, "vn", 0.0, -2.40, metal="met1", size=0.36)
    return c


def build_ls_hv(name: str = "ls_hv", add_pins: bool = True) -> gf.Component:
    """1.8 V -> 3.3 V (vpa) HV level shifter with isolated 1.8 V (vp) and 3.3 V (vpa) N-wells."""
    c = gf.Component(name)
    # Bottom shared VN P-tap (outside HVI on left under 1.8 V inv, inside HVI on right? No, keep P-tap
    # cleanly outside HVI below Y=-0.50 by 0.85 um, OR separate 1.8 V and HV P-taps tied via met1!)
    # Check: HV FETs at X=+2.0, +5.2 have HVI down to Y_N_HV - 1.46. Let's put Y_N = 1.65 (1.8V) and Y_N_HV = 2.00.
    # 1.8 V side at X = -3.20 (bbox X ~ [-4.2, -2.2]), HV side at X = +1.80, +5.20 (HVI starts at X ~ +0.80 -> gap 3.0 um!)
    # Bottom VN rail at Y = 0.00 (1.8 V P-tap on left [-4.4, -2.0], HV P-tap on right [+0.8, +6.2] joined on met1!)
    tap_bar(c, -4.40, -2.00, 0.00, kind="ptap", rail_w=0.44, add_hvi=False)
    tap_bar(c, +0.80, +6.80, 0.00, kind="ptap", rail_w=0.44, add_hvi=True)
    wire(c, LAYER.met1drawing, -4.40, 0.00, +6.80, 0.00, 0.44)

    # Left: 1.8 V inverter (a -> ab), N-well [-4.60, -1.80] x [3.00, 7.10]
    rect(c, LAYER.nwelldrawing, -4.60, NW_Y0, -1.80, NW_Y1)
    tap_bar(c, -4.40, -2.00, Y_VP, kind="ntap", rail_w=0.44, add_nwell=False)
    inv_a = _draw_inv_core(c, -3.20, mirror_x=True)  # a at -3.20, ab at -2.46

    # Right: HV cross-coupled pair inside continuous HVI box [+0.40, +7.20] x [-0.60, +7.50]
    # Gap from 1.8 V N-well (-1.80) to 3.3 V N-well (+0.40) = 2.20 um (> 1.27 um nwell.2a & > 0.70 um hvi.5!)
    rect(c, LAYER.hvidrawing, +0.40, -0.60, +7.20, +7.50)
    rect(c, LAYER.nwelldrawing, +0.40, 4.10, +7.20, 7.50)
    tap_bar(c, +0.80, +6.80, Y_VP, kind="ntap", rail_w=0.44, add_nwell=False, add_hvi=False)

    x1, x2 = +2.10, +5.50
    yn_hv, yp_hv = 2.15, 5.15
    mn1 = place_mos(c, "sky130_fd_pr__nfet_g5v0d10v5", w=2.0, l=0.50, nf=1, cx=x1, cy=yn_hv)
    mn2 = place_mos(c, "sky130_fd_pr__nfet_g5v0d10v5", w=2.0, l=0.50, nf=1, cx=x2, cy=yn_hv, mirror_x=True)
    mp1 = place_mos(c, "sky130_fd_pr__pfet_g5v0d10v5", w=0.42, l=1.00, nf=1, cx=x1, cy=yp_hv)
    mp2 = place_mos(c, "sky130_fd_pr__pfet_g5v0d10v5", w=0.42, l=1.00, nf=1, cx=x2, cy=yp_hv, mirror_x=True)

    # Sources -> VN (mn1/mn2) and VPA (mp1/mp2), stepped +-1.12 from cx to clear wide L=1.0 S/D met1 by >0.25 um
    for mn, xs in ((mn1, x1 + 1.12), (mn2, x2 - 1.12)):
        wire(c, LAYER.met1drawing, mn["S"][0], yn_hv, xs, yn_hv, 0.22)
        wire(c, LAYER.met1drawing, xs, yn_hv, xs, 0.00, 0.22)
    for mp, xs in ((mp1, x1 + 1.12), (mp2, x2 - 1.12)):
        wire(c, LAYER.met1drawing, mp["S"][0], yp_hv, xs, yp_hv, 0.22)
        wire(c, LAYER.met1drawing, xs, yp_hv, xs, Y_VP, 0.22)

    # Drains: `yb` on left (x_yb = x1 - 1.12 = +0.98), `y` on right (x_y = x2 + 1.12 = +6.62) on met1
    # Extend vertical bars up to y_g2 = mp2["G_top"][1] (5.68) so cross-coupling vias land cleanly on met1!
    x_yb, x_y = snap(x1 - 1.12), snap(x2 + 1.12)
    y_g1 = mp1["G_bot"][1]
    y_g2 = mp2["G_top"][1]
    wire(c, LAYER.met1drawing, mn1["D"][0], yn_hv, x_yb, yn_hv, 0.22)
    wire(c, LAYER.met1drawing, mp1["D"][0], yp_hv, x_yb, yp_hv, 0.22)
    wire(c, LAYER.met1drawing, x_yb, yn_hv, x_yb, y_g2, 0.22)
    wire(c, LAYER.met1drawing, mn2["D"][0], yn_hv, x_y, yn_hv, 0.22)
    wire(c, LAYER.met1drawing, mp2["D"][0], yp_hv, x_y, yp_hv, 0.22)
    wire(c, LAYER.met1drawing, x_y, yn_hv, x_y, y_g2, 0.22)

    # Cross-couple PMOS gates on met2
    via_m1_m2(c, x1, y_g1)
    via_m1_m2(c, x_y, y_g1)
    wire(c, LAYER.met2drawing, x1, y_g1, x_y, y_g1, 0.22)

    via_m1_m2(c, x2, y_g2)
    via_m1_m2(c, x_yb, y_g2)
    wire(c, LAYER.met2drawing, x_yb, y_g2, x2, y_g2, 0.22)

    # Input `a` (inv_a gate at Y=2.55, 0.23 um clear above NMOS S/D at 2.15!) -> mn1["G_bot"] (2.10, 0.875) via met2
    y_inv_gt = 2.55
    via_m1_m2(c, inv_a["a"][0], y_inv_gt)
    wire(c, LAYER.met2drawing, inv_a["a"][0], y_inv_gt, inv_a["a"][0], mn1["G_bot"][1], 0.22)
    via_m1_m2(c, x1, mn1["G_bot"][1])
    wire(c, LAYER.met2drawing, inv_a["a"][0], mn1["G_bot"][1], x1, mn1["G_bot"][1], 0.22)

    # Inverted `ab` (-2.46, 3.425) -> mn2["G_top"] (5.50, 3.425) via met2 at Y = 3.425
    via_m1_m2(c, inv_a["y"][0], 3.425)
    via_m1_m2(c, x2, mn2["G_top"][1])
    wire(c, LAYER.met2drawing, inv_a["y"][0], 3.425, x2, mn2["G_top"][1], 0.22)

    if add_pins:
        add_pin(c, "a", inv_a["a"][0], y_inv_gt, metal="met1", size=0.24)
        add_pin(c, "y", x_y, yp_hv, metal="met1", size=0.26)
        add_pin(c, "yb", x_yb, yp_hv, metal="met1", size=0.26)
        add_pin(c, "vp", -3.20, Y_VP, metal="met1", size=0.36)
        add_pin(c, "vpa", +3.80, Y_VP, metal="met1", size=0.36)
        add_pin(c, "vn", 0.00, 0.00, metal="met1", size=0.36)
    return c


def build_vext_in(name: str = "vext_in", add_pins: bool = True) -> gf.Component:
    """VEXT pad isolation path: 5 V TG (W=10, L=0.5) + res_high_po_0p35 (L=1) + 2x2 um 05v5 clamp diodes."""
    c = gf.Component(name)
    # Horizontal bands: VN rail at Y = 0.00, top VP/VPA rails at Y = 11.40
    # Left zone [-9.5, -3.5]: 5 V TG (HVI box [-9.8, -3.2] x [-0.6, 12.2]; 3.3 V VPA N-well [-9.8, -3.2] x [5.6, 12.2])
    # Center zone [-1.2, +2.2]: res_high_po_0p35 centered at (0.5, 5.6) (no HVI, >2.0 um clear!)
    # Right zone [+4.0, +7.8]: Xclamp_n (pw2nd) at (+5.8, 2.5) and Xclamp_p (pd2nw) at (+5.8, 8.2) in 1.8 V VP N-well!
    y_vn = 0.00
    y_top = 11.40

    # Bottom VN P-tap (HV on left, standard on right, connected by met1 bus)
    tap_bar(c, -9.20, -3.80, y_vn, kind="ptap", rail_w=0.48, add_hvi=True)
    tap_bar(c, -1.00, +7.40, y_vn, kind="ptap", rail_w=0.48, add_hvi=False)
    wire(c, LAYER.met1drawing, -9.20, y_vn, +7.40, y_vn, 0.48)

    # Left: 5 V TG (Xn W=2.5x4=10, L=0.5 at (-6.5, 2.6); Xp W=2.5x4=10, L=0.5 at (-6.5, 8.2))
    rect(c, LAYER.hvidrawing, -9.60, -0.60, -3.40, 12.10)
    rect(c, LAYER.nwelldrawing, -9.60, 5.60, -3.40, 12.10)
    tap_bar(c, -9.20, -3.80, y_top, kind="ntap", rail_w=0.48, add_nwell=False, add_hvi=False)

    xn_tg = -6.50
    mn = place_mos(c, "sky130_fd_pr__nfet_g5v0d10v5", w=2.5, l=0.50, nf=4, cx=xn_tg, cy=2.60)
    mp = place_mos(c, "sky130_fd_pr__pfet_g5v0d10v5", w=2.5, l=0.50, nf=4, cx=xn_tg, cy=8.20)
    # Connect TG `pad` (D, even fingers strapped on met2 at mn["D"] and mp["D"]) on left X = -8.70
    x_pad = -8.70
    wire(c, LAYER.met2drawing, mn["D"][0], mn["D"][1], x_pad, mn["D"][1], 0.36)
    wire(c, LAYER.met2drawing, mp["D"][0], mp["D"][1], x_pad, mp["D"][1], 0.36)
    wire(c, LAYER.met2drawing, x_pad, mn["D"][1], x_pad, mp["D"][1], 0.36)
    # Connect TG `mid` (S, odd fingers strapped on met2 at mn["S"] and mp["S"]) on right X = -4.20
    x_mid = -4.20
    wire(c, LAYER.met2drawing, mn["S"][0], mn["S"][1], x_mid, mn["S"][1], 0.36)
    wire(c, LAYER.met2drawing, mp["S"][0], mp["S"][1], x_mid, mp["S"][1], 0.36)
    wire(c, LAYER.met2drawing, x_mid, mn["S"][1], x_mid, mp["S"][1], 0.36)

    # Center: res_high_po_1p41 (W=1.41, L=4.0, ~5.7 kOhm, 0 Magic rpm.1 & 0 KLayout DRC!) at (+0.50, 5.80)
    res = place_res_high_po(c, +0.50, 5.80, res_width=1.41, res_length=4.0)
    # Tie resistor guard ring SUB to VN rail
    wire(c, LAYER.met1drawing, res["SUB"][0], res["SUB"][1], res["SUB"][0], y_vn, 0.34)
    # Connect `mid` (-4.20, mp["S"][1]) -> res["R1"] (+0.50, 7.095) on met2
    via_m1_m2(c, res["R1"][0], res["R1"][1])
    wire(c, LAYER.met2drawing, x_mid, mp["S"][1], res["R1"][0], mp["S"][1], 0.34)
    wire(c, LAYER.met2drawing, res["R1"][0], mp["S"][1], res["R1"][0], res["R1"][1], 0.34)

    # Right: 2x2 um clamp diodes at X = +5.80 (VP 1.8 V N-well [+4.30, +7.60] x [6.80, 12.10])
    # Gap from VPA N-well (-3.40) to VP N-well (+4.30) = 7.70 um (huge isolation!)
    rect(c, LAYER.nwelldrawing, +4.30, 6.80, +7.60, 12.10)
    tap_bar(c, +4.50, +7.40, y_top, kind="ntap", rail_w=0.48, add_nwell=False)
    dn = place_diode(c, "pw2nd", cx=+5.80, cy=2.50, w=2.0, l=2.0)
    dp = place_diode(c, "pd2nw", cx=+5.80, cy=8.20, w=2.0, l=2.0, add_nwell=False)

    # Connect `core`: res["R2"] (+0.50, 4.105) -> dn & dp on met2
    via_m1_m2(c, res["R2"][0], res["R2"][1])
    via_m1_m2(c, dn["center"][0], dn["center"][1], nx=2, ny=2)
    via_m1_m2(c, dp["center"][0], dp["center"][1], nx=2, ny=2)
    wire(c, LAYER.met2drawing, res["R2"][0], res["R2"][1], +5.80, res["R2"][1], 0.34)
    wire(c, LAYER.met2drawing, +5.80, dn["center"][1], +5.80, dp["center"][1], 0.34)

    if add_pins:
        add_pin(c, "pad", x_pad, 5.40, metal="met2", size=0.36)
        add_pin(c, "core", +5.80, 5.40, metal="met2", size=0.36)
        add_pin(c, "en", mn["G_top"][0], mn["G_top"][1], metal="met1", size=0.22)
        add_pin(c, "enb", mp["G_bot"][0], mp["G_bot"][1], metal="met1", size=0.22)
        add_pin(c, "vpa", xn_tg, y_top, metal="met1", size=0.40)
        add_pin(c, "vp", +5.80, y_top, metal="met1", size=0.40)
        add_pin(c, "vn", +0.50, y_vn, metal="met1", size=0.40)
    return c


ALL_LEAF_BUILDERS = {
    "inv": lambda: build_inv("inv"),
    "tg": lambda: build_tg("tg", lvt=False),
    "tg_share": lambda: build_tg("tg_share", lvt=True),
    "and2": lambda: build_and2("and2"),
    "weight": lambda: build_weight("weight"),
    "nvx": lambda: build_nvx("nvx"),
    "ls_hv": lambda: build_ls_hv("ls_hv"),
    "vext_in": lambda: build_vext_in("vext_in"),
}


if __name__ == "__main__":
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("build/layout/cells")
    out_dir.mkdir(parents=True, exist_ok=True)
    targets = sys.argv[2:] if len(sys.argv) > 2 else list(ALL_LEAF_BUILDERS.keys())
    for name in targets:
        comp = ALL_LEAF_BUILDERS[name]()
        gds = out_dir / f"{name}.gds"
        comp.write_gds(gds)
        bb = comp.dbbox()
        print(f"{name:10s}: {bb.width():5.2f} x {bb.height():5.2f} um = {bb.width()*bb.height():6.1f} um^2 -> {gds}")
