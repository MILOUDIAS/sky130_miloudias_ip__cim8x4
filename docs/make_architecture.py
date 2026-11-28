"""Generate detailed mixed-signal architecture diagram for `sky130_miloudias_ip__cim8x4`.

Emits both:
  - `docs/ACIM_Architecture_Detailed.drawio` (native editable draw.io / diagrams.net mxGraph XML)
  - `docs/ACIM_Architecture_Detailed.svg`    (exact matching publication-grade vector SVG)

SPDX-License-Identifier: Apache-2.0
"""
from __future__ import annotations

import html
from pathlib import Path
from xml.etree import ElementTree as ET

W, H = 1820, 1265

# Palette — clean IEEE/ISSCC publication styling harmonizing with the repo's deep teal theme
C_BG       = "#ffffff"
C_TITLE    = "#0f2e2b"
C_SUB      = "#45635f"

C_DIG_BG   = "#eef4fa"
C_DIG_BD   = "#2c5d8f"
C_DIG_BOX  = "#ffffff"
C_DIG_HDR  = "#1e4b7a"

C_ANA_BG   = "#eef7f5"
C_ANA_BD   = "#1f6a5e"
C_ANA_BOX  = "#ffffff"
C_ANA_HDR  = "#155248"
C_ANA_ACC  = "#d6eee9"

C_HV_BG    = "#fdf4ec"
C_HV_BD    = "#b85d19"
C_HV_BOX   = "#ffffff"
C_HV_HDR   = "#9a470c"
C_HV_ACC   = "#fae2cc"

C_TIM_BG   = "#f6f7f9"
C_TIM_BD   = "#4b5d6b"
C_TIM_HDR  = "#2f414f"

C_FP_BG    = "#f5f4fa"
C_FP_BD    = "#5a4b8c"
C_FP_HDR   = "#423470"

C_PIN_IN   = "#f0f5f9"
C_PIN_OUT  = "#16584e"
C_WIRE_DIG = "#2c5d8f"
C_WIRE_ANA = "#1a6b5c"
C_WIRE_HV  = "#b85d19"
C_WIRE_FB  = "#6c4899"


