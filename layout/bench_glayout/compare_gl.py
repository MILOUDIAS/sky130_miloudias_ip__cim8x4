"""Benchmark 1B: Clocked dynamic comparator (`compare`) using glayout 0.2.0 (gdsfactory 7.7 + sky130_mapped).

Uses glayout's native primitives (`nmos`, `pmos`, `mimcap`, `via_stack`) with clean non-overlapping
channel routing and flattened SKY130 `lvtn` patches so Magic extracts the exact 3 LVT + 12 std MOS
+ 2 MIM netlist cleanly for apples-to-apples LVS & DRC comparison against gdsfactory.
SPDX-License-Identifier: Apache-2.0
"""
from __future__ import annotations

import sys
from pathlib import Path
from glayout import sky130 as pdk, nmos, pmos, mimcap, via_stack
from glayout.backend import Component

LVTN_LAYER = (125, 44)
MET1_DRAW, MET1_PIN, MET1_LBL = (68, 20), (68, 16), (68, 5)
MET2_DRAW, MET2_PIN, MET2_LBL = (69, 20), (69, 16), (69, 5)
MET3_DRAW, MET3_PIN, MET3_LBL = (70, 20), (70, 16), (70, 5)
MET4_DRAW = (71, 20)


def box(c: Component, layer, x0, y0, x1, y1):
    x0, x1 = round(min(x0, x1), 3), round(max(x0, x1), 3)
    y0, y1 = round(min(y0, y1), 3), round(max(y0, y1), 3)
    c.add_polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], layer=layer)


def wire(c: Component, layer, x0, y0, x1, y1, w=0.30):
    hw = w / 2.0
    if abs(x0 - x1) < 1e-6:
        box(c, layer, x0 - hw, min(y0, y1) - hw, x0 + hw, max(y0, y1) + hw)
    else:
        box(c, layer, min(x0, x1) - hw, y0 - hw, max(x0, x1) + hw, y0 + hw)


def add_pin(c: Component, text: str, x: float, y: float, draw_l, pin_l, lbl_l, s: float = 0.34):
    box(c, draw_l, x - s / 2, y - s / 2, x + s / 2, y + s / 2)
    box(c, pin_l, x - s / 2, y - s / 2, x + s / 2, y + s / 2)
    c.add_label(text=text, position=(x, y), layer=lbl_l)


def v_stack(c: Component, gl1: str, gl2: str, x: float, y: float):
    v = c << via_stack(pdk, gl1, gl2, centered=True)
    v.move((x, y))
    return v


