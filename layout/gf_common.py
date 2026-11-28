"""Reusable SKY130A gdsfactory 9.x layout primitives, via stacks, tap bars, and orthogonal routing.
SPDX-License-Identifier: Apache-2.0
"""
from __future__ import annotations

from math import floor
import gdsfactory as gf
import sky130
from sky130.layers import LAYER

sky130.PDK.activate()


def snap(val: float, grid: float = 0.005) -> float:
    return round(val / grid) * grid


def rect(c: gf.Component, layer, x0: float, y0: float, x1: float, y1: float) -> None:
    x0, y0, x1, y1 = snap(min(x0, x1)), snap(min(y0, y1)), snap(max(x0, x1)), snap(max(y0, y1))
    if x1 - x0 < 0.004 or y1 - y0 < 0.004:
        return
    c.add_polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], layer=layer)


def wire(c: gf.Component, layer, x0: float, y0: float, x1: float, y1: float, width: float) -> None:
    """Draw a Manhattan metal segment (horizontal or vertical) with half-width end extensions."""
    hw = width / 2.0
    if abs(x0 - x1) < 1e-6:
        rect(c, layer, x0 - hw, min(y0, y1) - hw, x0 + hw, max(y0, y1) + hw)
    elif abs(y0 - y1) < 1e-6:
        rect(c, layer, min(x0, x1) - hw, y0 - hw, max(x0, x1) + hw, y0 + hw)
    else:
        raise ValueError(f"Non-Manhattan wire: ({x0},{y0}) -> ({x1},{y1})")


def poly_path(c: gf.Component, layer, pts: list[tuple[float, float]], width: float) -> None:
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if abs(x0 - x1) > 1e-6 or abs(y0 - y1) > 1e-6:
            wire(c, layer, x0, y0, x1, y1, width)


def via_m1_m2(c: gf.Component, x: float, y: float, nx: int = 1, ny: int = 1) -> None:
    """DRC-clean SKY130A met1 -> via -> met2 stack centered at (x, y)."""
    x, y = snap(x), snap(y)
    vs, vp = 0.15, 0.32
    aw = (nx - 1) * vp + vs
    ah = (ny - 1) * vp + vs
    for ix in range(nx):
        for iy in range(ny):
            vx = x - aw / 2 + ix * vp
            vy = y - ah / 2 + iy * vp
            rect(c, LAYER.viadrawing, vx, vy, vx + vs, vy + vs)
    # Met1 & Met2 pads satisfy 0.085 enc + min area (>= 0.083 um^2 -> 0.34x0.34 = 0.1156)
    px = max(aw / 2 + 0.095, 0.17)
    py = max(ah / 2 + 0.095, 0.17)
    rect(c, LAYER.met1drawing, x - px, y - py, x + px, y + py)
    rect(c, LAYER.met2drawing, x - px, y - py, x + px, y + py)


def via_m2_m3(c: gf.Component, x: float, y: float, nx: int = 1, ny: int = 1) -> None:
    """DRC-clean SKY130A met2 -> via2 -> met3 stack centered at (x, y)."""
    x, y = snap(x), snap(y)
    vs, vp = 0.20, 0.40
    aw = (nx - 1) * vp + vs
    ah = (ny - 1) * vp + vs
    for ix in range(nx):
        for iy in range(ny):
            vx = x - aw / 2 + ix * vp
            vy = y - ah / 2 + iy * vp
            rect(c, LAYER.via2drawing, vx, vy, vx + vs, vy + vs)
    p2x = max(aw / 2 + 0.09, 0.19)
    p2y = max(ah / 2 + 0.09, 0.19)
    # Met3 min area = 0.240 um^2 -> 0.50 x 0.50 = 0.25 um^2
    p3x = max(aw / 2 + 0.085, 0.25)
    p3y = max(ah / 2 + 0.085, 0.25)
    rect(c, LAYER.met2drawing, x - p2x, y - p2y, x + p2x, y + p2y)
    rect(c, LAYER.met3drawing, x - p3x, y - p3y, x + p3x, y + p3y)


