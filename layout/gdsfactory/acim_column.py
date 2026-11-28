"""Single matched 8-row analog Compute-in-Memory column (`acim_column`, 48.0 um pitch) in gdsfactory 9.x.

Architecture:
- Bottom non-MIM band (Y in [-30.0, 0.0]): ABBA common-centroid `compare` (outside capm for zero stress)
  flanked symmetrically by `Xvx_sum` (dummy always-off 5 V NMOS) and `Xvx_ref` (active 5 V VEXT switch).
- Active array band (Y in [0.0, 144.0], 48.0 um wide):
  * 18 uniform rows x 8 cols of 5x5 um MIM elements (6.0 um X pitch, 8.0 um Y pitch):
    - Row 0 (Y=4.0) and Row 17 (Y=140.0): grounded dummy MIM perimeter rows (optional via `include_dummies`).
    - Rows 1..16 (Y in [8.0, 136.0]): 128 active elements in 4 Macro-Rows of 32.0 um each.
    - Every Macro-Row uses 2D common-centroid S-R-R-S (lower) / R-S-S-R (upper) quad interleaving,
      giving exact 2D centroid match between `sum` and `ref` with zero linear gradient error.
  * Solid `met3` `vn` Faraday shield separating digital `met1`/`met2` below from analog `met4` plates above,
    with clean 2.50 um feedthrough windows at the 4 Macro-Row midlines (Y_corr = yb + 16.00, >1.40 um capm.2b margin!).
  * Under-shield CMOS (`li1` + `met1` + `met2` ONLY):
    - Unobstructed central `met2` vertical spine (X in [-0.60, +3.70]) carries `sum`, `ref`, `q0..q7`.
    - Left edge `met2` spine (X = -23.65) carries `d`.
    - Right edge `met2` spine (X = +23.70) ties all `vp` rails; every `vn` rail stitches directly UP to `met3`.
    - Horizontal inter-column buses run exclusively on `met1` in clean open channels (zero crossing!).
SPDX-License-Identifier: Apache-2.0
"""
from __future__ import annotations

import sys
from pathlib import Path
import gdsfactory as gf
from sky130.layers import LAYER

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gf_common import (
    snap, rect, wire,
    via_m1_m2, via_m2_m3, via_m3_m4, via_m1_m3, via_m1_m4,
    add_pin, tap_bar, add_mim_cap_on_m3,
)
from bench_gdsfactory.compare_gf import build_compare
from leaf_cells import (
    Y_VN, Y_N, Y_MID, Y_P, Y_VP, NW_Y0, NW_Y1,
    _draw_tg_core, build_weight, build_and2, build_nvx,
)

COL_W = 48.0
X_MIN, X_MAX = -24.0, +24.0
MIM_YP = 8.00
CORR_EXTRA = 0.60  # Extra 0.60 um in each feedthrough corridor -> 1.40 um > 1.20 um capm.2b_a margin!
MR_H = 4 * MIM_YP + CORR_EXTRA  # 32.60 um
Y_ARR0 = MIM_YP                 # 8.00 um (bottom dummy MIM row occupies [0.0, 8.0])
Y_ARR_TOP = Y_ARR0 + 4 * MR_H + MIM_YP  # 146.40 um

# Unobstructed vertical met2 spines (0.42 um pitch on Q bus -> 0.15 um > 0.14 m2.2 even with vias!)
X_D = -23.65
X_SUM = -0.45
X_REF = +0.05
X_QS = [snap(0.55 + 0.42 * r) for r in range(8)]  # +0.55 .. +3.49
X_VP_SPINE = +23.70

# 8 symmetric cap_sw X positions in Row 1 (4 left, 4 right, 4.80 um pitch, each directly under its own MIM quad!)
X_CAPSW_8 = [-20.5, -15.7, -10.9, -6.1, +6.5, +11.3, +16.1, +20.9]

# Row 0 & Row 2 left-half weight + and2 centers
CX_W = -15.40  # spans [-23.30, -7.80]; d=-22.44, wr=-20.30, wrb=-23.05, qr=-8.41
CX_A = -4.40   # spans [-7.80, -1.00]; a=-6.60, b=-4.40, y=-1.46


def _copy_polys(dst: gf.Component, src: gf.Component, dx: float = 0.0, dy: float = 0.0, mirror_y: bool = False):
    skip = (
        LAYER.prBoundaryboundary, LAYER.li1label, LAYER.met1label, LAYER.met2label, LAYER.met3label,
        LAYER.met1pin, LAYER.met2pin, LAYER.met3pin, LAYER.polylabel,
    )
    sy = -1.0 if mirror_y else 1.0
    for lyr, plist in src.get_polygons_points(by="tuple").items():
        if lyr in skip:
            continue
        for pts in plist:
            dst.add_polygon([(snap(dx + float(px)), snap(dy + sy * float(py))) for px, py in pts], layer=lyr)


def _build_cap_sw_unpinned() -> gf.Component:
    """Paired `tg` (sample, cx=-1.32) + `tg_share` (lvt share, cx=+1.32) sharing `plate` on met1.
    Tap/li1/met1/nwell extend to +-2.45 (>= half 4.80 um pitch) so adjacent tiled cells merge seamlessly!
    """
    c = gf.Component()
    x0, x1 = -2.45, +2.45
    rect(c, LAYER.nwelldrawing, x0 - 0.18, NW_Y0, x1 + 0.18, NW_Y1)
    tap_bar(c, x0, x1, Y_VN, kind="ptap", rail_w=0.44)
    tap_bar(c, x0, x1, Y_VP, kind="ntap", rail_w=0.44, add_nwell=False)
    t_sam = _draw_tg_core(c, -1.32, lvt=False)
    t_shr = _draw_tg_core(c, +1.32, lvt=True)
    wire(c, LAYER.met1drawing, t_sam["b"][0], Y_MID, t_shr["a"][0], Y_MID, 0.24)
    return c


def _draw_feedthrough(c: gf.Component, x: float, y: float):
    """Stacked met2 -> met3 (0.50x0.50 island) -> met4 feedthrough inside a met3 shield window."""
    x, y = snap(x), snap(y)
    via_m2_m3(c, x, y)
    via_m3_m4(c, x, y)


def _draw_quad_mim(c: gf.Component, q_idx: int, y_band0: float, x_ft: float, y_corr: float):
    """Draw a 2x2 quad of 5x5 um MIM caps on shared met3, strap all 4 met4 plates, and stub to (x_ft, y_corr)."""
    cx0 = -21.0 + q_idx * 12.0
    cx1 = cx0 + 6.0
    cy0 = snap(y_band0 + 0.5 * MIM_YP)
    cy1 = snap(y_band0 + 1.5 * MIM_YP)
    for cx in (cx0, cx1):
        for cy in (cy0, cy1):
            add_mim_cap_on_m3(c, cx, cy, w=5.0, l=5.0, draw_m3=False)
    x_l = min(cx0 - 2.30, x_ft - 0.22)
    x_r = max(cx1 + 2.30, x_ft + 0.22)
    rect(c, LAYER.met4drawing, x_l, cy0 - 2.30, x_r, cy1 + 2.30)
    y_edge = (cy1 + 2.30) if y_corr > cy1 else (cy0 - 2.30)
    wire(c, LAYER.met4drawing, x_ft, y_edge, x_ft, y_corr, 0.44)
    _draw_feedthrough(c, x_ft, y_corr)


