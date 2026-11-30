"""
GreenLoop — offline SVG ward map (choropleth)  (SPEC §8)
=======================================================

Draws the 12 wards as a STYLISED hexagon grid (3 rows x 4), NOT real
geography. Each hexagon is coloured by the ward's per-capita footprint on a
5-step sequential, colourblind-safe scale (viridis: light yellow = low,
dark purple = high), with ward labels and a legend.

Pure text output — no libraries, no web fonts, no map tiles, no internet.
  render_svg(values, standalone=True)  -> a complete .svg file
  render_svg(values, standalone=False) -> an <svg> snippet to paste into HTML
Real GHMC ward boundaries are future work.
"""

from __future__ import annotations

import math
from xml.sax.saxutils import escape

# viridis, 5 steps, ordered LOW -> HIGH (light -> dark). Viridis is designed to
# stay distinguishable for common colour-vision deficiencies and in greyscale.
PALETTE = ["#fde725", "#5ec962", "#21918c", "#3b528b", "#440154"]
TEXT_ON = ["#000000", "#000000", "#ffffff", "#ffffff", "#ffffff"]   # readable label colour per step

ROWS, COLS = 3, 4
R = 58                                   # hexagon radius (centre to corner), in SVG units
HEX_W = math.sqrt(3) * R                 # width of a pointy-top hexagon
MARGIN, TITLE_H, LEGEND_W = 20, 40, 190


def hex_points(cx: float, cy: float, r: float = R) -> str:
    """Corner coordinates of a pointy-top hexagon, as an SVG 'points' string."""
    pts = []
    for i in range(6):
        a = math.radians(60 * i - 30)    # corners every 60 degrees, first one at -30
        pts.append(f"{cx + r * math.cos(a):.1f},{cy + r * math.sin(a):.1f}")
    return " ".join(pts)


def ward_centre(ward_id: int) -> tuple:
    """Ward ids 0..11 fill the grid row by row; every second row shifts right by half a hexagon."""
    row, col = divmod(ward_id, COLS)
    cx = MARGIN + HEX_W / 2 + col * HEX_W + (HEX_W / 2 if row % 2 else 0)
    cy = MARGIN + TITLE_H + R + row * 1.5 * R
    return cx, cy


def bin_edges(vmin: float, vmax: float, n: int = len(PALETTE)) -> list:
    """n equal-width classes between the lowest and highest ward value."""
    return [vmin + (vmax - vmin) * i / n for i in range(n + 1)]


def bin_index(value: float, edges: list) -> int:
    """Which colour class a value falls in (the top edge belongs to the last class)."""
    for i in range(len(edges) - 1):
        if value < edges[i + 1]:
            return i
    return len(edges) - 2


def render_svg(values: dict, title: str = "Per-capita carbon footprint by ward",
               unit: str = "t CO2e / person / yr", standalone: bool = True,
               subtitle: str = "Stylised layout - not real ward boundaries") -> str:
    """
    values: {ward_id: value} for all 12 wards (already in the display unit).
    Returns SVG text. standalone=True adds the XML header for a .svg file.
    """
    edges = bin_edges(min(values.values()), max(values.values()))
    grid_w = MARGIN * 2 + COLS * HEX_W + HEX_W / 2
    width = grid_w + LEGEND_W
    height = MARGIN * 2 + TITLE_H + R * 2 + (ROWS - 1) * 1.5 * R + 10

    parts = []
    if standalone:
        parts.append('<?xml version="1.0" encoding="UTF-8"?>')
    size = f'width="{width:.0f}" height="{height:.0f}" ' if standalone else 'width="100%" '
    parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" {size}viewBox="0 0 {width:.0f} {height:.0f}" '
                 f'role="img" aria-label="{escape(title)}" font-family="sans-serif">')
    parts.append(f'<title>{escape(title)}</title>')
    parts.append(f'<text x="{MARGIN}" y="{MARGIN + 16}" font-size="18" font-weight="bold">{escape(title)}</text>')
    parts.append(f'<text x="{MARGIN}" y="{MARGIN + 34}" font-size="11" fill="#555555">{escape(subtitle)}</text>')

    # ---- the 12 ward hexagons ----
    parts.append('<g id="wards">')
    for wid in sorted(values):
        cx, cy = ward_centre(wid)
        k = bin_index(values[wid], edges)
        label = f"Ward {wid}: {values[wid]:.2f} {unit}"
        parts.append(f'<g class="ward" data-ward="{wid}"><title>{escape(label)}</title>')
        parts.append(f'<polygon points="{hex_points(cx, cy)}" fill="{PALETTE[k]}" stroke="#ffffff" stroke-width="3"/>')
        parts.append(f'<text x="{cx:.1f}" y="{cy - 4:.1f}" text-anchor="middle" font-size="15" '
                     f'font-weight="bold" fill="{TEXT_ON[k]}">Ward {wid}</text>')
        parts.append(f'<text x="{cx:.1f}" y="{cy + 14:.1f}" text-anchor="middle" font-size="12" '
                     f'fill="{TEXT_ON[k]}">{values[wid]:.2f} t</text></g>')
    parts.append('</g>')

    # ---- legend ----
    lx, ly = grid_w, MARGIN + TITLE_H + 10
    parts.append('<g id="legend">')
    parts.append(f'<text x="{lx}" y="{ly}" font-size="12" font-weight="bold">{escape(unit)}</text>')
    for i, colour in enumerate(PALETTE):
        y = ly + 12 + i * 26
        parts.append(f'<rect x="{lx}" y="{y}" width="22" height="20" fill="{colour}" stroke="#999999"/>')
        parts.append(f'<text x="{lx + 30}" y="{y + 15}" font-size="12">{edges[i]:.2f} - {edges[i + 1]:.2f}</text>')
    parts.append('</g>')
    parts.append('</svg>')
    return "\n".join(parts)