def via_m3_m4(c: gf.Component, x: float, y: float, nx: int = 1, ny: int = 1) -> None:
    """DRC-clean SKY130A met3 -> via3 -> met4 stack centered at (x, y)."""
    x, y = snap(x), snap(y)
    vs, vp = 0.20, 0.40
    aw = (nx - 1) * vp + vs
    ah = (ny - 1) * vp + vs
    for ix in range(nx):
        for iy in range(ny):
            vx = x - aw / 2 + ix * vp
            vy = y - ah / 2 + iy * vp
            rect(c, LAYER.via3drawing, vx, vy, vx + vs, vy + vs)
    px = max(aw / 2 + 0.10, 0.26)
    py = max(ah / 2 + 0.10, 0.26)
    rect(c, LAYER.met3drawing, x - px, y - py, x + px, y + py)
    rect(c, LAYER.met4drawing, x - px, y - py, x + px, y + py)


def via_m1_m3(c: gf.Component, x: float, y: float) -> None:
    via_m1_m2(c, x, y)
    via_m2_m3(c, x, y)


def via_m1_m4(c: gf.Component, x: float, y: float) -> None:
    via_m1_m2(c, x, y)
    via_m2_m3(c, x, y)
    via_m3_m4(c, x, y)


def add_pin(c: gf.Component, name: str, x: float, y: float, metal: str = "met2", size: float = 0.30) -> None:
    """Add a SKY130A metal pin box + label for Magic/KLayout LVS port extraction."""
    x, y = snap(x), snap(y)
    hs = size / 2.0
    draw_l = getattr(LAYER, f"{metal}drawing")
    pin_l = getattr(LAYER, f"{metal}pin")
    lbl_l = getattr(LAYER, f"{metal}label")
    rect(c, draw_l, x - hs, y - hs, x + hs, y + hs)
    rect(c, pin_l, x - hs, y - hs, x + hs, y + hs)
    c.add_label(text=name, position=(x, y), layer=lbl_l)


def tap_bar(
    c: gf.Component,
    x0: float,
    x1: float,
    yc: float,
    kind: str = "ptap",
    rail_w: float = 0.42,
    add_nwell: bool = True,
    add_hvi: bool = False,
) -> None:
    """Draw a continuous DRC-clean P+ substrate tap (ptap) or N+ well tap (ntap) with met1 power rail."""
    x0, x1, yc = snap(min(x0, x1)), snap(max(x0, x1)), snap(yc)
    tap_h = 0.42  # >= 0.17 + 2*0.125 satisfies licon.7 (0.12 um overlap in one direction)
    rect(c, LAYER.tapdrawing, x0, yc - tap_h / 2, x1, yc + tap_h / 2)
    imp = LAYER.psdmdrawing if kind == "ptap" else LAYER.nsdmdrawing
    rect(c, imp, x0 - 0.13, yc - tap_h / 2 - 0.13, x1 + 0.13, yc + tap_h / 2 + 0.13)
    if kind == "ntap" and add_nwell:
        nw_enc = 0.34 if add_hvi else 0.18
        rect(c, LAYER.nwelldrawing, x0 - nw_enc, yc - tap_h / 2 - nw_enc, x1 + nw_enc, yc + tap_h / 2 + nw_enc)
    if add_hvi:
        rect(c, LAYER.hvidrawing, x0 - 0.34, yc - tap_h / 2 - 0.34, x1 + 0.34, yc + tap_h / 2 + 0.34)
    rect(c, LAYER.li1drawing, x0, yc - 0.17 / 2, x1, yc + 0.17 / 2)
    rect(c, LAYER.met1drawing, x0, yc - rail_w / 2, x1, yc + rail_w / 2)
    # Licon (0.17, pitch 0.34) and mcon (0.17, pitch 0.36) arrays
    for lyr, pitch, enc in ((LAYER.licon1drawing, 0.34, 0.14), (LAYER.mcondrawing, 0.36, 0.14)):
        avail = (x1 - x0) - 2 * enc
        if avail >= 0.17:
            n = 1 + floor((avail - 0.17) / pitch + 1e-9)
            aw = (n - 1) * pitch + 0.17
            sx = (x0 + x1) / 2 - aw / 2
            for i in range(n):
                cx = sx + i * pitch
                rect(c, lyr, cx, yc - 0.085, cx + 0.17, yc + 0.085)