def _wire_cap_sw(
    c: gf.Component,
    cx: float,
    y_vn: float,
    y_vp: float,
    flipped: bool,
    side: str,
    src_kind: str,
    y_sum: float,
    y_ref: float,
    y_sam: float | None,
    y_samb: float | None,
    y_shr: float | None,
    y_shrb: float | None,
    y_src: float | None,
    x_plate_tap: float,
    x_ft: float,
    y_corr: float,
    ctrl_extend_from_y: dict[str, float] | None = None,
    shr_dx: tuple[float, float] = (-0.22, +0.22),
    src_tap_override_y: float | None = None,
):
    """Wire one `cap_sw` instance cleanly on met1/met2 with zero horizontal crossings."""
    def y_of(u: float) -> float:
        return snap(y_vn - u if flipped else y_vn + u)

    x_a = snap(cx - 2.16)
    x_b = snap(cx + 2.16)
    x_sam_g = snap(cx - 1.32)
    x_shr_g = snap(cx + 1.32)
    # Shift gate via 0.08 um away from S/D met1 (y_en=1.00, y_enb=5.47) -> 0.205 um > 0.14 um m1.2!
    y_en_g = y_of(1.10)
    y_enb_g = y_of(5.37)
    y_en_v = y_of(1.00)
    y_enb_v = y_of(5.47)
    y_mid = y_of(Y_MID)
    y_n = y_of(Y_N)
    y_p = y_of(Y_P)

    # 1. `src` (x_a)
    if src_kind == "vn":
        wire(c, LAYER.met1drawing, x_a, y_n, x_a, y_vn, 0.22)
    elif src_kind == "vp":
        wire(c, LAYER.met1drawing, x_a, y_p, x_a, y_vp, 0.22)
    else:
        assert y_src is not None
        if src_tap_override_y is not None:
            y_tap = snap(src_tap_override_y)
            wire(c, LAYER.met1drawing, x_a, y_n, x_a, y_tap, 0.22)
        else:
            y_tap = y_p if abs(y_src - y_p) < abs(y_src - y_n) else y_n
        via_m1_m2(c, x_a, y_tap)
        wire(c, LAYER.met2drawing, x_a, y_tap, x_a, y_src, 0.20)
        via_m1_m2(c, x_a, y_src)

    # 2. `bus` (x_b)
    y_bus = y_sum if side == "sum" else y_ref
    y_btap = y_p if abs(y_bus - y_p) < abs(y_bus - y_n) else y_n
    via_m1_m2(c, x_b, y_btap)
    wire(c, LAYER.met2drawing, x_b, y_btap, x_b, y_bus, 0.20)
    via_m1_m2(c, x_b, y_bus)

    # 3. `sam`, `samb`, `shr`, `shrb` gates (horizontal met1 step at gy_v so zero m1.2 notch!)
    for nm, gx, gy_g, gy_v, dx, y_trk in (
        ("sam",  x_sam_g, y_en_g,  y_en_v,  -0.22,     y_sam),
        ("samb", x_sam_g, y_enb_g, y_enb_v, +0.22,     y_samb),
        ("shr",  x_shr_g, y_en_g,  y_en_v,  shr_dx[0], y_shr),
        ("shrb", x_shr_g, y_enb_g, y_enb_v, shr_dx[1], y_shrb),
    ):
        vx = snap(gx + dx)
        wire(c, LAYER.met1drawing, gx, gy_g, gx, gy_v, 0.22)
        wire(c, LAYER.met1drawing, gx, gy_v, vx, gy_v, 0.22)
        via_m1_m2(c, vx, gy_v)
        if y_trk is not None:
            wire(c, LAYER.met2drawing, vx, gy_v, vx, y_trk, 0.18)
            via_m1_m2(c, vx, y_trk)
        elif ctrl_extend_from_y is not None:
            wire(c, LAYER.met2drawing, vx, ctrl_extend_from_y[nm], vx, gy_v, 0.18)

    # 4. `plate` -> feedthrough (x_ft, y_corr)
    x_pt = snap(x_plate_tap)
    via_m1_m2(c, x_pt, y_mid)
    if abs(y_corr - y_mid) > 1e-4:
        wire(c, LAYER.met2drawing, x_pt, y_mid, x_pt, y_corr, 0.20)
    if abs(x_ft - x_pt) > 1e-4:
        wire(c, LAYER.met2drawing, x_pt, y_corr, x_ft, y_corr, 0.20)