class Diagram:
    """Dual emitter producing matching draw.io mxGraph XML and crisp standalone SVG."""

    def __init__(self, width: int, height: int):
        self.w = width
        self.h = height
        self.svg_defs: list[str] = []
        self.svg_elems: list[str] = []
        self.mx_cells: list[ET.Element] = []
        self._id = 10

    def next_id(self) -> str:
        self._id += 1
        return f"n{self._id}"

    def rect(
        self,
        x: float, y: float, w: float, h: float,
        fill: str = "#ffffff", stroke: str = "#333333", sw: float = 1.5,
        rx: float = 8, dashed: bool = False,
        title: str = "", subtitle: str = "",
        title_color: str = "#111111", sub_color: str = "#3c4f4d",
        title_size: float = 13, sub_size: float = 10.5,
        align: str = "center", valign: str = "middle",
        bold_title: bool = True, header_h: float = 0, header_fill: str = "",
    ) -> str:
        cid = self.next_id()
        dash_svg = ' stroke-dasharray="6,4"' if dashed else ""
        self.svg_elems.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'rx="{rx:.1f}" ry="{rx:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{dash_svg}/>'
        )
        if header_h > 0 and header_fill:
            self.svg_elems.append(
                f'<path d="M {x+rx:.1f},{y:.1f} H {x+w-rx:.1f} Q {x+w:.1f},{y:.1f} {x+w:.1f},{y+rx:.1f} '
                f'V {y+header_h:.1f} H {x:.1f} V {y+rx:.1f} Q {x:.1f},{y:.1f} {x+rx:.1f},{y:.1f} Z" '
                f'fill="{header_fill}" stroke="none"/>'
            )
            tx = x + 12 if align == "left" else x + w / 2
            anchor = "start" if align == "left" else "middle"
            self.svg_elems.append(
                f'<text x="{tx:.1f}" y="{y + header_h * 0.67:.1f}" font-family="DejaVu Sans, Arial, sans-serif" '
                f'font-size="{title_size}" font-weight="700" fill="#ffffff" text-anchor="{anchor}">'
                f'{html.escape(title)}</text>'
            )
            if subtitle:
                self.svg_elems.append(
                    f'<text x="{x + w - 12:.1f}" y="{y + header_h * 0.66:.1f}" font-family="DejaVu Sans, Arial, sans-serif" '
                    f'font-size="{sub_size}" font-weight="400" fill="#e6f2f0" text-anchor="end">'
                    f'{html.escape(subtitle)}</text>'
                )
        elif title or subtitle:
            t_lines = title.split("\n") if title else []
            s_lines = subtitle.split("\n") if subtitle else []
            lh_t = title_size * 1.24
            lh_s = sub_size * 1.30
            total_h = len(t_lines) * lh_t + len(s_lines) * lh_s + (3 if (t_lines and s_lines) else 0)
            if valign == "top":
                cur_y = y + 8 + title_size * 0.85
            else:
                cur_y = y + (h - total_h) / 2 + title_size * 0.85
            tx = x + 10 if align == "left" else x + w / 2
            anchor = "start" if align == "left" else "middle"
            fw = "700" if bold_title else "600"
            for ln in t_lines:
                self.svg_elems.append(
                    f'<text x="{tx:.1f}" y="{cur_y:.1f}" font-family="DejaVu Sans, Arial, sans-serif" '
                    f'font-size="{title_size}" font-weight="{fw}" fill="{title_color}" text-anchor="{anchor}">'
                    f'{html.escape(ln)}</text>'
                )
                cur_y += lh_t
            if t_lines and s_lines:
                cur_y += 2
            for ln in s_lines:
                self.svg_elems.append(
                    f'<text x="{tx:.1f}" y="{cur_y:.1f}" font-family="DejaVu Sans, Arial, sans-serif" '
                    f'font-size="{sub_size}" font-weight="400" fill="{sub_color}" text-anchor="{anchor}">'
                    f'{html.escape(ln)}</text>'
                )
                cur_y += lh_s

        val_parts = []
        if title:
            val_parts.append(f"<b>{html.escape(title).replace(chr(10), '<br/>')}</b>" if bold_title else html.escape(title))
        if subtitle and header_h == 0:
            val_parts.append(
                f"<span style='font-size:{sub_size}px;color:{sub_color}'>"
                + html.escape(subtitle).replace("\n", "<br/>")
                + "</span>"
            )
        elif subtitle and header_h > 0:
            val_parts[0] = f"<b>{html.escape(title)}</b> — <span style='font-size:{sub_size}px'>{html.escape(subtitle)}</span>"

        if header_h > 0:
            style = (
                f"swimlane;whiteSpace=wrap;html=1;startSize={int(header_h)};rounded=1;arcSize=6;"
                f"fillColor={header_fill};swimlaneFillColor={fill};strokeColor={stroke};strokeWidth={sw};"
                f"fontColor=#ffffff;fontFamily=Arial;fontSize={int(title_size)};align={align};"
                + ("dashed=1;" if dashed else "")
            )
        else:
            style = (
                f"rounded=1;arcSize=10;whiteSpace=wrap;html=1;align={align};verticalAlign={valign};"
                f"fontFamily=Arial;fontSize={int(title_size)};fontColor={title_color};"
                f"fillColor={fill};strokeColor={stroke};strokeWidth={sw};"
                + ("dashed=1;" if dashed else "")
            )
        cell = ET.Element("mxCell", id=cid, value="<br/>".join(val_parts), style=style, vertex="1", parent="1")
        ET.SubElement(cell, "mxGeometry", {"as": "geometry", "x": f"{x:.1f}", "y": f"{y:.1f}", "width": f"{w:.1f}", "height": f"{h:.1f}"})
        self.mx_cells.append(cell)
        return cid

    def text(
        self, x: float, y: float, s: str, size: float = 11, color: str = "#1a2f2d",
        bold: bool = False, anchor: str = "start", mono: bool = False, rotate: float = 0.0,
    ) -> None:
        fam = "DejaVu Sans Mono, monospace" if mono else "DejaVu Sans, Arial, sans-serif"
        fw = "700" if bold else "400"
        xf = f' transform="rotate({rotate:.1f} {x:.1f} {y:.1f})"' if abs(rotate) > 1e-3 else ""
        self.svg_elems.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-size="{size}" '
            f'font-weight="{fw}" fill="{color}" text-anchor="{anchor}"{xf}>{html.escape(s)}</text>'
        )
        cid = self.next_id()
        al = {"start": "left", "middle": "center", "end": "right"}[anchor]
        est_w = max(40, len(s) * size * 0.62)
        bx = x if anchor == "start" else (x - est_w / 2 if anchor == "middle" else x - est_w)
        rot_s = f"rotation={int(rotate)};" if abs(rotate) > 1e-3 else ""
        cell = ET.Element(
            "mxCell", id=cid, value=html.escape(s), vertex="1", parent="1",
            style=f"text;html=1;strokeColor=none;fillColor=none;align={al};verticalAlign=middle;"
                  f"fontFamily={'Courier New' if mono else 'Arial'};fontSize={int(size)};"
                  f"fontStyle={'1' if bold else '0'};fontColor={color};{rot_s}",
        )
        ET.SubElement(cell, "mxGeometry", {"as": "geometry", "x": f"{bx:.1f}", "y": f"{y - size:.1f}", "width": f"{est_w:.1f}", "height": f"{size * 1.4:.1f}"})
        self.mx_cells.append(cell)

    def arrow(
        self, pts: list[tuple[float, float]], color: str = "#2c5d8f", sw: float = 1.8,
        dashed: bool = False, label: str = "", label_pos: tuple[float, float] | None = None,
        label_anchor: str = "middle", both_ends: bool = False, no_arrow: bool = False,
        label_bg: str = "",
    ) -> None:
        m_id = f"arr_{color.lstrip('#')}"
        marker_def = (
            f'<marker id="{m_id}" viewBox="0 0 10 10" refX="8.5" refY="5" '
            f'markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">'
            f'<path d="M 0 1.2 L 9 5 L 0 8.8 z" fill="{color}"/></marker>'
        )
        if marker_def not in self.svg_defs:
            self.svg_defs.append(marker_def)

        pstr = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
        dash = ' stroke-dasharray="5,3"' if dashed else ""
        mend = "" if no_arrow else f' marker-end="url(#{m_id})"'
        mstart = f' marker-start="url(#{m_id})"' if both_ends else ""
        self.svg_elems.append(
            f'<polyline points="{pstr}" fill="none" stroke="{color}" stroke-width="{sw}" '
            f'stroke-linejoin="round" stroke-linecap="round"{dash}{mstart}{mend}/>'
        )
        if label:
            if label_pos is None:
                mid = pts[len(pts) // 2]
                lx, ly = mid[0], mid[1] - 5
            else:
                lx, ly = label_pos
            if label_bg:
                bw = len(label) * 5.8 + 10
                bx = lx - bw / 2 if label_anchor == "middle" else (lx - 4 if label_anchor == "start" else lx - bw + 4)
                self.svg_elems.append(
                    f'<rect x="{bx:.1f}" y="{ly - 10.2:.1f}" width="{bw:.1f}" height="13.2" rx="2" fill="{label_bg}" opacity="0.95"/>'
                )
            self.svg_elems.append(
                f'<text x="{lx:.1f}" y="{ly:.1f}" font-family="DejaVu Sans, Arial, sans-serif" '
                f'font-size="9.6" font-weight="600" fill="{color}" text-anchor="{label_anchor}">{html.escape(label)}</text>'
            )

        cid = self.next_id()
        end_arr = "none" if no_arrow else "block"
        start_arr = "block" if both_ends else "none"
        style = (
            f"endArrow={end_arr};endFill=1;startArrow={start_arr};startFill=1;"
            f"strokeColor={color};strokeWidth={sw};rounded=0;html=1;"
            f"fontFamily=Arial;fontSize=10;fontColor={color};"
            + ("dashed=1;" if dashed else "")
        )
        edge = ET.Element("mxCell", id=cid, value=html.escape(label), style=style, edge="1", parent="1")
        geom = ET.SubElement(edge, "mxGeometry", {"as": "geometry", "relative": "1"})
        ET.SubElement(geom, "mxPoint", {"as": "sourcePoint", "x": f"{pts[0][0]:.1f}", "y": f"{pts[0][1]:.1f}"})
        ET.SubElement(geom, "mxPoint", {"as": "targetPoint", "x": f"{pts[-1][0]:.1f}", "y": f"{pts[-1][1]:.1f}"})
        if len(pts) > 2:
            arr = ET.SubElement(geom, "Array", {"as": "points"})
            for px, py in pts[1:-1]:
                ET.SubElement(arr, "mxPoint", {"x": f"{px:.1f}", "y": f"{py:.1f}"})
        self.mx_cells.append(edge)

    def dot(self, x: float, y: float, r: float = 3.2, color: str = "#1a6b5c") -> None:
        self.svg_elems.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{color}"/>')

    def save_svg(self, path: Path) -> None:
        svg = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}">',
            "<defs>",
            *self.svg_defs,
            "</defs>",
            f'<rect x="0" y="0" width="{self.w}" height="{self.h}" fill="{C_BG}"/>',
            *self.svg_elems,
            "</svg>",
        ]
        path.write_text("\n".join(svg) + "\n")

    def save_drawio(self, path: Path) -> None:
        mxfile = ET.Element("mxfile", host="app.diagrams.net", type="device")
        diag = ET.SubElement(mxfile, "diagram", name="sky130_miloudias_ip__cim8x4 Architecture", id="cim8x4-arch")
        model = ET.SubElement(
            diag, "mxGraphModel",
            dx=str(self.w), dy=str(self.h), grid="1", gridSize="10",
            guides="1", tooltips="1", connect="1", arrows="1", fold="1",
            page="1", pageScale="1", pageWidth=str(self.w), pageHeight=str(self.h),
            math="0", shadow="0", background="#ffffff",
        )
        root = ET.SubElement(model, "root")
        ET.SubElement(root, "mxCell", id="0")
        ET.SubElement(root, "mxCell", id="1", parent="0")
        for cell in self.mx_cells:
            root.append(cell)
        ET.indent(mxfile, space="  ")
        path.write_text('<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(mxfile, encoding="unicode") + "\n")


def build_diagram() -> Diagram:
    d = Diagram(W, H)

    # =========================================================================
    # HEADER BANNER
    # =========================================================================
    d.text(30, 34, "sky130_miloudias_ip__cim8x4 — Detailed Mixed-Signal Architecture", size=22, color=C_TITLE, bold=True)
    d.text(
        30, 56,
        "Chipalooza Challenge #4  |  SkyWater SKY130A  |  8×4 Charge-Domain Compute-in-Memory Macro  |  "
        "230.0 × 239.1 µm  |  VDD = 1.8 V (±10%: 1.62–1.98 V), VDDA = 3.3 V",
        size=11.4, color=C_SUB,
    )
    d.rect(
        1305, 14, 485, 46, fill="#e8f5f1", stroke="#1f6a5e", sw=1.4, rx=8,
        title="Sign-Off: 0 Magic DRC · 0 KLayout DRC · Netgen LVS MATCH",
        subtitle="45/45 PEX PVT + 16/16 MC PASS  |  5.50 µW Burst  |  42.9 nW Hot Idle",
        title_color="#10443c", sub_color="#2a5a52", title_size=10.8, sub_size=9.7,
    )

    # =========================================================================
    # BAND 1: HOST INTERFACE (NORTH PINS) + DIGITAL CONTROLLER (`acim_ctrl`)
    # =========================================================================
    d.rect(
        30, 74, 1145, 44, fill=C_PIN_IN, stroke=C_DIG_BD, sw=1.3, rx=6,
        title="External SoC / Chipalooza Harness Digital Inputs (North Edge, 22 pins on met2)",
        subtitle="CLK (0.5–1 MHz)  |  RESET_N  |  REQ  |  CMD[2:0] (Read / Write / Eval / Burst 4096× / Count / ReadCnt)  |  D[7:0] (X or WDI[3:0])  |  ROW[2:0]  |  T[2:0]  |  FRAC[1:0] (½, ¼, ¾, VEXT)",
        title_color="#1a3d61", sub_color="#355575", title_size=11.0, sub_size=9.5,
    )
    d.rect(
        1195, 74, 595, 44, fill=C_PIN_OUT, stroke=C_PIN_OUT, sw=1.3, rx=6,
        title="External Digital Status Outputs (North Edge, 10 pins on met2)",
        subtitle="Y[3:0] (Latched Decisions)   |   RDO[3:0] (Row / Count Readback)   |   ACK   |   ERR (Monotonicity Flag)",
        title_color="#ffffff", sub_color="#d7f0eb", title_size=11.0, sub_size=9.5,
    )

    d.rect(
        30, 146, 1760, 146, fill=C_DIG_BG, stroke=C_DIG_BD, sw=2.0, rx=10,
        title="Hardened Digital Controller — acim_ctrl  (LibreLane v3 · sky130_fd_sc_hd · 230.0 × 43.0 µm)",
        subtitle="895 stdcells · 0 DRC / 0 LVS / 0 Antenna · +295.6 ns setup / +0.113 ns hold (9 STA corners)",
        header_h=27, header_fill=C_DIG_HDR, title_size=11.8, sub_size=10.0, align="left",
    )

    # 5 Internal blocks inside acim_ctrl (Y = 184..268)
    d.rect(
        48, 184, 250, 84, fill=C_DIG_BOX, stroke=C_DIG_BD, sw=1.4, rx=7,
        title="Async Reset & 2-FF\nREQ Synchronizer",
        subtitle="reset_pipe[1:0] (sync release)\nreq_pipe[1:0] (toggle CDC)\nREQ → ACK: 7 / 35 / 16,387 clks",
        title_color=C_DIG_HDR, sub_color="#3b5369", title_size=11.0, sub_size=9.2,
    )
    d.rect(
        334, 184, 366, 84, fill=C_DIG_BOX, stroke=C_DIG_BD, sw=1.4, rx=7,
        title="7-State One-Hot FSM & Burst/Count Engine",
        subtitle="IDLE → READ / WRITE / SAMPLE → SHARE → COMPARE → LATCH\n• Burst: 12-bit counter (4,096 frames alternating X and ~X)\n• Count: sweeps T=0..7, accumulates count_q[0..3], sets ERR",
        title_color=C_DIG_HDR, sub_color="#3b5369", title_size=11.0, sub_size=8.9,
    )
    d.rect(
        736, 184, 344, 84, fill=C_DIG_BOX, stroke=C_DIG_BD, sw=1.4, rx=7,
        title="Glitch-Free Negedge-Armed Phase Gating",
        subtitle="sample_o = (SAMPLE) && sample_arm_q && !clk_i\nwr_o[7:0] = (WRITE && wr_arm_q && !clk_i) ? wr_mask_q : 0\nshare_o, vgate_o (negedge-reg, non-overlap) | compare_o",
        title_color=C_DIG_HDR, sub_color="#3b5369", title_size=10.9, sub_size=8.8,
    )
    d.rect(
        1116, 184, 298, 84, fill=C_DIG_BOX, stroke=C_DIG_BD, sw=1.4, rx=7,
        title="Payload, Threshold & Row Decoders",
        subtitle="• x_o[7:0], data_o[3:0], wr_mask_q[7:0] (1-hot)\n• coarse_o[6:0] thermometer (j < T)\n• fine_o[3:0]: 0011 (½), 0001 (¼), 0111 (¾)\n• vsel_o = (FRAC == 11)",
        title_color=C_DIG_HDR, sub_color="#3b5369", title_size=11.0, sub_size=8.9,
    )
    d.rect(
        1450, 184, 322, 84, fill=C_DIG_BOX, stroke=C_DIG_BD, sw=1.4, rx=7,
        title="Result Capture, 32:4 Readback Mux\n& Monotonicity Checker",
        subtitle="• Captures cmp_i[3:0] → y_o[3:0] & count_q[0..3]\n• Muxes stored_i[31:0] or count_q → rdo_o[3:0]\n• Flags non-thermometer transition → sticky err_o",
        title_color=C_DIG_HDR, sub_color="#3b5369", title_size=10.9, sub_size=8.9,
    )

    # Arrows: Host <-> acim_ctrl
    d.arrow([(173, 118), (173, 184)], color=C_WIRE_DIG, sw=1.8, label="CLK, RESET_N, REQ", label_pos=(181, 136), label_anchor="start")
    d.arrow([(517, 118), (517, 184)], color=C_WIRE_DIG, sw=1.8, label="CMD[2:0]", label_pos=(525, 136), label_anchor="start")
    d.arrow([(1110, 118), (1110, 132), (1265, 132), (1265, 184)], color=C_WIRE_DIG, sw=1.8, label="D[7:0], ROW[2:0], T[2:0], FRAC[1:0]", label_pos=(1102, 130), label_anchor="end")
    d.arrow([(1610, 184), (1610, 118)], color=C_PIN_OUT, sw=2.0, label="Y[3:0], RDO[3:0], ACK, ERR", label_pos=(1600, 136), label_anchor="end")

    # Internal arrows inside acim_ctrl
    d.arrow([(298, 226), (334, 226)], color=C_WIRE_DIG, sw=1.6)
    d.arrow([(700, 226), (736, 226)], color=C_WIRE_DIG, sw=1.6)
    d.arrow([(1080, 226), (1116, 226)], color=C_WIRE_DIG, sw=1.6)
    # Clean bottom internal feedback loop inside acim_ctrl (Y = 281, clear of all boxes!)
    d.arrow([(520, 268), (520, 281), (1535, 281), (1535, 268)], color=C_WIRE_DIG, sw=1.3, both_ends=True, label="count_q / step_q / state / row_q", label_pos=(1040, 279), label_bg=C_DIG_BG)

    # =========================================================================
    # BAND 2 (Y = 382 .. 878): 8×4 ANALOG ARRAY + ISOLATED 3.3 V HV VEXT PATH
    # Generous 90 px mixed-signal interconnect channel in Y = 292 .. 382!
    # =========================================================================
    Y_B2 = 382
    d.rect(
        30, Y_B2, 1325, 496, fill=C_ANA_BG, stroke=C_ANA_BD, sw=2.0, rx=10,
        title="Custom 8×4 Charge-Domain Analog Array — acim_array  (gdsfactory 9.x · 204.0 × 191.5 µm · 1,465 devices · 520 MIM caps)",
        subtitle="2D S-R-R-S / R-S-S-R Quads · met3 VSS Shield · 4-Sided Dummy",
        header_h=27, header_fill=C_ANA_HDR, title_size=11.3, sub_size=9.5, align="left",
    )

    # Left Under-Shield Shared Periphery
    d.rect(
        48, Y_B2 + 42, 150, 436, fill=C_ANA_ACC, stroke=C_ANA_BD, sw=1.4, rx=7,
        title="Shared Left\nPeriphery\n(Under Shield)",
        subtitle="\n10 × L=0.25 µm\nInverters:\n• Xi_sam → samb\n• Xi_shr → shrb\n• Xi_wr0..7\n  → wr0b..7b\n\nHorizontal met1\nRow Buses:\n• x0..7\n• wr0..7, wr0b..7b\n• coarse0..6\n• fine0..3\n• sam/b, shr/b\n\n(Zero extra height:\ntucked inside left\n6 µm dummy col)",
        title_color=C_ANA_HDR, sub_color="#234d46", title_size=10.8, sub_size=9.3, valign="top",
    )

    # Expanded Column 0 Container
    d.rect(
        218, Y_B2 + 42, 810, 436, fill="#ffffff", stroke=C_ANA_BD, sw=1.8, rx=8,
        title="Column 0 Detailed Datapath  (48.0 µm pitch · 128 active 5×5 µm MIM caps)",
        subtitle="V_sum = VDD·(4+k)/16   vs   V_ref = VDD·(4+T+f)/16",
        header_h=24, header_fill="#257a6c", title_size=10.6, sub_size=9.5, align="left",
    )

    # Inside Column 0
    d.rect(
        234, Y_B2 + 80, 234, 116, fill="#f3faf8", stroke=C_ANA_BD, sw=1.3, rx=6,
        title="Rows 0–6: 7 × cim_cell (Full Unit)",
        subtitle="• Static TG Weight Latch (W[r,0])\n  buffered Q[r,0] → stored_i (L=0.25 µm)\n• AND2 (X[r] · Q[r,0], L=0.25 µm)\n• tg (sam) + LVT tg_share (shr)\n• 4 × (5×5 µm) MIM Cap (~200 fF)",
        title_color=C_ANA_HDR, sub_color="#244741", title_size=10.4, sub_size=9.1, align="left", valign="top",
    )
    d.rect(
        234, Y_B2 + 204, 234, 66, fill="#f3faf8", stroke=C_ANA_BD, sw=1.3, rx=6,
        title="Row 7: Quarter-Split Unit",
        subtitle="weight_and (W[7,0]·X[7]) driving\n4 × sample_cap_1 (1× 5×5 µm MIM each)\nMatches fine reference parasitics 1:1",
        title_color=C_ANA_HDR, sub_color="#244741", title_size=10.3, sub_size=8.9, align="left", valign="top",
    )
    d.rect(
        486, Y_B2 + 80, 152, 190, fill=C_ANA_ACC, stroke=C_ANA_BD, sw=1.3, rx=6,
        title="Sum Ballast\n& Bus Clear",
        subtitle="\n4 × VDD Full Units\n(16 MIM caps)\n\n4 × VSS Full Units\n(16 MIM caps)\n\nXclear_sum (tg)\nResets sum → VSS\nduring SAMPLE\n\nSets 0.25–0.75·VDD\ncommon-mode range",
        title_color=C_ANA_HDR, sub_color="#1f4740", title_size=10.3, sub_size=9.0, valign="top",
    )
    d.rect(
        234, Y_B2 + 294, 234, 170, fill="#f4f8fc", stroke="#2c6b82", sw=1.3, rx=6,
        title="Matched Reference Replica Bank",
        subtitle="• 7 × Coarse Units (coarse[0..6])\n  4 × (5×5 µm) MIM each (~200 fF)\n• 4 × Fine Quarters (fine[0..3])\n  1 × (5×5 µm) MIM each (~50 fF)\n  (0011=½, 0001=¼, 0111=¾ step)\n• Identical tg (sam) + LVT tg_share\n  switches as compute rows\n• 2D centroid-interleaved with sum",
        title_color="#1c4e63", sub_color="#295263", title_size=10.3, sub_size=9.0, align="left", valign="top",
    )
    d.rect(
        486, Y_B2 + 294, 152, 170, fill="#e3f0f5", stroke="#2c6b82", sw=1.3, rx=6,
        title="Ref Ballast\n& Bus Clear",
        subtitle="\n4 × VDD Full Units\n(16 MIM caps)\n\n4 × VSS Full Units\n(16 MIM caps)\n\nXclear_ref (tg)\nResets ref → VSS\nduring SAMPLE",
        title_color="#1c4e63", sub_color="#295263", title_size=10.3, sub_size=9.0, valign="top",
    )
    d.rect(
        666, Y_B2 + 88, 128, 70, fill=C_HV_ACC, stroke=C_HV_BD, sw=1.3, rx=6, dashed=True,
        title="Xvx_sum (Dummy)",
        subtitle="5 V NMOS (W=4/L=0.5)\nG=S=VSS (always off)\nMatches junction load",
        title_color=C_HV_HDR, sub_color="#6e3a10", title_size=9.9, sub_size=8.7,
    )
    d.rect(
        666, Y_B2 + 374, 128, 74, fill=C_HV_ACC, stroke=C_HV_BD, sw=1.5, rx=6,
        title="Xvx_ref (Active)",
        subtitle="5 V NMOS (W=4/L=0.5)\nGate: vg_h (3.3 V)\nPasses 0–1.45 V VEXT",
        title_color=C_HV_HDR, sub_color="#6e3a10", title_size=9.9, sub_size=8.7,
    )
    d.rect(
        826, Y_B2 + 168, 186, 202, fill="#edf7f4", stroke="#125247", sw=1.8, rx=8,
        title="Clocked Comparator\n(compare)",
        subtitle="• ABBA Common-Centroid\n  LVT Diff Pair (W=6, L=0.35)\n• LVT Tail (W=2, L=0.35)\n• Cross-Coupled Regen Latch\n• 2×2 µm MIM Loads\n  (Xolcap / Xorcap)\n• Output Buffer + Dummy Inv\n• Outside capm (zero stress)\n• < 2 mV PEX offset",
        title_color="#0e4239", sub_color="#224a43", title_size=10.6, sub_size=9.0, align="left", valign="top",
    )

    # Sum & Ref internal buses inside Column 0 (labels neatly placed right of the vertical Xvx taps!)
    d.arrow([(468, Y_B2 + 138), (486, Y_B2 + 138)], color=C_WIRE_ANA, sw=1.6, no_arrow=True)
    d.arrow([(468, Y_B2 + 236), (486, Y_B2 + 236)], color=C_WIRE_ANA, sw=1.6, no_arrow=True)
    d.arrow([(638, Y_B2 + 196), (826, Y_B2 + 196)], color=C_WIRE_ANA, sw=2.4, label="sum  VDD·(4+k)/16", label_pos=(732, Y_B2 + 213), label_bg="#ffffff")
    d.arrow([(730, Y_B2 + 158), (730, Y_B2 + 196)], color=C_WIRE_HV, sw=1.5, dashed=True, no_arrow=True)
    d.dot(730, Y_B2 + 196, r=3.5, color=C_WIRE_ANA)

    d.arrow([(468, Y_B2 + 378), (486, Y_B2 + 378)], color="#2c6b82", sw=1.6, no_arrow=True)
    d.arrow([(638, Y_B2 + 338), (826, Y_B2 + 338)], color="#2c6b82", sw=2.4, label="ref  VDD·(4+T+f)/16", label_pos=(732, Y_B2 + 329), label_bg="#ffffff")
    d.arrow([(730, Y_B2 + 374), (730, Y_B2 + 338)], color=C_WIRE_HV, sw=1.8)
    d.dot(730, Y_B2 + 338, r=3.5, color="#2c6b82")

    # Tiled Columns 1, 2, 3
    for idx, cx_col in enumerate((1052, 1150, 1248), start=1):
        d.rect(
            cx_col, Y_B2 + 42, 88, 436, fill="#f7fbfa", stroke=C_ANA_BD, sw=1.4, rx=7,
            title=f"Column {idx}",
            subtitle=f"\nIdentical\n48 µm tile:\n\n• 8 weight\n  latches\n  W[0..7,{idx}]\n\n• 128 active\n  MIM caps\n  (2D quad)\n\n• Matched\n  ref bank\n\n• Xvx_sum\n  & Xvx_ref\n\n• ABBA\n  compare\n  → y{idx}",
            title_color=C_ANA_HDR, sub_color="#2a544d", title_size=10.6, sub_size=9.0, valign="top",
        )

    # =========================================================================
    # BAND 2 RIGHT: ISOLATED 3.3 V HV VEXT TEST PATH (`VDDA` Island)
    # Level shifters placed AT THE TOP so vsel_o/vgate_o drop straight in with ZERO crossing!
    # =========================================================================
    d.rect(
        1378, Y_B2, 412, 496, fill=C_HV_BG, stroke=C_HV_BD, sw=2.0, rx=10,
        title="Isolated 3.3 V HV VEXT Path",
        subtitle="FRAC=11 Test · Off-Leak 0.087 nA",
        header_h=27, header_fill=C_HV_HDR, title_size=11.2, sub_size=9.3, align="left",
    )

    # Top row inside HV: Xls_vsel and Xls_vg (directly receiving vsel_o & vgate_o from acim_ctrl!)
    d.rect(
        1400, Y_B2 + 44, 174, 88, fill=C_HV_BOX, stroke=C_HV_BD, sw=1.4, rx=7,
        title="Xls_vsel (ls_hv)",
        subtitle="1.8 V → 3.3 V shifter\n5 V cross-coupled pair\nvsel → vsel_h / vsel_hb",
        title_color=C_HV_HDR, sub_color="#6b3b14", title_size=10.5, sub_size=9.0,
    )
    d.rect(
        1594, Y_B2 + 44, 174, 88, fill=C_HV_BOX, stroke=C_HV_BD, sw=1.4, rx=7,
        title="Xls_vg (ls_hv)",
        subtitle="1.8 V → 3.3 V shifter\n5 V cross-coupled pair\nvg → vg_h (to Xvx_ref)",
        title_color=C_HV_HDR, sub_color="#6b3b14", title_size=10.5, sub_size=9.0,
    )

    # Middle row inside HV: External VEXT Pad + VDDA 3.3V supply
    d.rect(
        1400, Y_B2 + 154, 174, 48, fill="#fff0df", stroke=C_HV_BD, sw=1.8, rx=7,
        title="VEXT Shared Line (Pad)",
        subtitle="0–VDD test (3.3 V idle)",
        title_color=C_HV_HDR, sub_color="#783e11", title_size=10.5, sub_size=9.1,
    )
    d.rect(
        1594, Y_B2 + 154, 174, 48, fill="#fff0df", stroke=C_HV_BD, sw=1.4, rx=7,
        title="VDDA = 3.3 V Supply",
        subtitle="Isolated HVI N-wells",
        title_color=C_HV_HDR, sub_color="#783e11", title_size=10.5, sub_size=9.1,
    )

    # Pad isolation cell Xvext_in
    d.rect(
        1400, Y_B2 + 224, 368, 162, fill=C_HV_BOX, stroke=C_HV_BD, sw=1.6, rx=8,
        title="Xvext_in — Pad Isolation & Thin-Oxide Clamps",
        header_h=24, header_fill="#c76922", title_size=10.4, align="left",
    )
    d.rect(
        1414, Y_B2 + 260, 108, 112, fill=C_HV_ACC, stroke=C_HV_BD, sw=1.2, rx=5,
        title="5 V TG Switch",
        subtitle="W=10, L=0.5\nPMOS bulk\nat VDDA=3.3V\n(no fwd bias)",
        title_color=C_HV_HDR, sub_color="#633610", title_size=9.6, sub_size=8.6,
    )
    d.rect(
        1536, Y_B2 + 260, 100, 112, fill="#f9efe6", stroke=C_HV_BD, sw=1.2, rx=5,
        title="Series R",
        subtitle="res_high_po\n_1p41 (L=4)\n~5.7 kΩ\n0 Magic rpm.1",
        title_color=C_HV_HDR, sub_color="#633610", title_size=9.6, sub_size=8.6,
    )
    d.rect(
        1650, Y_B2 + 260, 104, 112, fill="#f0f7f5", stroke=C_ANA_BD, sw=1.2, rx=5,
        title="1.8 V Clamps",
        subtitle="2×2 µm 05v5\npd2nw → VDD\npw2nd → VSS\nV(vxi) ≤ 2.4V",
        title_color=C_ANA_HDR, sub_color="#234d46", title_size=9.6, sub_size=8.6,
    )
    d.arrow([(1522, Y_B2 + 316), (1536, Y_B2 + 316)], color=C_WIRE_HV, sw=1.6)
    d.arrow([(1636, Y_B2 + 316), (1650, Y_B2 + 316)], color=C_WIRE_HV, sw=1.6)
    # VEXT pad -> 5V TG
    d.arrow([(1468, Y_B2 + 202), (1468, Y_B2 + 260)], color=C_WIRE_HV, sw=2.0, label="vext", label_pos=(1462, Y_B2 + 217), label_anchor="end")
    # Xls_vsel -> 5V TG (cleanly around left side of VEXT pad!)
    d.arrow([(1400, Y_B2 + 88), (1388, Y_B2 + 88), (1388, Y_B2 + 316), (1414, Y_B2 + 316)], color=C_WIRE_HV, sw=1.6, label="vsel_h/hb", label_pos=(1393, Y_B2 + 146), label_anchor="start", label_bg=C_HV_BG)

    # Shared VEXT distribution bar at bottom of HV zone
    d.rect(
        1400, Y_B2 + 412, 368, 62, fill="#fff6ec", stroke=C_HV_BD, sw=1.3, rx=6,
        title="Shared VEXT Analog Bus (vxi + vg_h)",
        subtitle="Drives Col 0..3 Xvx_ref in SHARE / COMPARE\nWorst on-path R_on = 8.03 kΩ (τ ≈ 27 ns)",
        title_color=C_HV_HDR, sub_color="#6b3b14", title_size=10.2, sub_size=8.9,
    )
    d.arrow([(1702, Y_B2 + 372), (1702, Y_B2 + 412)], color=C_WIRE_HV, sw=1.8, label="vxi", label_pos=(1709, Y_B2 + 402), label_anchor="start")
    d.arrow([(1768, Y_B2 + 88), (1780, Y_B2 + 88), (1780, Y_B2 + 443), (1768, Y_B2 + 443)], color=C_WIRE_HV, sw=1.6, label="vg_h", label_pos=(1776, Y_B2 + 214), label_anchor="end", label_bg=C_HV_BG)
    # Route vxi + vg_h left from HV zone across bottom of array into Col 0..3 Xvx_ref
    d.arrow(
        [(1400, Y_B2 + 443), (1362, Y_B2 + 443), (1362, Y_B2 + 462), (794, Y_B2 + 462), (794, Y_B2 + 422)],
        color=C_WIRE_HV, sw=2.0, label="vxi, vg_h (3.3 V gate) → Col 0..3 Xvx_ref",
        label_pos=(1115, Y_B2 + 474), label_bg=C_ANA_BG,
    )

    # =========================================================================
    # CLEAN 90 px MIXED-SIGNAL INTERCONNECT CORRIDOR (Y = 292 .. 382)
    # Each bus gets its own dedicated horizontal track — ZERO overlapping labels or bars!
    # =========================================================================
    # Track 1 (Y = 307): Left 29 control signals (acim_ctrl -> Left Periphery)
    d.arrow(
        [(870, 292), (870, 307), (123, 307), (123, Y_B2 + 42)],
        color=C_WIRE_DIG, sw=2.0,
        label="sam, shr, wr[7:0], x[7:0], coarse[6:0], fine[3:0]  (29 nets → left channel)",
        label_pos=(460, 303), label_bg="#ffffff",
    )
    # Track 2 (Y = 325): data_o[3:0] (acim_ctrl -> Col 0..3 weight latches)
    d.arrow(
        [(1190, 292), (1190, 325), (350, 325), (350, Y_B2 + 80)],
        color=C_WIRE_DIG, sw=1.8,
        label="data_o[3:0] (d0..3)", label_pos=(665, 321), label_bg="#ffffff",
    )
    # Track 3 (Y = 345): stored_i[31:0] (Col 0..3 weight readback -> acim_ctrl)
    d.arrow(
        [(282, Y_B2 + 80), (282, 345), (1515, 345), (1515, 292)],
        color=C_WIRE_FB, sw=1.8,
        label="stored_i[31:0] (q0..31 weight readback)", label_pos=(1260, 341), label_bg="#ffffff",
    )
    # Track 4 (Y = 364): cmp_i[3:0] (Col 0..3 comparators -> acim_ctrl)
    d.arrow(
        [(1012, Y_B2 + 268), (1036, Y_B2 + 268), (1036, 364), (1615, 364), (1615, 292)],
        color=C_PIN_OUT, sw=2.2,
        label="cmp_i[3:0] (y0..3 decisions)", label_pos=(1260, 360), label_bg="#ffffff",
    )
    # Direct vertical: ev (compare_o) -> Comparator top
    d.arrow(
        [(945, 292), (945, Y_B2 + 168)],
        color=C_WIRE_DIG, sw=1.8,
        label="ev (compare_o)", label_pos=(952, 315), label_anchor="start", label_bg="#ffffff",
    )
    # HV control signals: vsel_o (Y = 325 right) & vgate_o (Y = 307 right) — zero overlap with left tracks!
    d.arrow(
        [(1355, 292), (1355, 325), (1487, 325), (1487, Y_B2 + 44)],
        color=C_WIRE_HV, sw=1.8,
        label="vsel_o", label_pos=(1424, 321), label_bg="#ffffff",
    )
    d.arrow(
        [(1385, 292), (1385, 307), (1681, 307), (1681, Y_B2 + 44)],
        color=C_WIRE_HV, sw=1.8,
        label="vgate_o", label_pos=(1565, 303), label_bg="#ffffff",
    )

    # =========================================================================
    # BAND 3 LEFT (Y = 898 .. 1240): 4-PHASE NON-OVERLAPPING TIMING DIAGRAM
    # =========================================================================
    Y_B3 = 898
    d.rect(
        30, Y_B3, 925, 342, fill=C_TIM_BG, stroke=C_TIM_BD, sw=1.8, rx=10,
        title="4-Phase Charge-Domain Evaluation Timing  (4 µs / eval @ 1 MHz · Non-Overlapping Phases)",
        subtitle="7 clks Eval · 35 clks Count · 16,387 clks Burst",
        header_h=27, header_fill=C_TIM_HDR, title_size=11.4, sub_size=9.6, align="left",
    )

    tx0, t_step = 185.0, 178.0
    phases = [
        (0, "SAMPLE  (0–1 T)", "#e3f2fd"),
        (1, "SHARE  (1–2 T)", "#e0f2ef"),
        (2, "COMPARE  (2–3 T)", "#fff3e0"),
        (3, "LATCH  (3–4 T)", "#ede7f6"),
    ]
    for idx, pname, pbg in phases:
        px = tx0 + idx * t_step
        d.svg_elems.append(f'<rect x="{px:.1f}" y="{Y_B3+36:.1f}" width="{t_step:.1f}" height="284" fill="{pbg}" opacity="0.55"/>')
        d.svg_elems.append(f'<line x1="{px:.1f}" y1="{Y_B3+36:.1f}" x2="{px:.1f}" y2="{Y_B3+320:.1f}" stroke="#9eb0bd" stroke-width="1" stroke-dasharray="4,3"/>')
        d.text(px + t_step / 2, Y_B3 + 52, pname, size=10.1, color="#253847", bold=True, anchor="middle")
    d.svg_elems.append(f'<line x1="{tx0 + 4*t_step:.1f}" y1="{Y_B3+36:.1f}" x2="{tx0 + 4*t_step:.1f}" y2="{Y_B3+320:.1f}" stroke="#9eb0bd" stroke-width="1" stroke-dasharray="4,3"/>')

    def draw_wave(label: str, y_lo: float, y_hi: float, segs: list[tuple[float, int]], color: str):
        d.text(175, (y_lo + y_hi) / 2 + 4, label, size=10.0, color="#1f3240", bold=True, anchor="end", mono=True)
        pts = []
        for i, (t_pos, lvl) in enumerate(segs):
            xx = tx0 + t_pos * t_step
            yy = y_hi if lvl else y_lo
            if i > 0 and segs[i - 1][1] != lvl:
                pts.append((xx - 3, y_hi if segs[i - 1][1] else y_lo))
            pts.append((xx, yy))
        d.arrow(pts, color=color, sw=2.0, no_arrow=True)

    clk_segs = [(0.0, 1)]
    for k in range(4):
        clk_segs += [(k + 0.5, 0), (k + 1.0, 1)]
    clk_segs.append((4.15, 1))
    draw_wave("CLK (1 MHz)", Y_B3 + 90,  Y_B3 + 68,  clk_segs, "#4a5c6a")
    draw_wave("sam (sample)", Y_B3 + 128, Y_B3 + 106, [(0.0, 0), (0.5, 1), (1.0, 0), (4.15, 0)], C_WIRE_DIG)
    draw_wave("shr (share)",  Y_B3 + 168, Y_B3 + 146, [(0.0, 0), (1.5, 1), (3.5, 0), (4.15, 0)], C_WIRE_ANA)
    draw_wave("vg_h (VEXT)",  Y_B3 + 206, Y_B3 + 184, [(0.0, 0), (1.5, 1), (3.5, 0), (4.15, 0)], C_WIRE_HV)
    draw_wave("ev (compare)", Y_B3 + 244, Y_B3 + 222, [(0.0, 0), (2.0, 1), (3.0, 0), (4.15, 0)], "#b53c3c")

    # Non-overlap dead-time callout cleanly in open gap (1.0 T .. 1.5 T)
    d.svg_elems.append(f'<rect x="{tx0 + 1.0*t_step:.1f}" y="{Y_B3+106:.1f}" width="{0.5*t_step:.1f}" height="62" fill="#fff9db" opacity="0.7" stroke="#d1a02c" stroke-width="0.9" stroke-dasharray="3,2"/>')
    d.text(tx0 + 1.25 * t_step, Y_B3 + 135, "0.5 T", size=8.6, color="#8a6208", bold=True, anchor="middle")
    d.text(tx0 + 1.25 * t_step, Y_B3 + 147, "dead-time", size=8.3, color="#8a6208", anchor="middle")

    # Analog sum & ref waveforms
    d.text(175, Y_B3 + 280, "sum / ref", size=10.0, color="#1f3240", bold=True, anchor="end", mono=True)
    d.arrow(
        [(tx0, Y_B3 + 292), (tx0 + 1.5 * t_step, Y_B3 + 292), (tx0 + 1.62 * t_step, Y_B3 + 260), (tx0 + 3.5 * t_step, Y_B3 + 260), (tx0 + 4.15 * t_step, Y_B3 + 270)],
        color=C_WIRE_ANA, sw=2.1, no_arrow=True,
    )
    d.arrow(
        [(tx0, Y_B3 + 292), (tx0 + 1.5 * t_step, Y_B3 + 292), (tx0 + 1.62 * t_step, Y_B3 + 276), (tx0 + 3.5 * t_step, Y_B3 + 276), (tx0 + 4.15 * t_step, Y_B3 + 282)],
        color="#2c6b82", sw=2.0, dashed=True, no_arrow=True,
    )
    d.text(tx0 + 0.75 * t_step, Y_B3 + 288, "Reset → VSS", size=8.7, color="#4a5c6a", anchor="middle")
    d.text(tx0 + 2.50 * t_step, Y_B3 + 256, "V_sum (k > T)", size=8.7, color=C_WIRE_ANA, bold=True, anchor="middle")
    d.text(tx0 + 2.50 * t_step, Y_B3 + 289, "V_ref (T + f)", size=8.7, color="#2c6b82", bold=True, anchor="middle")
    d.text(tx0 + 2.95 * t_step, Y_B3 + 314, "▲ Capture Y[3:0] at 3T", size=9.0, color="#b53c3c", bold=True, anchor="end")
    d.text(tx0 + 3.98 * t_step, Y_B3 + 314, "▲ Publish Y & ACK at 4T", size=9.0, color=C_FP_HDR, bold=True, anchor="end")

    # =========================================================================
    # BAND 3 RIGHT (Y = 898 .. 1240): PHYSICAL FLOORPLAN & SIGN-OFF SUMMARY
    # =========================================================================
    d.rect(
        975, Y_B3, 815, 342, fill=C_FP_BG, stroke=C_FP_BD, sw=1.8, rx=10,
        title="Physical Floorplan & Sign-Off Summary — sky130_miloudias_ip__cim8x4",
        subtitle="230.0 × 239.1 µm (≤ 240 × 240 µm Ceiling)",
        header_h=27, header_fill=C_FP_HDR, title_size=11.4, sub_size=9.6, align="left",
    )

    # Scaled mini floorplan with clean room on the left for rotated vertical dimension label!
    fx, fy = 1018, Y_B3 + 42
    fw, fh = 262, 274
    d.rect(fx, fy, fw, fh, fill="#ffffff", stroke="#333333", sw=1.4, rx=3, dashed=True)
    d.rect(
        fx + 2, fy + 2, fw - 4, 48, fill="#d7e8f7", stroke=C_DIG_BD, sw=1.3, rx=3,
        title="acim_ctrl (230 × 43 µm)", subtitle="32 North pins · met1–met5",
        title_color=C_DIG_HDR, sub_color="#2c5d8f", title_size=9.4, sub_size=8.2,
    )
    d.rect(
        fx + 2, fy + 52, fw - 4, 15, fill="#ece8f7", stroke=C_WIRE_FB, sw=1.0, rx=2,
        title="72-net top staircase channel (met1/2/3)", title_color=C_FP_HDR, title_size=7.9, bold_title=False,
    )
    d.rect(fx + 2, fy + 69, 20, 174, fill="#e4eff9", stroke=C_DIG_BD, sw=1.0, rx=2, title="30\nL", title_color=C_DIG_HDR, title_size=7.9)
    d.rect(fx + fw - 16, fy + 69, 14, 174, fill="#fae8d7", stroke=C_HV_BD, sw=1.0, rx=2, title="6\nR", title_color=C_HV_HDR, title_size=7.7)

    ax0, ay0 = fx + 24, fy + 69
    d.rect(
        ax0, ay0, 220, 128, fill="#d8f0ea", stroke=C_ANA_BD, sw=1.3, rx=3,
        title="4 × acim_column (204 × 146 µm)\n512 MIM caps · 2D S-R-R-S / R-S-S-R\nSolid met3 VSS Shield + Dummy Ring",
        subtitle="Zero digital routing over active MIM!",
        title_color=C_ANA_HDR, sub_color="#1d594f", title_size=8.9, sub_size=8.1,
    )
    for k in range(1, 4):
        lx = ax0 + k * 55
        d.svg_elems.append(f'<line x1="{lx:.1f}" y1="{ay0+2:.1f}" x2="{lx:.1f}" y2="{ay0+126:.1f}" stroke="{C_ANA_BD}" stroke-width="0.9" stroke-dasharray="3,2"/>')
    d.rect(
        ax0, ay0 + 130, 220, 32, fill="#ebf7f4", stroke="#125247", sw=1.2, rx=2,
        title="4 × ABBA compare + 8 × nvx (Non-MIM)",
        title_color="#0e4239", title_size=8.5, bold_title=True,
    )
    d.rect(
        ax0 + 34, ay0 + 164, 152, 34, fill=C_HV_ACC, stroke=C_HV_BD, sw=1.3, rx=3,
        title="VDDA 3.3V HV Strip", subtitle="Xls_vsel · Xvext_in · Xls_vg",
        title_color=C_HV_HDR, sub_color="#6b3b14", title_size=8.6, sub_size=7.9,
    )

    d.text(fx + fw / 2, fy + fh + 14, "◀────── 230.00 µm (≤ 240 µm) ──────▶", size=8.7, color="#333333", bold=True, anchor="middle")
    d.text(fx - 14, fy + fh / 2, "◀──── 239.10 µm (≤ 240 µm) ────▶", size=8.7, color="#333333", bold=True, anchor="middle", rotate=-90)

    # Verified Sign-Off KPI Cards
    kx, ky = 1302, Y_B3 + 42
    kpis = [
        ("Physical Verification (Top Macro)", "0 Magic drc(full) · 0 KLayout sky130A_mr.drc · Netgen LVS MATCH", "#e6f5f0", C_ANA_BD, C_ANA_HDR),
        ("Layout Tool Benchmark Winner", "gdsfactory 9.40.2 (667 µm², 0/0 DRC, MATCH) vs glayout (3× area, 24/28 DRC)", "#eef4fa", C_DIG_BD, C_DIG_HDR),
        ("Post-Layout PEX PVT (45 Corners)", "acim_column (2,624 caps): 45/45 PASS (720/720 midpoints), min 0.464 step", "#e6f5f0", C_ANA_BD, C_ANA_HDR),
        ("Post-Layout PEX Mismatch (16 MC)", "Seeds 101–108 at TT 1.80 V & SS 1.62 V/−40 °C: 16/16 PASS (min 0.456 step)", "#e6f5f0", C_ANA_BD, C_ANA_HDR),
        ("Full 8×4 Array PEX (9,628 Caps)", "5/5 corners (tt/ss/ff/sf/fs, VEXT=3.3 V): 200/200 PASS · 5.50 µW TT (22 pJ)", "#edf2fb", C_DIG_BD, C_DIG_HDR),
        ("Power & VEXT Off-Leakage", "Idle 3.39 nW TT / 42.94 nW FF 110 °C (884× ↓) · VEXT off-leak 0.0873 nA", "#fdf4ec", C_HV_BD, C_HV_HDR),
    ]
    for i, (kt, ks, bg, bd, tc) in enumerate(kpis):
        d.rect(
            kx, ky + i * 47, 468, 41, fill=bg, stroke=bd, sw=1.2, rx=6,
            title=kt, subtitle=ks, title_color=tc, sub_color="#2a3d3b",
            title_size=10.0, sub_size=8.8, align="left",
        )

    return d


def main():
    out_dir = Path(__file__).resolve().parent
    diag = build_diagram()
    drawio_path = out_dir / "ACIM_Architecture_Detailed.drawio"
    svg_path = out_dir / "ACIM_Architecture_Detailed.svg"
    diag.save_drawio(drawio_path)
    diag.save_svg(svg_path)
    print(f"Wrote {drawio_path} ({drawio_path.stat().st_size} B) and {svg_path} ({svg_path.stat().st_size} B)")


if __name__ == "__main__":
    main()