def place_diode(
    c: gf.Component,
    kind: str,
    cx: float,
    cy: float,
    w: float = 2.0,
    l: float = 2.0,
    add_nwell: bool = True,
) -> dict:
    """Draw a DRC-clean SKY130A 05v5 diode (`pw2nd` = N+/P-sub, `pd2nw` = P+/N-well) of exact area w*l."""
    cx, cy = snap(cx), snap(cy)
    hw, hl = snap(w / 2.0), snap(l / 2.0)
    rect(c, LAYER.diffdrawing, cx - hw, cy - hl, cx + hw, cy + hl)
    rect(c, LAYER.areaiddiode, cx - hw, cy - hl, cx + hw, cy + hl)
    imp = LAYER.nsdmdrawing if kind == "pw2nd" else LAYER.psdmdrawing
    rect(c, imp, cx - hw - 0.13, cy - hl - 0.13, cx + hw + 0.13, cy + hl + 0.13)
    if kind == "pd2nw" and add_nwell:
        rect(c, LAYER.nwelldrawing, cx - hw - 0.20, cy - hl - 0.20, cx + hw + 0.20, cy + hl + 0.20)
    # Full li1 and met1 plates with clean licon (0.17/0.34) and mcon (0.17/0.36) arrays
    rect(c, LAYER.li1drawing, cx - hw, cy - hl, cx + hw, cy + hl)
    rect(c, LAYER.met1drawing, cx - hw, cy - hl, cx + hw, cy + hl)
    for lyr, pitch, enc in ((LAYER.licon1drawing, 0.34, 0.10), (LAYER.mcondrawing, 0.36, 0.12)):
        nx = max(1, 1 + floor((w - 2 * enc - 0.17) / pitch + 1e-9))
        ny = max(1, 1 + floor((l - 2 * enc - 0.17) / pitch + 1e-9))
        aw = (nx - 1) * pitch + 0.17
        ah = (ny - 1) * pitch + 0.17
        ox, oy = cx - aw / 2.0, cy - ah / 2.0
        for ix in range(nx):
            for iy in range(ny):
                rect(c, lyr, ox + ix * pitch, oy + iy * pitch, ox + ix * pitch + 0.17, oy + iy * pitch + 0.17)
    return dict(center=(cx, cy), xmin=cx - hw, xmax=cx + hw, ymin=cy - hl, ymax=cy + hl)


def place_res_high_po(
    c: gf.Component,
    cx: float,
    cy: float,
    res_width: float = 1.41,
    res_length: float = 4.0,
) -> dict:
    """Place Magic-parity sky130_fd_pr__res_high_po (default W=1.41, L=4.0 for 0 Magic rpm.1 & 0 KLayout DRC)."""
    cx, cy = snap(cx), snap(cy)
    raw = sky130.PDK.cells["sky130_fd_pr__res_high_po"](res_width=res_width, res_length=res_length)
    for lyr, plist in raw.get_polygons_points(by="tuple").items():
        if lyr in (LAYER.prBoundaryboundary, LAYER.li1label, LAYER.met1label, LAYER.polylabel):
            continue
        for pts in plist:
            c.add_polygon([(snap(cx + float(px)), snap(cy + float(py))) for px, py in pts], layer=lyr)
    poly_half = snap(res_length / 2.0 + 2.080)
    m1_inner = snap(res_length / 2.0 - 0.055)
    m1_outer = snap(poly_half - 0.030)
    term_dy = snap((m1_inner + m1_outer) / 2.0)
    # Guard ring bottom bar center (li1 + tap)
    gr_y = snap(-(poly_half + 0.480 + 0.085))
    # Add met1 + mcon tap on bottom guard ring bar for easy VN connection
    rect(c, LAYER.met1drawing, cx - 0.45, cy + gr_y - 0.17, cx + 0.45, cy + gr_y + 0.17)
    rect(c, LAYER.li1drawing, cx - 0.45, cy + gr_y - 0.11, cx + 0.45, cy + gr_y + 0.11)
    for dx in (-0.18, +0.18):
        rect(c, LAYER.mcondrawing, cx + dx - 0.085, cy + gr_y - 0.085, cx + dx + 0.085, cy + gr_y + 0.085)
    return dict(
        R1=(cx, snap(cy + term_dy)),
        R2=(cx, snap(cy - term_dy)),
        SUB=(cx, snap(cy + gr_y)),
        xmin=snap(cx + raw.xmin), xmax=snap(cx + raw.xmax),
        ymin=snap(cy + raw.ymin), ymax=snap(cy + raw.ymax),
    )