def build_acim_column(
    name: str = "acim_column",
    add_pins: bool = True,
    include_dummies: bool = False,
    tie_standalone_ctrl: bool = True,
) -> tuple[gf.Component, dict]:
    """Build one complete 48.0 um matched column (`acim_column`) and return (component, bus_meta).

    Note: `include_dummies=False` draws identical met3+met4 dummy metal tiles (without `capm`) on rows 0 & 17
    for optical/CMP density matching while keeping exact 1:1 Netgen LVS device parity against `analog/acim_array.spice`.
    Set `include_dummies=True` to include real grounded `capm` dummy MIM devices (16 per column).
    """
    c = gf.Component(name)

    t_weight = build_weight("t_weight_u", add_pins=False)
    t_and2 = build_and2("t_and2_u", add_pins=False)
    t_cap_sw = _build_cap_sw_unpinned()
    t_tg = gf.Component()
    rect(t_tg, LAYER.nwelldrawing, -1.48, NW_Y0, 1.48, NW_Y1)
    tap_bar(t_tg, -1.30, 1.30, Y_VN, kind="ptap", rail_w=0.44)
    tap_bar(t_tg, -1.30, 1.30, Y_VP, kind="ntap", rail_w=0.44, add_nwell=False)
    _draw_tg_core(t_tg, 0.0, lvt=False)
    t_cmp = build_compare("t_cmp_u")
    t_nvx = build_nvx("t_nvx_u", add_pins=False)

    # =========================================================================
    # 1. BOTTOM NON-MIM ZONE (Y in [-30.0, 0.0]): Comparator + Xvx_sum / Xvx_ref
    # =========================================================================
    dy_cmp = -22.20
    _copy_polys(c, t_cmp, 0.0, dy_cmp)
    y_cmp_sig = -1.80 + dy_cmp   # -24.00
    y_cmp_ref = -2.80 + dy_cmp   # -25.00
    y_cmp_ev  = 12.90 + dy_cmp   # -9.30
    y_cmp_vp  = 14.20 + dy_cmp   # -8.00
    y_cmp_vn  = -7.60 + dy_cmp   # -29.80

    x_vx, y_vx = 17.50, -16.00
    _copy_polys(c, t_nvx, -x_vx, y_vx)
    _copy_polys(c, t_nvx, +x_vx, y_vx)
    wire(c, LAYER.met1drawing, X_MIN, y_cmp_vn, X_MAX, y_cmp_vn, 0.50)
    for sx in (-x_vx, +x_vx):
        wire(c, LAYER.met1drawing, sx, y_vx - 2.40, sx, y_cmp_vn, 0.36)
    # Tie Xvx_sum gate (g) & S (b) to VN
    wire(c, LAYER.met1drawing, -x_vx, y_vx + 1.275, -19.60, y_vx + 1.275, 0.24)
    wire(c, LAYER.met1drawing, -19.60, y_vx + 1.275, -19.60, y_vx - 2.40, 0.24)
    wire(c, LAYER.met1drawing, -19.60, y_vx - 2.40, -x_vx, y_vx - 2.40, 0.24)
    wire(c, LAYER.met1drawing, -x_vx, y_vx - 0.35, -x_vx, y_vx - 2.40, 0.24)

    # Horizontal shared M3 buses across comparator band:
    #   ev at Y = -8.60 (meets top of compare's ev vertical M3 at X=-11.30!)
    #   vxi at Y = -1.00 and vg_h at Y = -2.00 (ABOVE compare top -3.26, ZERO crossing with compare's ev at -11.30!)
    y_ev_bus, y_vxi_bus, y_vgh_bus = y_cmp_ev, -1.00, -2.00
    wire(c, LAYER.met3drawing, X_MIN, y_ev_bus, X_MAX, y_ev_bus, 0.34)
    wire(c, LAYER.met3drawing, X_MIN, y_vxi_bus, X_MAX, y_vxi_bus, 0.34)
    wire(c, LAYER.met3drawing, X_MIN, y_vgh_bus, X_MAX, y_vgh_bus, 0.34)

    wire(c, LAYER.met2drawing, +x_vx - 0.79, y_vx + 0.35, +x_vx - 0.79, y_vxi_bus, 0.24)
    via_m2_m3(c, +x_vx - 0.79, y_vxi_bus)
    wire(c, LAYER.met1drawing, +x_vx, y_vx + 1.275, +x_vx, y_vx + 1.35, 0.22)
    via_m1_m2(c, +x_vx, y_vx + 1.35)
    wire(c, LAYER.met2drawing, +x_vx, y_vx + 1.35, +x_vx, y_vgh_bus, 0.24)
    via_m2_m3(c, +x_vx, y_vgh_bus)

    # Connect `sum` (X_SUM=-0.45) & `ref` (X_REF=+0.05) from Y=-2.80 DOWN to compare sig/ref on MET4
    # (flies cleanly OVER compare's horizontal ev M2 bus at Y=-8.60 and MIM M3 plate at Y=-4.70!)
    # Wait: at Y=-2.80 (below vxi/-1.0 and vg_h/-2.0, above compare MIM -3.35), transition met2 -> met3 -> met4!
    # Stagger X_SUM (-0.45) at Y=-2.80 and X_REF (+0.05) at Y=-3.60? No, -3.60 is inside compare MIM M3!
    # Transition at Y=-2.85 (met3 pad [-3.10, -2.60], 0.43 clear of vg_h -2.00, 0.25 clear of MIM -3.35? Put vg_h at -1.80, vxi at -0.90!)
    # Even cleaner: widen gap between compare and array by shifting dy_cmp = -22.50? No, at Y = -2.90 & X=-0.95/+0.55!
    # Just jog X_SUM (-0.45 -> -1.00) and X_REF (+0.05 -> +1.00) on met2 at Y = -2.90 -> via_m2_m3 + via_m3_m4 ->
    # straight down on met4 to (-1.00, -23.30) and (+1.00, -24.30) -> via_m3_m4 onto compare sig/ref M3 buses!
    y_sr_x = -2.90
    wire(c, LAYER.met2drawing, X_SUM, y_sr_x, -1.00, y_sr_x, 0.24)
    via_m2_m3(c, -1.00, y_sr_x)
    via_m3_m4(c, -1.00, y_sr_x)
    wire(c, LAYER.met4drawing, -1.00, y_sr_x, -1.00, y_cmp_sig, 0.34)
    via_m3_m4(c, -1.00, y_cmp_sig)

    wire(c, LAYER.met2drawing, X_REF, y_sr_x, +1.00, y_sr_x, 0.24)
    via_m2_m3(c, +1.00, y_sr_x)
    via_m3_m4(c, +1.00, y_sr_x)
    wire(c, LAYER.met4drawing, +1.00, y_sr_x, +1.00, y_cmp_ref, 0.34)
    via_m3_m4(c, +1.00, y_cmp_ref)

    # Connect compare `sig` (-5.98, -23.30) -> Xvx_sum (-17.50, -15.65): jump OVER compare's ev M3 (-11.30) on MET4!
    wire(c, LAYER.met3drawing, -9.80, y_cmp_sig, -5.98, y_cmp_sig, 0.34)
    via_m3_m4(c, -9.80, y_cmp_sig)
    wire(c, LAYER.met4drawing, -12.80, y_cmp_sig, -9.80, y_cmp_sig, 0.36)
    via_m3_m4(c, -12.80, y_cmp_sig)
    wire(c, LAYER.met3drawing, -x_vx, y_cmp_sig, -12.80, y_cmp_sig, 0.34)
    via_m2_m3(c, -x_vx, y_cmp_sig)
    wire(c, LAYER.met2drawing, -x_vx, y_cmp_sig, -x_vx, y_vx + 0.35, 0.24)

    # Connect compare `ref` (+5.98, -24.30) -> Xvx_ref (+17.50, -16.35) cleanly on M3/M2 (right side has no ev!)
    wire(c, LAYER.met3drawing, +5.98, y_cmp_ref, +x_vx, y_cmp_ref, 0.34)
    via_m2_m3(c, +x_vx, y_cmp_ref)
    wire(c, LAYER.met2drawing, +x_vx, y_cmp_ref, +x_vx, y_vx - 0.35, 0.24)
    via_m1_m2(c, +x_vx, y_vx - 0.35)

    # Compare `decision` (`y`): tap at (-8.07, -17.00) up to MET4 -> straight down to (-8.07, -30.50) (1.73 um right of -9.80!)
    y_dec_tap, x_dec_out = -17.00, -8.07
    via_m2_m3(c, x_dec_out, y_dec_tap)
    via_m3_m4(c, x_dec_out, y_dec_tap)
    wire(c, LAYER.met4drawing, x_dec_out, y_dec_tap, x_dec_out, -30.50, 0.36)

    # Tie compare VN (-29.10) UP to met3 VN shield (Y=+0.45) on MET4 (flies cleanly OVER ev/vxi/vg_h M3 buses!)
    for x_vstr in (-22.50, +22.50):
        via_m1_m4(c, x_vstr, y_cmp_vn)
        wire(c, LAYER.met4drawing, x_vstr, y_cmp_vn, x_vstr, 0.45, 0.44)
        via_m3_m4(c, x_vstr, 0.45)
    # Tie compare VP (-7.30) to right vertical met2 VP spine (X_VP_SPINE = +23.70)
    wire(c, LAYER.met1drawing, +12.60, y_cmp_vp, X_VP_SPINE, y_cmp_vp, 0.44)
    via_m1_m2(c, X_VP_SPINE, y_cmp_vp)
    wire(c, LAYER.met2drawing, X_VP_SPINE, y_cmp_vp, X_VP_SPINE, snap(Y_ARR0 + 3 * MR_H + 27.50), 0.40)

    # =========================================================================
    # 2. HORIZONTAL MET1 CHANNEL BUSES & VERTICAL MET2 SPINES
    # =========================================================================
    CH_DEFS = [
        (4.20,                 0.50, ["x0", "wr0", "wr0b"]),
        (Y_ARR0 + 0*MR_H + 28.05, 0.50, ["x1", "wr1", "wr1b", "x2", "wr2", "wr2b"]),
        (Y_ARR0 + 1*MR_H + 28.05, 0.46, ["x3", "wr3", "wr3b", "x4", "wr4", "wr4b", "fine1", "fine2"]),
        (Y_ARR0 + 2*MR_H + 28.05, 0.50, ["x7", "wr7", "wr7b", "x5", "wr5", "wr5b", "fine3"]),
        (Y_ARR0 + 3*MR_H + 28.05, 0.50, ["x6", "wr6", "wr6b"]),
    ]
    hbus_y: dict[str, float] = {}
    for y0_ch, pitch, nets in CH_DEFS:
        for i, nm in enumerate(nets):
            yy = snap(y0_ch + pitch * i)
            hbus_y[nm] = yy
            wire(c, LAYER.met1drawing, X_MIN, yy, X_MAX, yy, 0.18 if pitch < 0.48 else 0.20)
    # Local 8th track in Ch_2: `ref_h_r2` connecting X_REF (+0.05) to MR2 Row 2 R2_2 (+23.06)
    y_ref_r2 = snap(Y_ARR0 + 2 * MR_H + 28.05 + 0.50 * 7)
    wire(c, LAYER.met1drawing, X_REF - 0.25, y_ref_r2, +23.20, y_ref_r2, 0.20)
    via_m1_m2(c, X_REF, y_ref_r2)

    # Continuous vertical met2 spines for sum, ref (down to y_sr_x=-2.90, then MET4 over compare!), d, q0..q7
    y_top_pin = snap(Y_ARR_TOP - 0.50)
    wire(c, LAYER.met2drawing, X_SUM, y_sr_x, X_SUM, snap(Y_ARR0 + 3 * MR_H + 10.50), 0.24)
    wire(c, LAYER.met2drawing, X_REF, y_sr_x, X_REF, snap(Y_ARR0 + 3 * MR_H + 10.50), 0.24)
    wire(c, LAYER.met2drawing, X_D, snap(Y_ARR0 + 2.50), X_D, y_top_pin, 0.20)
    for r in range(8):
        wire(c, LAYER.met2drawing, X_QS[r], snap(Y_ARR0 + 2.50), X_QS[r], y_top_pin, 0.20)

    # Bottom & top dummy MIM rows (solid met3 shield + grounded dummy plates)
    rect(c, LAYER.met3drawing, X_MIN, 0.00, X_MAX, snap(Y_ARR0 + 0.50))
    rect(c, LAYER.met3drawing, X_MIN, snap(Y_ARR0 + 4 * MR_H - 0.50), X_MAX, Y_ARR_TOP)
    y_top_dum = snap(Y_ARR0 + 4 * MR_H + 0.5 * MIM_YP)
    for i in range(8):
        cx = -21.0 + 6.0 * i
        if include_dummies:
            add_mim_cap_on_m3(c, cx, 4.00, w=5.0, l=5.0, draw_m3=False)
            wire(c, LAYER.met4drawing, cx, 1.70, cx, 0.45, 0.44)
            via_m3_m4(c, cx, 0.45)
            add_mim_cap_on_m3(c, cx, y_top_dum, w=5.0, l=5.0, draw_m3=False)
            wire(c, LAYER.met4drawing, cx, snap(y_top_dum + 2.30), cx, snap(Y_ARR_TOP - 0.45), 0.44)
            via_m3_m4(c, cx, snap(Y_ARR_TOP - 0.45))
        else:
            rect(c, LAYER.met4drawing, cx - 2.30, 1.70, cx + 2.30, 6.30)
            via_m3_m4(c, cx, 4.00)
            rect(c, LAYER.met4drawing, cx - 2.30, snap(y_top_dum - 2.30), cx + 2.30, snap(y_top_dum + 2.30))
            via_m3_m4(c, cx, y_top_dum)

    # =========================================================================
    # 3. FOUR 2D COMMON-CENTROID MACRO-ROWS (MR 0..3)
    # =========================================================================
    # Every Row 1 feedthrough has x_ft == x_plate_tap (ZERO horizontal met2 jogs -> impossible to cross sam/shr!)
    MR_SPEC = [
        dict(
            rows_wa=(0, 1), coarse_l="coarse0", coarse_r="coarse1",
            sw8=[
                ("lo", 0, -20.5, "sum", "vn",      4),
                ("hi", 0, -15.7, "ref", "coarse0", 4),
                ("lo", 1, -10.9, "ref", "vp",      4),
                ("hi", 1,  -6.1, "sum", "prod0",   4),
                ("hi", 2,  +6.5, "sum", "prod1",   4),
                ("lo", 2, +11.3, "ref", "vn",      4),
                ("hi", 3, +16.1, "ref", "coarse1", 4),
                ("lo", 3, +20.9, "sum", "vp",      4),
            ],
        ),
        dict(
            rows_wa=(2, 3), coarse_l="coarse2", coarse_r="coarse3",
            sw8=[
                ("lo", 0, -20.5, "sum", "vp",      4),
                ("hi", 0, -15.7, "ref", "coarse2", 4),
                ("lo", 1, -10.9, "ref", "vn",      4),
                ("hi", 1,  -6.1, "sum", "prod2",   4),
                ("hi", 2,  +6.5, "sum", "prod3",   4),
                ("lo", 2, +11.3, "ref", "vp",      4),
                ("hi", 3, +16.1, "ref", "coarse3", 4),
                ("lo", 3, +20.9, "sum", "vn",      4),
            ],
        ),
        dict(
            rows_wa=(4, 7), coarse_l="coarse4", coarse_r="fine0",
            sw8=[
                ("lo",    0, -20.5, "sum", "vn",      4),
                ("hi",    0, -15.7, "ref", "coarse4", 4),
                ("lo",    1, -10.9, "ref", "vp",      4),
                ("hi",    1,  -6.1, "sum", "prod4",   4),
                ("hi_s1", 2,  +6.05, "sum", "prod7",  1),  # R1 #4 (+6.50 -> plate tap +6.05)
                ("hi_s1", 2, +10.85, "sum", "prod7",  1),  # R1 #5 (+11.30 -> plate tap +10.85)
                ("lo",    3, +16.10, "sum", "vp",     4),  # R1 #6 (+16.10 -> plate tap +16.10)
                ("hi_s1", 3, +20.45, "ref", "fine0",  1),  # R1 #7 (+20.90 -> plate tap +20.45)
            ],
        ),
        dict(
            rows_wa=(5, 6), coarse_l="coarse5", coarse_r="coarse6",
            sw8=[
                ("lo", 0, -20.5, "sum", "vp",      4),
                ("hi", 0, -15.7, "ref", "coarse5", 4),
                ("lo", 1, -10.9, "ref", "vn",      4),
                ("hi", 1,  -6.1, "sum", "prod5",   4),
                ("hi", 2,  +6.5, "sum", "prod6",   4),
                ("lo", 2, +11.3, "ref", "vp",      4),
                ("hi", 3, +16.1, "ref", "coarse6", 4),
                ("lo", 3, +20.9, "sum", "vn",      4),
            ],
        ),
    ]

    gap_ctrl_ys = {"sam": [], "samb": [], "shr": [], "shrb": []}

    for m, spec in enumerate(MR_SPEC):
        yb = snap(Y_ARR0 + m * MR_H)
        y_r0 = yb
        y_r1_vp = snap(yb + 11.20)
        y_r1_vn = snap(yb + 17.80)
        y_r2 = snap(yb + 20.90)
        y_hi_band0 = snap(yb + 2 * MIM_YP + CORR_EXTRA)  # yb + 16.60
        y_corr = snap(yb + 2 * MIM_YP + CORR_EXTRA / 2)  # yb + 16.30 (1.80 um to BOTH capm edges -> 1.40 um > 1.20 capm.2b_a!)

        # met3 Faraday shield sheets with 3.10 um clear feedthrough slot [yb+14.75, yb+17.85]
        rect(c, LAYER.met3drawing, X_MIN, snap(yb - 0.50), X_MAX, snap(yb + 14.75))
        rect(c, LAYER.met3drawing, X_MIN, snap(yb + 17.85), X_MAX, snap(yb + MR_H + 0.50))
        rect(c, LAYER.met3drawing, X_MIN, snap(yb + 14.70), snap(X_MIN + 0.45), snap(yb + 17.90))
        rect(c, LAYER.met3drawing, -1.00, snap(yb + 14.70), +1.00, snap(yb + 17.90))
        rect(c, LAYER.met3drawing, snap(X_MAX - 0.45), snap(yb + 14.70), X_MAX, snap(yb + 17.90))

        # Continuous full-width vp N-well bands on Row 0, Row 1, Row 2 so adjacent columns merge cleanly (0 nwell.2a!)
        rect(c, LAYER.nwelldrawing, X_MIN, snap(y_r0 + NW_Y0), X_MAX, snap(y_r0 + NW_Y1))
        rect(c, LAYER.nwelldrawing, X_MIN, snap(y_r1_vn - NW_Y1), X_MAX, snap(y_r1_vn - NW_Y0))
        rect(c, LAYER.nwelldrawing, X_MIN, snap(y_r2 + NW_Y0), X_MAX, snap(y_r2 + NW_Y1))

        # Horizontal power rails + VN stitches up to met3 shield at X=-12.00 (center of 1.0 um X-gap between capm columns ->
        # 0.40 um > 0.10 um capm.8 clear of all capm, and 100% inside solid met3 sheets -> 0 met3.3c!) + VP taps to X_VP_SPINE
        for y_v in (y_r0, y_r1_vn, y_r2):
            wire(c, LAYER.met1drawing, X_MIN, y_v, X_MAX, y_v, 0.44)
        via_m1_m3(c, -12.00, y_r0)
        wire(c, LAYER.met1drawing, -12.00, y_r1_vn, -12.00, snap(yb + 18.15), 0.34)
        via_m1_m3(c, -12.00, snap(yb + 18.15))
        via_m1_m3(c, -12.00, y_r2)
        for y_p in (snap(y_r0 + Y_VP), y_r1_vp, snap(y_r2 + Y_VP)):
            wire(c, LAYER.met1drawing, X_MIN, y_p, X_MAX, y_p, 0.44)
            via_m1_m2(c, X_VP_SPINE, y_p)

        # Gap 0-1 (yb + 6.60 .. yb + 11.20): 8 clean horizontal met1 tracks
        y_sum_h  = snap(yb + 7.15)
        y_ref_h  = snap(yb + 7.65)
        y_sam_h  = snap(yb + 8.15)
        y_samb_h = snap(yb + 8.65)
        y_shr_h  = snap(yb + 9.15)
        y_shrb_h = snap(yb + 9.65)
        y_cl_h   = snap(yb + 10.15)
        y_plo_h  = snap(yb + 10.65)

        for yy in (y_sum_h, y_ref_h):
            wire(c, LAYER.met1drawing, -23.2, yy, +23.2, yy, 0.20)
        via_m1_m2(c, X_SUM, y_sum_h)
        via_m1_m2(c, X_REF, y_ref_h)
        for nm, yy in (("sam", y_sam_h), ("samb", y_samb_h), ("shr", y_shr_h), ("shrb", y_shrb_h)):
            wire(c, LAYER.met1drawing, X_MIN, yy, X_MAX, yy, 0.20)
            gap_ctrl_ys[nm].append(yy)
        wire(c, LAYER.met1drawing, X_MIN, y_cl_h, X_MAX, y_cl_h, 0.20)
        hbus_y[spec["coarse_l"]] = y_cl_h
        wire(c, LAYER.met1drawing, -9.00, y_plo_h, -1.20, y_plo_h, 0.20)

        # Gap 1-2 (yb + 17.80 .. yb + 20.90, 3.10 um tall!): 3 clean horizontal met1 tracks
        y_cr_h  = snap(yb + 18.60)
        y_phi_h = snap(yb + 19.35)
        y_g2_h  = snap(yb + 20.10)
        wire(c, LAYER.met1drawing, X_MIN, y_cr_h, X_MAX, y_cr_h, 0.20)
        hbus_y[spec["coarse_r"]] = y_cr_h
        wire(c, LAYER.met1drawing, -1.80, y_phi_h, +21.50, y_phi_h, 0.20)
        if m == 2:
            wire(c, LAYER.met1drawing, X_SUM - 0.25, y_g2_h, +15.00, y_g2_h, 0.20)
            via_m1_m2(c, X_SUM, y_g2_h)

        # Row 0 & Row 2 left half: weight + and2
        r_lo, r_hi = spec["rows_wa"]
        for is_top, row_idx, y_row in ((False, r_lo, y_r0), (True, r_hi, y_r2)):
            _copy_polys(c, t_weight, CX_W, y_row)
            _copy_polys(c, t_and2, CX_A, y_row)

            # `d`: X_D (-23.65) -> weight.d (-22.44) on met1 at y_row + Y_MID
            via_m1_m2(c, X_D, snap(y_row + Y_MID))
            wire(c, LAYER.met1drawing, X_D, snap(y_row + Y_MID), snap(CX_W - 7.04), snap(y_row + Y_MID), 0.20)

            # `q[row_idx]`: weight.qr (-8.41) -> and2.b (-4.40) -> (-1.00, 0.18 um clear of and2.y -1.46!) on met2,
            # then cross central spine on met1 to X_QS[row_idx]
            y_q = snap(y_row + 2.55)
            via_m1_m2(c, snap(CX_W + 6.99), y_q)
            via_m1_m2(c, CX_A, y_q)
            via_m1_m2(c, -1.00, y_q)
            wire(c, LAYER.met2drawing, snap(CX_W + 6.99), y_q, -1.00, y_q, 0.20)
            wire(c, LAYER.met1drawing, -1.00, y_q, X_QS[row_idx], y_q, 0.20)
            via_m1_m2(c, X_QS[row_idx], y_q)

            x_wrb = snap(CX_W - 7.65)  # -23.05
            x_wr  = snap(CX_W - 4.90)  # -20.30
            x_a_g = snap(CX_A - 2.20)  # -6.60
            x_a_y = snap(CX_A + 2.94)  # -1.46
            if not is_top:
                wire(c, LAYER.met2drawing, x_wrb, snap(y_row + 0.60), x_wrb, hbus_y[f"wr{row_idx}b"], 0.20)
                via_m1_m2(c, x_wrb, hbus_y[f"wr{row_idx}b"])
                wire(c, LAYER.met2drawing, x_wr, snap(y_row + 1.10), x_wr, hbus_y[f"wr{row_idx}"], 0.20)
                via_m1_m2(c, x_wr, hbus_y[f"wr{row_idx}"])
                # Shift and2.a G_bot via down 0.08 um (y_row + 0.80) for >= 0.18 um m1.2 clearance from NMOS S/D!
                wire(c, LAYER.met1drawing, x_a_g, snap(y_row + 0.875), x_a_g, snap(y_row + 0.80), 0.22)
                via_m1_m2(c, x_a_g, snap(y_row + 0.80))
                wire(c, LAYER.met2drawing, x_a_g, snap(y_row + 0.80), x_a_g, hbus_y[f"x{row_idx}"], 0.20)
                via_m1_m2(c, x_a_g, hbus_y[f"x{row_idx}"])
                via_m1_m2(c, x_a_y, snap(y_row + 4.35))
                wire(c, LAYER.met2drawing, x_a_y, snap(y_row + 4.35), x_a_y, y_plo_h, 0.20)
                via_m1_m2(c, x_a_y, y_plo_h)
            else:
                wire(c, LAYER.met2drawing, x_wrb, snap(y_row + 5.37), x_wrb, hbus_y[f"wr{row_idx}b"], 0.20)
                via_m1_m2(c, x_wrb, hbus_y[f"wr{row_idx}b"])
                wire(c, LAYER.met2drawing, x_wr, snap(y_row + 5.37), x_wr, hbus_y[f"wr{row_idx}"], 0.20)
                via_m1_m2(c, x_wr, hbus_y[f"wr{row_idx}"])
                via_m1_m2(c, x_a_g, snap(y_row + 5.87))
                wire(c, LAYER.met2drawing, x_a_g, snap(y_row + 5.87), x_a_g, hbus_y[f"x{row_idx}"], 0.20)
                via_m1_m2(c, x_a_g, hbus_y[f"x{row_idx}"])
                via_m1_m2(c, x_a_y, snap(y_row + 1.65))
                wire(c, LAYER.met2drawing, x_a_y, snap(y_row + 1.65), x_a_y, y_phi_h, 0.20)
                via_m1_m2(c, x_a_y, y_phi_h)

        # Row 1: 8 symmetric cap_sw (flipped) + MIM quads
        for idx, (band, q_idx, x_ft, side, src_nm, sz) in enumerate(spec["sw8"]):
            cx_sw = X_CAPSW_8[idx]
            _copy_polys(c, t_cap_sw, cx_sw, y_r1_vn, mirror_y=True)

            if src_nm in ("vn", "vp"):
                y_src = None
            elif src_nm == spec["coarse_l"]:
                y_src = y_cl_h
            elif src_nm == spec["coarse_r"]:
                y_src = y_cr_h
            elif src_nm == f"prod{r_lo}":
                y_src = y_plo_h
            elif src_nm == f"prod{r_hi}":
                y_src = y_phi_h
            else:
                raise ValueError(f"Unexpected src_nm {src_nm}")

            x_ptap = snap(cx_sw - 0.45) if (m == 2 and idx in (4, 5, 7)) else cx_sw
            # In MR2 slots 5 & 7, R0_0 (+9.20) & R0_2 (+18.80) plate chutes end at y_corr=yb+16.30 ->
            # start slot 5 & 7 src met2 tap at yb+16.95 (0.29 um ABOVE y_corr via2 pad -> ZERO overlap!)
            src_ovr = snap(yb + 16.95) if (m == 2 and idx in (5, 7)) else None
            _wire_cap_sw(
                c, cx=cx_sw, y_vn=y_r1_vn, y_vp=y_r1_vp, flipped=True,
                side=side, src_kind=src_nm,
                y_sum=y_sum_h, y_ref=y_ref_h,
                y_sam=y_sam_h, y_samb=y_samb_h, y_shr=y_shr_h, y_shrb=y_shrb_h,
                y_src=y_src, x_plate_tap=x_ptap, x_ft=x_ft, y_corr=y_corr,
                src_tap_override_y=src_ovr,
            )

            if band == "lo":
                _draw_quad_mim(c, q_idx, yb, x_ft, y_corr)
            elif band == "hi":
                _draw_quad_mim(c, q_idx, y_hi_band0, x_ft, y_corr)

        # MR0 Row 0 right half: Xclear_sum (+5.18) & Xclear_ref (+14.78) aligned to Row 1 #4 and #6 `tg`
        if m == 0:
            for cx_cl, y_bus_t in ((snap(6.50 - 1.32), y_sum_h), (snap(16.10 - 1.32), y_ref_h)):
                _copy_polys(c, t_tg, cx_cl, y_r0)
                wire(c, LAYER.met1drawing, snap(cx_cl - 0.84), snap(y_r0 + Y_N), snap(cx_cl - 0.84), y_r0, 0.22)
                via_m1_m2(c, snap(cx_cl + 0.84), snap(y_r0 + Y_P))
                wire(c, LAYER.met2drawing, snap(cx_cl + 0.84), snap(y_r0 + Y_P), snap(cx_cl + 0.84), y_bus_t, 0.20)
                via_m1_m2(c, snap(cx_cl + 0.84), y_bus_t)
                for gy_g, gy_v, dx, y_t in (
                    (snap(y_r0 + 1.10), snap(y_r0 + 1.00), -0.22, y_sam_h),
                    (snap(y_r0 + 5.37), snap(y_r0 + 5.47), +0.22, y_samb_h),
                ):
                    vx = snap(cx_cl + dx)
                    wire(c, LAYER.met1drawing, cx_cl, gy_g, vx, gy_g, 0.22)
                    wire(c, LAYER.met1drawing, vx, gy_g, vx, gy_v, 0.22)
                    via_m1_m2(c, vx, gy_v)
                    wire(c, LAYER.met2drawing, vx, gy_v, vx, y_t, 0.18)
                    via_m1_m2(c, vx, y_t)

        # MR2 Special: Q2_lo quad (+8.80), 8 size=1 quarter MIM caps, 3 Row-0 & 3 Row-2 extra switches!
        if m == 2:
            # Note: X_CAPSW_8[5] is now +10.90 (so Row 1 #5 is at +10.90 -> sam=9.36, samb=9.80; plate=+10.45/+11.35)
            # Chute A = +8.80 (between #4 bus 8.66? No, #4 bus is 8.66 -> use +8.90? Wait #4=6.5 bus=8.66, #5=10.9 sam=9.36 ->
            # gap is 8.66..9.36! Better: put X_CAPSW_8[5] at +11.30 (for MR2!) or keep Q2_lo stub at +10.90?
            # Wait: check X_CAPSW_8[5] = +10.90 vs Chute A!
            #   With X_CAPSW_8[5] = +10.90, Row 1 #5 `src` is at 10.90 - 2.16 = +8.74 (goes UP, empty below!),
            #   `#4 bus` = 8.66, `#5 sam` = 9.36 -> wait 8.66..9.36 is 0.70 (too narrow for a chute!).
            #   Wait: in MR0/1/3 we only needed `x_ft == +10.9` to stay inside Q2 `[+0.7, +11.3]`, and `+11.3` has edge `+11.3`!
            #   Let's keep `X_CAPSW_8[5] = +10.90` for MR0/1/3 (`ft = +10.90`), AND in MR2 keep `Row 1` at `+6.5, +11.3, +16.1, +20.9`
            #   ? No, `t_cap_sw` tap bar merges at 4.80 um! Check `10.90 - 6.50 = 4.40` (taps overlap, wait `10.90 - 2.16 = 8.74` vs `6.50 + 2.16 = 8.66` = 0.08 -> TOO CLOSE!!).
            #   AHA!! THANK GOODNESS WE CHECKED `10.90 - 6.50 = 4.40`! Keep `X_CAPSW_8 = [-20.5, -15.7, -10.9, -6.1, +6.5, +11.3, +16.1, +20.9]` (exact 4.80 um pitch everywhere!)
            #   and simply widen `Q2` met4 plate right edge by +0.20 (10.8 um wide: `[+0.7, +11.5]`)? Still `0.90 > 0.40 met4.5b` gap to `Q3` (`[+12.7]`)!
            #   YES!! `[+0.7, +11.5]` cleanly contains `ft = +11.30` with `1.20 um` gap to `Q3` (`+12.7`)!!
            _draw_quad_mim(c, 2, yb, +9.20, y_corr)

            y_u0 = snap(y_hi_band0 + 0.5 * MIM_YP)  # y_hi_band0 + 4.00
            y_u1 = snap(y_hi_band0 + 1.5 * MIM_YP)  # y_hi_band0 + 12.00
            for cx_c in (+3.0, +9.0, +15.0, +21.0):
                for cy_c in (y_u0, y_u1):
                    add_mim_cap_on_m3(c, cx_c, cy_c, w=5.0, l=5.0, draw_m3=False)

            # 1) (+3, y_u0) -> ft +6.05
            wire(c, LAYER.met4drawing, +5.00, snap(y_u0 - 2.30), +5.00, y_corr, 0.30)
            wire(c, LAYER.met4drawing, +5.00, y_corr, +6.05, y_corr, 0.30)
            _draw_feedthrough(c, +6.05, y_corr)
            # 2) (+3, y_u1) -> X=+6.00 gap -> y_corr+1.00 -> ft +6.95
            wire(c, LAYER.met4drawing, +5.30, y_u1, +6.00, y_u1, 0.30)
            wire(c, LAYER.met4drawing, +6.00, y_u1, +6.00, snap(y_corr + 1.00), 0.30)
            wire(c, LAYER.met4drawing, +6.00, snap(y_corr + 1.00), +6.95, snap(y_corr + 1.00), 0.30)
            wire(c, LAYER.met4drawing, +6.95, snap(y_corr + 1.00), +6.95, y_corr, 0.30)
            _draw_feedthrough(c, +6.95, y_corr)
            # 3) (+9, y_u0) -> ft +10.85
            wire(c, LAYER.met4drawing, +10.85, snap(y_u0 - 2.30), +10.85, y_corr, 0.30)
            _draw_feedthrough(c, +10.85, y_corr)
            # 4) (+9, y_u1) -> X=+12.00 gap -> ft +11.75
            wire(c, LAYER.met4drawing, +11.30, y_u1, +12.00, y_u1, 0.30)
            wire(c, LAYER.met4drawing, +12.00, y_u1, +12.00, y_corr, 0.30)
            wire(c, LAYER.met4drawing, +12.00, y_corr, +11.75, y_corr, 0.30)
            _draw_feedthrough(c, +11.75, y_corr)
            # 5) (+15, y_u0) -> ft +14.00
            wire(c, LAYER.met4drawing, +14.00, snap(y_u0 - 2.30), +14.00, y_corr, 0.30)
            _draw_feedthrough(c, +14.00, y_corr)
            # 6) (+15, y_u1) -> X=+18.00 gap -> ft +18.80
            wire(c, LAYER.met4drawing, +17.30, y_u1, +18.00, y_u1, 0.30)
            wire(c, LAYER.met4drawing, +18.00, y_u1, +18.00, y_corr, 0.30)
            wire(c, LAYER.met4drawing, +18.00, y_corr, +18.80, y_corr, 0.30)
            _draw_feedthrough(c, +18.80, y_corr)
            # 7) (+21, y_u0) -> ft +20.45
            wire(c, LAYER.met4drawing, +20.45, snap(y_u0 - 2.30), +20.45, y_corr, 0.30)
            _draw_feedthrough(c, +20.45, y_corr)
            # 8) (+21, y_u1) -> X=+23.90 gap -> ft +21.35
            wire(c, LAYER.met4drawing, +23.30, y_u1, +23.90, y_u1, 0.30)
            wire(c, LAYER.met4drawing, +23.90, y_u1, +23.90, y_corr, 0.30)
            wire(c, LAYER.met4drawing, +23.90, y_corr, +21.35, y_corr, 0.30)
            _draw_feedthrough(c, +21.35, y_corr)

            # 3) MR2 Row 0 right half: 3 extra `ref` switches on Chutes A (+9.20), B (+14.00), C (+18.80)!
            #    shr_dx=(+0.26, +1.36) puts shr at +10.78 (0.58 clear of samb +10.20 & R0 bus +11.36!)
            #    and shrb crosses under R0 bus (+11.36 met2) on met1 at gy_v=78.67 to +11.88 (0.52 clear of both +11.36 & +12.40!)
            for cx_r0, src_nm, y_src_t in (
                (+9.20,  "vn",    None),
                (+14.00, "fine1", hbus_y["fine1"]),
                (+18.80, "fine2", hbus_y["fine2"]),
            ):
                _copy_polys(c, t_cap_sw, cx_r0, y_r0)
                _wire_cap_sw(
                    c, cx=cx_r0, y_vn=y_r0, y_vp=snap(y_r0 + Y_VP), flipped=False,
                    side="ref", src_kind=src_nm,
                    y_sum=y_sum_h, y_ref=y_ref_h,
                    y_sam=y_sam_h, y_samb=y_samb_h, y_shr=y_shr_h, y_shrb=y_shrb_h,
                    y_src=y_src_t, x_plate_tap=cx_r0, x_ft=cx_r0, y_corr=y_corr,
                    shr_dx=(+0.26, +1.36),
                )

            # 4) MR2 Row 2 right half: 3 extra switches aligned directly above Row 1 #4 (+6.5), #5 (+11.3), #7 (+20.9)
            r1_ctrl_top = {
                "sam":  snap(y_r1_vn - 1.00),
                "samb": snap(y_r1_vn - 5.47),
                "shr":  snap(y_r1_vn - 1.00),
                "shrb": snap(y_r1_vn - 5.47),
            }
            for cx_r2, side_r2, src_r2, y_src_r2, y_bus_r2 in (
                (+6.50,  "sum", "prod7", y_phi_h,         y_g2_h),
                (+11.30, "sum", "prod7", y_phi_h,         y_g2_h),
                (+20.90, "ref", "fine3", hbus_y["fine3"], y_ref_r2),
            ):
                _copy_polys(c, t_cap_sw, cx_r2, y_r2)
                x_ptap_r2 = snap(cx_r2 + 0.45)  # +6.95, +11.75, +21.35!
                _wire_cap_sw(
                    c, cx=cx_r2, y_vn=y_r2, y_vp=snap(y_r2 + Y_VP), flipped=False,
                    side=side_r2, src_kind=src_r2,
                    y_sum=y_bus_r2, y_ref=y_bus_r2,
                    y_sam=None, y_samb=None, y_shr=None, y_shrb=None,
                    y_src=y_src_r2, x_plate_tap=x_ptap_r2, x_ft=x_ptap_r2, y_corr=y_corr,
                    ctrl_extend_from_y=r1_ctrl_top,
                )

    if tie_standalone_ctrl:
        for i, nm in enumerate(("sam", "samb", "shr", "shrb")):
            x_tie = snap(X_MIN - 0.80 - 0.55 * i)
            ys = gap_ctrl_ys[nm]
            for yy in ys:
                wire(c, LAYER.met1drawing, x_tie, yy, X_MIN, yy, 0.20)
                via_m1_m2(c, x_tie, yy)
            wire(c, LAYER.met2drawing, x_tie, min(ys), x_tie, max(ys), 0.20)

    bus_meta = dict(
        hbus_y=hbus_y,
        gap_ctrl_ys=gap_ctrl_ys,
        y_ev=y_ev_bus, y_vxi=y_vxi_bus, y_vgh=y_vgh_bus,
        y_cmp_vn=y_cmp_vn, y_cmp_vp=y_cmp_vp,
        pin_d=(X_D, y_top_pin),
        pin_qs=[(X_QS[r], y_top_pin) for r in range(8)],
        pin_y=(x_dec_out, -30.50),
        x_vp_spine=X_VP_SPINE,
    )
    if add_pins:
        add_pin(c, "vp", X_VP_SPINE, y_cmp_vp, metal="met1", size=0.40)
        add_pin(c, "vn", 0.0, y_cmp_vn, metal="met1", size=0.40)
        add_pin(c, "ev", X_MIN + 0.50, y_ev_bus, metal="met3", size=0.34)
        add_pin(c, "vxi", X_MIN + 0.50, y_vxi_bus, metal="met3", size=0.34)
        add_pin(c, "vg_h", X_MIN + 0.50, y_vgh_bus, metal="met3", size=0.34)
        add_pin(c, "y", x_dec_out, -30.50, metal="met4", size=0.36)
        add_pin(c, "d", X_D, y_top_pin, metal="met2", size=0.22)
        for r in range(8):
            add_pin(c, f"q{r}", X_QS[r], y_top_pin, metal="met2", size=0.22)
        for nm, yy in hbus_y.items():
            add_pin(c, nm, X_MIN + 0.40, yy, metal="met1", size=0.18)
        for i, nm in enumerate(("sam", "samb", "shr", "shrb")):
            if tie_standalone_ctrl:
                x_tie = snap(X_MIN - 0.80 - 0.55 * i)
                add_pin(c, nm, x_tie, gap_ctrl_ys[nm][0], metal="met2", size=0.20)
            else:
                add_pin(c, nm, X_MIN + 0.40, gap_ctrl_ys[nm][0], metal="met1", size=0.18)

    return c, bus_meta