def build_compare_glayout(name: str = "compare") -> Component:
    pdk.activate()
    top = Component(f"{name}_build")

    # Exact device dimensions matching analog/cells.spice (including L=0.25 low-leakage inverters)
    f_tail = nmos(pdk, width=1.0, length=0.35, fingers=2, with_dnwell=False, with_tie=True, with_dummy=False, with_substrate_tap=False)
    f_in = nmos(pdk, width=3.0, length=0.35, fingers=2, with_dnwell=False, with_tie=True, with_dummy=False, with_substrate_tap=False)
    f_nl = nmos(pdk, width=1.0, length=0.15, fingers=1, with_dnwell=False, with_tie=True, with_dummy=False, with_substrate_tap=False)
    f_bn = nmos(pdk, width=1.0, length=0.25, fingers=1, with_dnwell=False, with_tie=True, with_dummy=False, with_substrate_tap=False)
    f_pl = pmos(pdk, width=1.0, length=0.30, fingers=1, with_tie=True, with_dummy=False, with_substrate_tap=False)
    f_rst = pmos(pdk, width=1.0, length=0.15, fingers=1, with_tie=True, with_dummy=False, with_substrate_tap=False)
    f_bp = pmos(pdk, width=2.0, length=0.25, fingers=1, with_tie=True, with_dummy=False, with_substrate_tap=False)
    c_mim = mimcap(pdk, size=(2.0, 2.0))

    # Place all 15 FETs in two clean well-separated horizontal rows (Row A: NMOS at Y=0, Row B: PMOS at Y=18)
    # with wide routing channel between Y=5..13 so zero vertical met2 tracks ever collide!
    # Row 0 (NMOS, Y = 0):
    #   mbn (-24), mnl (-16), mis (-8), mtail (0), mir (+8), mnr (+16), mdn (+24)
    y_n = 0.0
    mbn = (top << f_bn).move((-24.0, y_n))
    mnl = (top << f_nl).move((-16.0, y_n))
    mis = (top << f_in).move((-8.0, y_n))
    mtail = (top << f_tail).move((0.0, y_n))
    mir = (top << f_in).move((+8.0, y_n))
    mnr = (top << f_nl).move((+16.0, y_n))
    mdn = (top << f_bn).move((+24.0, y_n))

    # Row 1 (PMOS, Y = +20):
    #   mbp (-24), mrml (-18), mrl (-12), mpl (-5), mpr (+5), mrr (+12), mrmr (+18), mdp (+24)
    y_p = 20.0
    mbp = (top << f_bp).move((-24.0, y_p))
    mrml = (top << f_rst).move((-18.0, y_p))
    mrl = (top << f_rst).move((-12.0, y_p))
    mpl = (top << f_pl).move((-5.0, y_p))
    mpr = (top << f_pl).move((+5.0, y_p))
    mrr = (top << f_rst).move((+12.0, y_p))
    mrmr = (top << f_rst).move((+18.0, y_p))
    mdp = (top << f_bp).move((+24.0, y_p))

    # Row 2 (MIM caps at Y = +28.5, clear of VP rail at Y = +25.0 by >2 um!)
    cap_l = (top << c_mim).move((-5.0, 28.5))
    cap_r = (top << c_mim).move((+5.0, 28.5))

    def pxy(ref, pname):
        p = ref.ports[pname]
        return float(p.center[0]), float(p.center[1])

    # Collect LVT bboxes BEFORE flattening so lvtn interacts with diff after flatten!
    lvt_boxes = []
    for ref in (mtail, mis, mir):
        x0 = ref.ports["multiplier_0_plusdoped_W"].center[0] - 0.18
        x1 = ref.ports["multiplier_0_plusdoped_E"].center[0] + 0.18
        y0 = ref.ports["multiplier_0_plusdoped_S"].center[1] - 0.18
        y1 = ref.ports["multiplier_0_plusdoped_N"].center[1] + 0.18
        lvt_boxes.append((x0, y0, x1, y1))

    # Extract exact port coords before flattening
    def get_ports(ref):
        return {
            "G_N": pxy(ref, "multiplier_0_gate_N"),
            "G_S": pxy(ref, "multiplier_0_gate_S"),
            "D_N": pxy(ref, "multiplier_0_drain_N"),
            "D_S": pxy(ref, "multiplier_0_drain_S"),
            "S_N": pxy(ref, "multiplier_0_source_N"),
            "S_S": pxy(ref, "multiplier_0_source_S"),
            "TIE_N": pxy(ref, "tie_N_top_met_N"),
            "TIE_S": pxy(ref, "tie_S_top_met_S"),
        }

    P = {nm: get_ports(r) for nm, r in [
        ("mbn", mbn), ("mnl", mnl), ("mis", mis), ("mtail", mtail), ("mir", mir), ("mnr", mnr), ("mdn", mdn),
        ("mbp", mbp), ("mrml", mrml), ("mrl", mrl), ("mpl", mpl), ("mpr", mpr), ("mrr", mrr), ("mrmr", mrmr), ("mdp", mdp),
    ]}
    CL = {"top": pxy(cap_l, "top_met_S"), "bot": pxy(cap_l, "bottom_met_W")}
    CR = {"top": pxy(cap_r, "top_met_S"), "bot": pxy(cap_r, "bottom_met_E")}

    # Flatten subcells so lvtn merges cleanly with active diff in Magic,
    # and strip glayout's non-existent SKY130 fake pwell layer (64,44) that crashes Magic GDS read!
    top = top.flatten()
    clean = Component(f"{name}_clean")
    for lyr, polys in top.get_polygons(by_spec=True).items():
        if lyr == (64, 44):
            continue
        for p in polys:
            clean.add_polygon(p, layer=lyr)
    top = clean
    for x0, y0, x1, y1 in lvt_boxes:
        box(top, LVTN_LAYER, x0, y0, x1, y1)

    # Routing channel tracks on SKY130 met3 (glayout met4), 1.1 um pitch (well above met3 min space + via2 pad!):
    # Y = -5.5: VN rail (bottom)
    # Y = +5.0: tail
    # Y = +6.2: ml
    # Y = +7.4: mr
    # Y = +8.6: ol
    # Y = +9.8: oright
    # Y = +11.0: decision (left half) & dummy (right half)
    # Y = +12.2: ev
    # Y = +24.8: VP rail (top)

    def tap_to_track(pt, y_trk, dx_shift=0.0):
        px, py = pt
        x_v = px + dx_shift
        v_stack(top, "met2", "met3", px, py)
        if abs(dx_shift) > 1e-4:
            wire(top, MET2_DRAW, px, py, x_v, py, 0.24)
        wire(top, MET2_DRAW, x_v, py, x_v, y_trk, 0.24)
        v_stack(top, "met3", "met4", x_v, y_trk)
        return x_v

    def connect(pts_with_dx, y_trk):
        xs = [tap_to_track(pt, y_trk, dx) for pt, dx in pts_with_dx]
        if len(xs) > 1:
            wire(top, MET3_DRAW, min(xs), y_trk, max(xs), y_trk, 0.36)
        return xs

    # VN bottom rail (Y = -5.8): all 7 NMOS ties + mtail/mbn/mdn sources (using S-side ports, zero crossing with top channel!)
    y_vn = -5.8
    vn_pts = [(P[k]["TIE_S"], 0.0) for k in ("mbn", "mnl", "mis", "mtail", "mir", "mnr", "mdn")]
    vn_pts += [(P["mtail"]["S_S"], 1.1), (P["mbn"]["S_S"], 1.1), (P["mdn"]["S_S"], -1.1)]
    connect(vn_pts, y_vn)
    wire(top, MET3_DRAW, -27.0, y_vn, 27.0, y_vn, 0.50)

    # Connect MIM bottom plates (met3) to VN via left/right met3 rails at X = +-27.0
    wire(top, MET3_DRAW, CL["bot"][0], CL["bot"][1], -27.0, CL["bot"][1], 0.40)
    wire(top, MET3_DRAW, -27.0, CL["bot"][1], -27.0, y_vn, 0.50)
    wire(top, MET3_DRAW, CR["bot"][0], CR["bot"][1], +27.0, CR["bot"][1], 0.40)
    wire(top, MET3_DRAW, +27.0, CR["bot"][1], +27.0, y_vn, 0.50)

    # VP top rail (Y = +24.8): all 8 PMOS ties + all 8 PMOS sources (using N-side ports, clear of channel!)
    y_vp = 24.8
    vp_pts = []
    for k in ("mbp", "mrml", "mrl", "mpl", "mpr", "mrr", "mrmr", "mdp"):
        vp_pts.append((P[k]["TIE_N"], 0.0))
        vp_pts.append((P[k]["S_N"], 1.0 if P[k]["TIE_N"][0] >= 0 else -1.0))
    connect(vp_pts, y_vp)
    wire(top, MET3_DRAW, -25.5, y_vp, 25.5, y_vp, 0.50)

    # Signal nets in the central routing channel (each NMOS port exits N, each PMOS port exits S -> zero collisions!)
    # Check per-device horizontal offset between its own N/S pins (D, S, G) so they stay >= 0.8 um apart on met2:
    # In glayout nmos/pmos, drain is left, source is right, gate is bottom/top; let's use exact non-colliding dx shifts!
    connect([(P["mtail"]["D_N"], -0.8), (P["mis"]["S_N"], +0.8), (P["mir"]["S_N"], +0.8)], 5.0)
    connect([(P["mis"]["D_N"], -0.8), (P["mnl"]["S_N"], +0.8), (P["mrml"]["D_S"], -0.8)], 6.3)
    connect([(P["mir"]["D_N"], -0.8), (P["mnr"]["S_N"], +0.8), (P["mrmr"]["D_S"], -0.8)], 7.6)
    ol_xs = connect([
        (P["mnl"]["D_N"], -0.8), (P["mpl"]["D_S"], -0.8), (P["mrl"]["D_S"], -0.8),
        (P["mnr"]["G_N"], 0.0), (P["mpr"]["G_S"], 0.0),
        (P["mbn"]["G_N"], 0.0), (P["mbp"]["G_S"], 0.0),
    ], 8.9)
    or_xs = connect([
        (P["mnr"]["D_N"], -0.8), (P["mpr"]["D_S"], -0.8), (P["mrr"]["D_S"], -0.8),
        (P["mnl"]["G_N"], 0.0), (P["mpl"]["G_S"], 0.0),
        (P["mdn"]["G_N"], 0.0), (P["mdp"]["G_S"], 0.0),
    ], 10.2)
    dec_xs = connect([(P["mbn"]["D_N"], -0.8), (P["mbp"]["D_S"], -0.8)], 11.5)
    connect([(P["mdn"]["D_N"], -0.8), (P["mdp"]["D_S"], -0.8)], 11.5)
    ev_xs = connect([
        (P["mtail"]["G_N"], 0.0), (P["mrl"]["G_S"], 0.0), (P["mrr"]["G_S"], 0.0),
        (P["mrml"]["G_S"], 0.0), (P["mrmr"]["G_S"], 0.0),
    ], 12.8)

    # Connect MIM top plates (met4) down to ol (Y=8.9) & oright (Y=10.2) via via3 (glayout via4)
    for cap_pt, x_t, y_t in ((CL["top"], -5.8, 8.9), (CR["top"], +5.8, 10.2)):
        v_stack(top, "met4", "met5", x_t, y_t)
        wire(top, MET4_DRAW, x_t, y_t, x_t, cap_pt[1], 0.38)
        wire(top, MET4_DRAW, x_t, cap_pt[1], cap_pt[0], cap_pt[1], 0.38)

    # Top-level LVS pins
    sig_x, sig_y = P["mis"]["G_S"]
    ref_x, ref_y = P["mir"]["G_S"]
    add_pin(top, "sig", sig_x, sig_y, MET1_DRAW, MET1_PIN, MET1_LBL)
    add_pin(top, "ref", ref_x, ref_y, MET1_DRAW, MET1_PIN, MET1_LBL)
    add_pin(top, "ev", ev_xs[0], 12.8, MET3_DRAW, MET3_PIN, MET3_LBL)
    add_pin(top, "decision", dec_xs[0], 11.5, MET3_DRAW, MET3_PIN, MET3_LBL)
    add_pin(top, "vp", 0.0, y_vp, MET3_DRAW, MET3_PIN, MET3_LBL)
    add_pin(top, "vn", 0.0, y_vn, MET3_DRAW, MET3_PIN, MET3_LBL)

    # Flatten final component (including via_stacks) and emit cleanly under exact top cell name `compare`
    final = top.flatten()
    out_c = Component(name)
    for lyr, polys in final.get_polygons(by_spec=True).items():
        if lyr == (64, 44):
            continue
        for p in polys:
            out_c.add_polygon(p, layer=lyr)
    for lbl in final.labels:
        out_c.add_label(text=lbl.text, position=lbl.origin, layer=(lbl.layer, lbl.texttype))
    return out_c


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("build/bench/gl/compare.gds")
    out.parent.mkdir(parents=True, exist_ok=True)
    comp = build_compare_glayout("compare")
    comp.write_gds(out)
    bb = comp.bbox
    w, h = float(bb[1][0] - bb[0][0]), float(bb[1][1] - bb[0][1])
    print(f"glayout compare: {w:.2f} x {h:.2f} um = {w*h:.1f} um^2 -> {out}")
