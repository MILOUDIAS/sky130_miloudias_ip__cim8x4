"""Complete 8x4 charge-domain analog Compute-in-Memory array (`acim_array`, ~204 x 192 um) in gdsfactory 9.x.

Tiles 4 matched `acim_column` instances (48.0 um pitch, X in [-96.0, +96.0]), flanked by 6.0 um
left/right dummy metal columns (X in [-102.0, -96.0] and [+96.0, +102.0]) for 4-sided optical/CMP symmetry.
- Left under-shield periphery (X in [-101.8, -96.2]): 10 shared L=0.25 inverters (`Xi_wr0..7`, `Xi_sam`, `Xi_shr`)
  plus vertical `sam/samb/shr/shrb` bus ties connecting all 4 Macro-Rows (zero extra height!).
- Bottom HV VEXT periphery (Y in [-45.5, -31.5]): isolated 3.3 V (`vpa`) `Xls_vsel`, `Xvext_in`, `Xls_vg`.
Matches `analog/acim_array.spice` pin-for-pin and device-for-device (1,387 devices, 512+8 MIM caps).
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
    add_pin,
)
from leaf_cells import Y_N, Y_P, Y_VP, build_inv, build_ls_hv, build_vext_in
from acim_column import (
    COL_W, MIM_YP, CORR_EXTRA, MR_H, Y_ARR0, Y_ARR_TOP,
    _copy_polys, build_acim_column,
)

COL_XS = [-72.0, -24.0, +24.0, +72.0]  # 4 columns spanning [-96.0, +96.0]
X_ARR_L = -102.0
X_ARR_R = +102.0


def build_acim_array(name: str = "acim_array", add_pins: bool = True) -> tuple[gf.Component, dict]:
    c = gf.Component(name)

    # 1. Tile 4x `acim_column` horizontally by abutment
    col_tpl, col_meta = build_acim_column(
        "col_tpl", add_pins=False, include_dummies=False, tie_standalone_ctrl=False
    )
    for xc in COL_XS:
        _copy_polys(c, col_tpl, xc, 0.0)

    hbus_y = col_meta["hbus_y"]
    gap_ctrl_ys = col_meta["gap_ctrl_ys"]

    # 2. Left & Right outer 6.0 um dummy columns (solid met3 VN shield + 18 grounded dummy met4 tiles each)
    rect(c, LAYER.met3drawing, X_ARR_L, 0.00, -96.00, Y_ARR_TOP)
    rect(c, LAYER.met3drawing, +96.00, 0.00, X_ARR_R, Y_ARR_TOP)
    # Compute all 18 MIM row Y centers (row 0 dummy, 16 active across 4 MRs, row 17 dummy)
    mim_ys = [4.00]
    for m in range(4):
        yb = snap(Y_ARR0 + m * MR_H)
        mim_ys += [
            snap(yb + 0.5 * MIM_YP),
            snap(yb + 1.5 * MIM_YP),
            snap(yb + 2.5 * MIM_YP + CORR_EXTRA),
            snap(yb + 3.5 * MIM_YP + CORR_EXTRA),
        ]
    mim_ys.append(snap(Y_ARR0 + 4 * MR_H + 0.5 * MIM_YP))
    for xd in (-99.00, +99.00):
        for yd in mim_ys:
            rect(c, LAYER.met4drawing, xd - 2.30, yd - 2.30, xd + 2.30, yd + 2.30)
            via_m3_m4(c, xd, yd)

    # 3. Left under-shield periphery (X in [-101.8, -96.2]):
    #    - 4 vertical met2 ties connecting all 4 Macro-Rows' sam, samb, shr, shrb
    #    - 10 shared L=0.25 inverters: Xi_wr0..7, Xi_sam, Xi_shr
    x_ctrl = {"sam": -96.80, "samb": -97.30, "shr": -97.80, "shrb": -98.30}
    for nm, xb in x_ctrl.items():
        ys = gap_ctrl_ys[nm]
        for yy in ys:
            wire(c, LAYER.met1drawing, xb, yy, -96.00, yy, 0.20)
            via_m1_m2(c, xb, yy)
        wire(c, LAYER.met2drawing, xb, min(ys), xb, max(ys), 0.20)

    # Extend ALL horizontal met1 array buses cleanly to the left edge (X = -101.60)
    for nm, yy in hbus_y.items():
        wire(c, LAYER.met1drawing, -101.60, yy, -96.00, yy, 0.18)

    # Left vertical met2 VP rail tying all 10 inverters' VP rails to Col 0 VP
    x_vp_l = -101.70
    wire(c, LAYER.met2drawing, x_vp_l, Y_ARR0 + Y_VP, x_vp_l, snap(Y_ARR0 + 3 * MR_H + 27.50), 0.36)

    t_inv = build_inv("t_inv_u", add_pins=False)
    cx_inv = -100.20  # inv spans [-101.35, -99.05], 0.75 um clear of X_SHRB (-98.30)!
    # inv pins: a = cx_inv (-100.20), y = cx_inv - 0.74 (-100.94)

    # 8 write-enable inverters (Xi_wr0..7) placed on the exact matching Row 0 / Row 2 Y coords!
    wr_inv_plan = [
        (0, 0, False), (1, 0, True),
        (2, 1, False), (3, 1, True),
        (4, 2, False), (7, 2, True),
        (5, 3, False), (6, 3, True),
    ]
    for r, m, is_top in wr_inv_plan:
        yb = snap(Y_ARR0 + m * MR_H)
        y_row = snap(yb + 20.90) if is_top else yb
        _copy_polys(c, t_inv, cx_inv, y_row)
        # Tie VN & VP rails to Col 0 and stitch VN straight UP to met3 shield!
        wire(c, LAYER.met1drawing, x_vp_l, y_row, -96.00, y_row, 0.44)
        via_m1_m3(c, -99.00, y_row)
        y_vp_r = snap(y_row + Y_VP)
        wire(c, LAYER.met1drawing, x_vp_l, y_vp_r, -96.00, y_vp_r, 0.44)
        via_m1_m2(c, x_vp_l, y_vp_r)

        x_a = cx_inv
        x_y = snap(cx_inv - 0.74)
        if not is_top:
            # Drop DOWN to channel below Row 0 (shift gate via to y_row+0.80 for m1.2!)
            wire(c, LAYER.met1drawing, x_a, snap(y_row + 0.875), x_a, snap(y_row + 0.80), 0.22)
            via_m1_m2(c, x_a, snap(y_row + 0.80))
            wire(c, LAYER.met2drawing, x_a, snap(y_row + 0.80), x_a, hbus_y[f"wr{r}"], 0.20)
            via_m1_m2(c, x_a, hbus_y[f"wr{r}"])
            via_m1_m2(c, x_y, snap(y_row + Y_N))
            wire(c, LAYER.met2drawing, x_y, snap(y_row + Y_N), x_y, hbus_y[f"wr{r}b"], 0.20)
            via_m1_m2(c, x_y, hbus_y[f"wr{r}b"])
        else:
            # Rise UP to channel above Row 2
            via_m1_m2(c, x_a, snap(y_row + 5.87))
            wire(c, LAYER.met2drawing, x_a, snap(y_row + 5.87), x_a, hbus_y[f"wr{r}"], 0.20)
            via_m1_m2(c, x_a, hbus_y[f"wr{r}"])
            via_m1_m2(c, x_y, snap(y_row + Y_P))
            wire(c, LAYER.met2drawing, x_y, snap(y_row + Y_P), x_y, hbus_y[f"wr{r}b"], 0.20)
            via_m1_m2(c, x_y, hbus_y[f"wr{r}b"])

    # 2 phase-clock inverters (Xi_sam in MR0 Row 1 flipped; Xi_shr in MR1 Row 1 flipped)
    for m, nm_in, nm_out in ((0, "sam", "samb"), (1, "shr", "shrb")):
        yb = snap(Y_ARR0 + m * MR_H)
        y_r1_vp = snap(yb + 11.20)
        y_r1_vn = snap(yb + 17.80)
        _copy_polys(c, t_inv, cx_inv, y_r1_vn, mirror_y=True)
        wire(c, LAYER.met1drawing, x_vp_l, y_r1_vn, -96.00, y_r1_vn, 0.44)
        via_m1_m3(c, -99.00, y_r1_vn)
        wire(c, LAYER.met1drawing, x_vp_l, y_r1_vp, -96.00, y_r1_vp, 0.44)
        via_m1_m2(c, x_vp_l, y_r1_vp)
        # Extend Gap 0-1 sam/samb or shr/shrb horizontal met1 left to cx_inv - 0.74
        y_in = gap_ctrl_ys[nm_in][m]
        y_out = gap_ctrl_ys[nm_out][m]
        wire(c, LAYER.met1drawing, -101.60, y_in, x_ctrl[nm_in], y_in, 0.20)
        wire(c, LAYER.met1drawing, -101.60, y_out, x_ctrl[nm_out], y_out, 0.20)
        # Drop DOWN from flipped inv (G_top at y_r1_vn - 5.87, P-drain at y_r1_vn - Y_P)
        x_a = cx_inv
        x_y = snap(cx_inv - 0.74)
        via_m1_m2(c, x_a, snap(y_r1_vn - 5.87))
        wire(c, LAYER.met2drawing, x_a, snap(y_r1_vn - 5.87), x_a, y_in, 0.20)
        via_m1_m2(c, x_a, y_in)
        via_m1_m2(c, x_y, snap(y_r1_vn - Y_P))
        wire(c, LAYER.met2drawing, x_y, snap(y_r1_vn - Y_P), x_y, y_out, 0.20)
        via_m1_m2(c, x_y, y_out)

    # 4. Bottom HV VEXT Periphery Strip (Y in [-46.0, -31.5]): Xls_vsel, Xvext_in, Xls_vg
    t_ls = build_ls_hv("t_ls_u", add_pins=False)
    t_vx = build_vext_in("t_vx_u", add_pins=False)
    cx_lsv, y_lsv = -32.00, -44.50
    cx_vin, y_vin =   0.00, -44.50
    cx_lsg, y_lsg = +32.00, -44.50
    _copy_polys(c, t_ls, cx_lsv, y_lsv)
    _copy_polys(c, t_vx, cx_vin, y_vin)
    _copy_polys(c, t_ls, cx_lsg, y_lsg)

    # Shared bottom VN rail at Y = -44.50 tied straight UP on met1 to comparator VN rail (-29.80) at X = -40, +42
    wire(c, LAYER.met1drawing, -42.00, -44.50, +44.00, -44.50, 0.50)
    for xv in (-40.00, +42.00):
        wire(c, LAYER.met1drawing, xv, -44.50, xv, col_meta["y_cmp_vn"], 0.44)

    # Shared VPA (3.3 V) horizontal M3 rail at Y = -33.10
    # Xls_vsel.vpa = (-32 + 3.80, -44.5 + 6.60) = (-28.20, -37.90)
    # Xvext_in.vpa = (-6.50, -44.5 + 11.40) = (-6.50, -33.10)
    # Xls_vg.vpa   = (+32 + 3.80, -44.5 + 6.60) = (+35.80, -37.90)
    y_vpa_bus = -33.10
    wire(c, LAYER.met3drawing, -28.20, y_vpa_bus, +35.80, y_vpa_bus, 0.44)
    via_m1_m3(c, -6.50, y_vpa_bus)
    for xvpa in (-28.20, +35.80):
        via_m1_m2(c, xvpa, -37.90)
        wire(c, LAYER.met2drawing, xvpa, -37.90, xvpa, y_vpa_bus, 0.36)
        via_m2_m3(c, xvpa, y_vpa_bus)

    # Shared VP (1.8 V) horizontal M3 rail at Y = -31.80 -> rises at Col 2 X_VP_SPINE (+47.70) into array VP!
    # Xls_vsel.vp = (-35.20, -37.90), Xvext_in.vp = (+5.80, -33.10), Xls_vg.vp = (+28.80, -37.90)
    y_vp_bus = -31.80
    x_vp_col2 = snap(COL_XS[2] + col_meta["x_vp_spine"])  # +47.70
    wire(c, LAYER.met3drawing, -35.20, y_vp_bus, x_vp_col2, y_vp_bus, 0.44)
    for xvp, yvp_src in ((-35.20, -37.90), (+5.80, -33.10), (+28.80, -37.90)):
        via_m1_m2(c, xvp, yvp_src)
        wire(c, LAYER.met2drawing, xvp, yvp_src, xvp, y_vp_bus, 0.34)
        via_m2_m3(c, xvp, y_vp_bus)
    via_m2_m3(c, x_vp_col2, y_vp_bus)
    wire(c, LAYER.met2drawing, x_vp_col2, y_vp_bus, x_vp_col2, col_meta["y_cmp_vp"], 0.40)

    # Also tie all 4 columns' VP together horizontally at Y = col_meta["y_cmp_vp"] (-8.00) on met1 across seams!
    # (Wait: compare occupies [-12.6,+12.6] in each col; at Y=-8.00 only compare VP exists -> safe to bridge!)
    for c_idx in range(3):
        x0_b = snap(COL_XS[c_idx] + col_meta["x_vp_spine"])
        x1_b = snap(COL_XS[c_idx + 1] - 12.60)
        wire(c, LAYER.met1drawing, x0_b, col_meta["y_cmp_vp"], x1_b, col_meta["y_cmp_vp"], 0.44)
    # Also bridge Col 0 compare VP (-72 - 12.60 = -84.60) left to x_vp_l (-101.70) so left periphery inverters share VP!
    wire(c, LAYER.met1drawing, x_vp_l, col_meta["y_cmp_vp"], snap(COL_XS[0] - 12.60), col_meta["y_cmp_vp"], 0.44)
    via_m1_m2(c, x_vp_l, col_meta["y_cmp_vp"])
    wire(c, LAYER.met2drawing, x_vp_l, col_meta["y_cmp_vp"], x_vp_l, Y_ARR0 + Y_VP, 0.36)

    # Connect `vsel_h`: Xls_vsel.y (-25.38) tapped at Y=-41.50 (1.32 um clear below y_g1 M2 at -39.88!)
    # -> met3 right to X=-10.50 -> step up to Xvext_in.en (-6.50, -40.375)
    y_vselh = snap(y_vin + 2.60 + 1.525)  # -40.375 (mn G_top in vext_in)
    y_tap_h = -41.50
    via_m1_m3(c, snap(cx_lsv + 6.62), y_tap_h)
    wire(c, LAYER.met3drawing, snap(cx_lsv + 6.62), y_tap_h, -10.50, y_tap_h, 0.34)
    wire(c, LAYER.met3drawing, -10.50, y_tap_h, -10.50, y_vselh, 0.34)
    wire(c, LAYER.met3drawing, -10.50, y_vselh, -6.50, y_vselh, 0.34)
    wire(c, LAYER.met1drawing, -6.50, y_vselh, -6.50, snap(y_vselh + 0.08), 0.22)
    via_m1_m3(c, -6.50, snap(y_vselh + 0.08))
    wire(c, LAYER.met3drawing, -6.50, y_vselh, -6.50, snap(y_vselh + 0.08), 0.34)

    # Connect `vsel_hb`: Xls_vsel.yb (-31.02) tapped at Y=-39.35 (1.23 um below vpa at -37.90, 0.91 um left of y_g1!)
    # -> met3 right to X=-12.00 -> step up to Xvext_in.enb (-6.50, -37.87)
    y_vselhb = snap(y_vin + 8.20 - 1.57)  # -37.87 (mp G_bot in vext_in)
    y_tap_hb = -39.35
    via_m1_m3(c, snap(cx_lsv + 0.98), y_tap_hb)
    wire(c, LAYER.met3drawing, snap(cx_lsv + 0.98), y_tap_hb, -12.00, y_tap_hb, 0.34)
    wire(c, LAYER.met3drawing, -12.00, y_tap_hb, -12.00, y_vselhb, 0.34)
    wire(c, LAYER.met3drawing, -12.00, y_vselhb, -6.50, y_vselhb, 0.34)
    wire(c, LAYER.met1drawing, -6.50, y_vselhb, -6.50, snap(y_vselhb - 0.08), 0.22)
    via_m1_m3(c, -6.50, snap(y_vselhb - 0.08))
    wire(c, LAYER.met3drawing, -6.50, y_vselhb, -6.50, snap(y_vselhb - 0.08), 0.34)

    # Connect `vxi`: Xvext_in.core (+5.80, -39.10, met2) -> UP on MET4 through empty Col 1|2 seam to Y = -1.00 (vxi M3 bus)!
    # Note: Xvext_in.core is at (+5.80, -39.10), right inside the empty [-11, +11] seam between Col 1 and Col 2!
    via_m2_m3(c, +5.80, -39.10)
    via_m3_m4(c, +5.80, -39.10)
    wire(c, LAYER.met4drawing, +5.80, -39.10, +5.80, col_meta["y_vxi"], 0.40)
    via_m3_m4(c, +5.80, col_meta["y_vxi"])

    # Connect `vg_h`: Xls_vg.y (+32 + 6.62 = +38.62, -39.35) -> UP on MET4 via empty Col 2|3 seam (X=+45.50) to Y=-2.00 (vg_h M3 bus)!
    via_m1_m4(c, snap(cx_lsg + 6.62), -39.35)
    wire(c, LAYER.met4drawing, snap(cx_lsg + 6.62), -39.35, +45.50, -39.35, 0.38)
    wire(c, LAYER.met4drawing, +45.50, -39.35, +45.50, col_meta["y_vgh"], 0.38)
    via_m3_m4(c, +45.50, col_meta["y_vgh"])

    # 5. Top-level pins matching exact names in `analog/acim_array.spice`!
    pin_locs: dict[str, tuple[float, float, str]] = {}

    def put_pin(nm: str, x: float, y: float, metal: str, size: float = 0.30):
        pin_locs[nm] = (snap(x), snap(y), metal)
        if add_pins:
            add_pin(c, nm, x, y, metal=metal, size=size)

    put_pin("vp", x_vp_col2, y_vp_bus, "met3", 0.44)
    put_pin("vn", 0.0, -44.50, "met1", 0.44)
    put_pin("vpa", -6.50, y_vpa_bus, "met3", 0.44)
    put_pin("vext", -8.70, -39.10, "met2", 0.36)
    put_pin("vsel", snap(cx_lsv - 3.20), snap(y_lsv + 2.55), "met1", 0.24)
    put_pin("vg", snap(cx_lsg - 3.20), snap(y_lsg + 2.55), "met1", 0.24)
    put_pin("ev", -95.50, col_meta["y_ev"], "met3", 0.34)
    put_pin("sam", -101.40, gap_ctrl_ys["sam"][0], "met1", 0.20)
    put_pin("shr", -101.40, gap_ctrl_ys["shr"][1], "met1", 0.20)

    for nm in [f"x{r}" for r in range(8)] + [f"wr{r}" for r in range(8)] + [f"coarse{i}" for i in range(7)] + [f"fine{i}" for i in range(4)]:
        put_pin(nm, -101.40, hbus_y[nm], "met1", 0.18)

    for col, xc in enumerate(COL_XS):
        dx_d, y_d = col_meta["pin_d"]
        put_pin(f"d{col}", xc + dx_d, y_d, "met2", 0.22)
        dx_y, y_y = col_meta["pin_y"]
        put_pin(f"y{col}", xc + dx_y, y_y, "met4", 0.36)
        for row in range(8):
            dx_q, y_q = col_meta["pin_qs"][row]
            put_pin(f"q{row * 4 + col}", xc + dx_q, y_q, "met2", 0.22)

    return c, dict(pin_locs=pin_locs, col_meta=col_meta)


def emit_ref_array_spice(path: Path) -> None:
    """Emit `analog/cells.spice` + `analog/acim_array.spice` with explicit sample_cap_4/1 for Netgen LVS."""
    root = Path(__file__).resolve().parents[2]
    cells_sp = (root / "analog/cells.spice").read_text()
    arr_sp = (root / "analog/acim_array.spice").read_text()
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
    arr_sp = arr_sp.replace("sample_cap size=4", "sample_cap_4").replace("sample_cap size=1", "sample_cap_1")
    path.write_text(cells_sp + "\n" + extra + "\n" + arr_sp)


if __name__ == "__main__":
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("build/layout/array")
    out_dir.mkdir(parents=True, exist_ok=True)
    comp, _ = build_acim_array("acim_array", add_pins=True)
    gds = out_dir / "acim_array.gds"
    comp.write_gds(gds)
    emit_ref_array_spice(out_dir / "ref_array.spice")
    bb = comp.dbbox()
    print(f"acim_array: {bb.width():.2f} x {bb.height():.2f} um = {bb.width()*bb.height():.1f} um^2 -> {gds}")