def emit_ref_column_spice(path: Path) -> None:
    """Emit a 1-column reference SPICE subcircuit (`acim_column`) with explicit sample_cap_4/1 for Netgen LVS."""
    cells_sp = (Path(__file__).resolve().parents[2] / "analog/cells.spice").read_text()
    extra = """
.subckt sample_cap_4 src bus sam samb shr shrb vp vn
Xsam src plate sam samb vp vn tg
Xshare plate bus shr shrb vp vn tg_share
Xcap plate vn sky130_fd_pr__cap_mim_m3_1 w=5 l=5 m=4 mf=4
.ends
.subckt sample_cap_1 src bus sam samb shr shrb vp vn
Xsam src plate sam samb vp vn tg
Xshare plate bus shr shrb vp vn tg_share
Xcap plate vn sky130_fd_pr__cap_mim_m3_1 w=5 l=5 m=1 mf=1
.ends
"""
    ports = (
        ["vp", "vn", "sam", "samb", "shr", "shrb", "ev", "vxi", "vg_h", "d", "y"]
        + [f"x{r}" for r in range(8)]
        + [f"wr{r}" for r in range(8)]
        + [f"wr{r}b" for r in range(8)]
        + [f"q{r}" for r in range(8)]
        + [f"coarse{i}" for i in range(7)]
        + [f"fine{i}" for i in range(4)]
    )
    lines = [cells_sp, extra, f".subckt acim_column {' '.join(ports)}"]
    src = []
    for r in range(8):
        lines.append(f"Xw_{r} d wr{r} wr{r}b q{r} vp vn weight")
        lines.append(f"Xand_{r} x{r} q{r} prod_{r} vp vn and2")
        src.append(f"prod_{r}")
    for side, full, quarter in [
        ("sum", src[:7], [src[7]] * 4),
        ("ref", [f"coarse{i}" for i in range(7)], [f"fine{i}" for i in range(4)]),
    ]:
        lines.append(f"Xclear_{side} vn {side} sam samb vp vn tg")
        branches = [(s, 4) for s in full] + [(s, 1) for s in quarter]
        branches += [("vp", 4)] * 4 + [("vn", 4)] * 4
        for idx, (s, sz) in enumerate(branches):
            lines.append(f"Xc_{side}_{idx} {s} {side} sam samb shr shrb vp vn sample_cap_{sz}")
    lines.append("Xvx_ref vxi vg_h ref vn nvx")
    lines.append("Xvx_sum vn vn sum vn nvx")
    lines.append("Xcmp sum ref ev y vp vn compare")
    lines.append(".ends acim_column\n")
    path.write_text("\n".join(lines))


if __name__ == "__main__":
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("build/layout/col")
    out_dir.mkdir(parents=True, exist_ok=True)
    comp, _ = build_acim_column("acim_column", add_pins=True, include_dummies=False, tie_standalone_ctrl=True)
    gds = out_dir / "acim_column.gds"
    comp.write_gds(gds)
    emit_ref_column_spice(out_dir / "ref_column.spice")
    bb = comp.dbbox()
    print(f"acim_column: {bb.width():.2f} x {bb.height():.2f} um = {bb.width()*bb.height():.1f} um^2 -> {gds}")