def place_mos(
    c: gf.Component,
    cell_name: str,
    w: float,
    l: float,
    cx: float,
    cy: float,
    nf: int = 1,
    mirror_x: bool = False,
    strap_multi: bool = True,
) -> dict:
    """Place a Magic-parity sky130 MOSFET (without internal text labels) and return exact met1 terminal coords.

    For nf == 1: D is left (-dx), S is right (+dx) [swapped if mirror_x]; G has top & bot met1 pads.
    For nf == 2: outer S/D strips (-pitch, +pitch) are strapped as D (or S) and center (0) as S (or D).
    Note: `w` is PER-FINGER width (total W = w * nf).
    """
    cx, cy = snap(cx), snap(cy)
    raw = sky130.PDK.cells[cell_name](gate_width=w, gate_length=l, nf=nf, guard_ring=False)
    # Copy polygons ONLY (strip internal D/S/G labels so Magic doesn't collide across instances!)
    polys = raw.get_polygons_points(by="tuple")
    sgn = -1.0 if mirror_x else 1.0
    for lyr, plist in polys.items():
        # Skip prBoundary/labels; keep all physical mask layers
        if lyr in (LAYER.prBoundaryboundary, LAYER.li1label, LAYER.met1label, LAYER.polylabel):
            continue
        for pts in plist:
            transformed = [(snap(cx + sgn * float(px)), snap(cy + float(py))) for px, py in pts]
            c.add_polygon(transformed, layer=lyr)

    is_pmos = "pfet" in cell_name
    hw = w / 2.0
    hl = l / 2.0
    gate_to_polycont = 0.32 if is_pmos else 0.275
    g_top_y = snap(cy + hw + gate_to_polycont)
    g_bot_y = snap(cy - hw - gate_to_polycont)

    if nf == 1:
        dx = hl + 0.145
        d_x = snap(cx - sgn * dx)
        s_x = snap(cx + sgn * dx)
        g_xs = [cx]
        sd_xs = [d_x, s_x]
        # Ensure top & bottom gate met1 pads satisfy KLayout m1.6 min area (>= 0.083 um^2 -> 0.37 x 0.24 = 0.0888)
        for gy in (g_top_y, g_bot_y):
            rect(c, LAYER.met1drawing, cx - 0.185, gy - 0.12, cx + 0.185, gy + 0.12)
        return dict(
            D=(d_x, cy), S=(s_x, cy),
            G_top=(cx, g_top_y), G_bot=(cx, g_bot_y),
            G_xs=g_xs, SD_xs=sd_xs,
            xmin=snap(cx + raw.xmin), xmax=snap(cx + raw.xmax),
            ymin=snap(cy + raw.ymin), ymax=snap(cy + raw.ymax),
        )
    else:
        shared_g2c = max(0.145, 0.17 / 2 + 0.08) if l < 0.17 else 0.145
        pitch = max(l + 2 * shared_g2c, 0.48)
        g_xs = [snap(cx + sgn * (-((nf - 1) / 2.0) * pitch + i * pitch)) for i in range(nf)]
        sd_xs = [snap(cx + sgn * (-(nf / 2.0) * pitch + i * pitch)) for i in range(nf + 1)]
        # Strap gates on top and bottom met1 (all fingers have top & bot pads when L >= 0.26)
        if strap_multi:
            if l >= 0.26:
                wire(c, LAYER.met1drawing, min(g_xs), g_top_y, max(g_xs), g_top_y, 0.23)
                wire(c, LAYER.met1drawing, min(g_xs), g_bot_y, max(g_xs), g_bot_y, 0.23)
            else:
                # Alternating gate pads (even bot, odd top) -> strap via met2 if needed
                ev_xs = [g_xs[i] for i in range(0, nf, 2)]
                od_xs = [g_xs[i] for i in range(1, nf, 2)]
                if len(ev_xs) > 1:
                    wire(c, LAYER.met1drawing, min(ev_xs), g_bot_y, max(ev_xs), g_bot_y, 0.23)
                if len(od_xs) > 1:
                    wire(c, LAYER.met1drawing, min(od_xs), g_top_y, max(od_xs), g_top_y, 0.23)
            # Strap alternating S/D fingers on met2 (even = D, odd = S)
            even_xs = [sd_xs[i] for i in range(0, nf + 1, 2)]
            odd_xs = [sd_xs[i] for i in range(1, nf + 1, 2)]
            d_y = snap(cy + min(hw - 0.22, 0.35))
            s_y = snap(cy - min(hw - 0.22, 0.35))
            if len(even_xs) > 1:
                for ex in even_xs:
                    via_m1_m2(c, ex, d_y)
                wire(c, LAYER.met2drawing, min(even_xs), d_y, max(even_xs), d_y, 0.24)
            if len(odd_xs) > 1:
                for ox in odd_xs:
                    via_m1_m2(c, ox, s_y)
                wire(c, LAYER.met2drawing, min(odd_xs), s_y, max(odd_xs), s_y, 0.24)
            return dict(
                D=(snap((min(even_xs) + max(even_xs)) / 2), d_y),
                S=(snap((min(odd_xs) + max(odd_xs)) / 2), s_y),
                D_xs=even_xs, S_xs=odd_xs,
                G_top=(cx, g_top_y), G_bot=(cx, g_bot_y),
                G_xs=g_xs, SD_xs=sd_xs,
                xmin=snap(cx + raw.xmin), xmax=snap(cx + raw.xmax),
                ymin=snap(cy + raw.ymin), ymax=snap(cy + raw.ymax),
            )
        return dict(
            D=(sd_xs[0], cy), S=(sd_xs[1], cy),
            G_top=(cx, g_top_y), G_bot=(cx, g_bot_y),
            G_xs=g_xs, SD_xs=sd_xs,
            xmin=snap(cx + raw.xmin), xmax=snap(cx + raw.xmax),
            ymin=snap(cy + raw.ymin), ymax=snap(cy + raw.ymax),
        )


def add_mim_cap_on_m3(
    c: gf.Component,
    cx: float,
    cy: float,
    w: float = 2.0,
    l: float = 2.0,
    draw_m3: bool = True,
) -> dict:
    """Draw a DRC-clean SKY130A M3-M4 MIM capacitor centered at (cx, cy).

    If draw_m3=False, assumes a shared met3 bottom plate already covers (cx, cy).
    Returns dict with top (met4 center) and bot (met3 center) coordinates.
    """
    cx, cy = snap(cx), snap(cy)
    hw, hl = w / 2.0, l / 2.0
    if draw_m3:
        enc = 0.25
        rect(c, LAYER.met3drawing, cx - hw - enc, cy - hl - enc, cx + hw + enc, cy + hl + enc)
    rect(c, LAYER.capm, cx - hw, cy - hl, cx + hw, cy + hl)
    inset = 0.20
    rect(c, LAYER.met4drawing, cx - hw + inset, cy - hl + inset, cx + hw - inset, cy + hl - inset)
    # Via3 array inside capm with >= 0.30 um enclosure
    vs, vp, enc_v = 0.20, 0.40, 0.30
    avail_x = w - 2 * enc_v
    avail_y = l - 2 * enc_v
    nx = max(1, 1 + floor((avail_x - vs) / vp + 1e-9))
    ny = max(1, 1 + floor((avail_y - vs) / vp + 1e-9))
    aw = (nx - 1) * vp + vs
    ah = (ny - 1) * vp + vs
    ox = cx - aw / 2.0
    oy = cy - ah / 2.0
    for ix in range(nx):
        for iy in range(ny):
            vx = ox + ix * vp
            vy = oy + iy * vp
            rect(c, LAYER.via3drawing, vx, vy, vx + vs, vy + vs)
    return dict(top=(cx, cy), bot=(cx, cy), xmin=cx - hw, xmax=cx + hw, ymin=cy - hl, ymax=cy + hl)
