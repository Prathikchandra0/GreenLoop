"""
GreenLoop app — simple bar charts drawn as inline SVG on the server.
No JavaScript, no chart library, no internet: the browser just displays the SVG.
"""

from __future__ import annotations

from xml.sax.saxutils import escape


def bar_chart(items: list, unit: str, max_value: float | None = None,
              colour: str = "#21918c", width: int = 560, label_w: int = 120,
              value_fmt: str = "{:.0f}", value_room: int = 150) -> str:
    """
    Horizontal bars. items = [(label, value), ...]. Returns an <svg> string.
    max_value fixes the scale (e.g. 1.0 for knowledge scores); default = largest value.
    """
    bar_h, gap, top = 22, 10, 6
    height = top + len(items) * (bar_h + gap)
    top_value = max_value if max_value else max((v for _, v in items), default=1) or 1
    # Leave `value_room` px to the right of the longest bar for its value label
    # (e.g. "3533 kg CO2e/yr"), so the label is never cut off.
    plot_w = width - label_w - value_room
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="100%" viewBox="0 0 {width} {height}" '
             f'role="img" aria-label="{escape(unit)} bar chart" font-family="sans-serif" font-size="13">']
    for i, (label, value) in enumerate(items):
        y = top + i * (bar_h + gap)
        w = max(1.0, plot_w * value / top_value)
        parts.append(f'<text x="{label_w - 8}" y="{y + 16}" text-anchor="end">{escape(label)}</text>')
        parts.append(f'<rect x="{label_w}" y="{y}" width="{w:.1f}" height="{bar_h}" fill="{colour}" rx="3">'
                     f'<title>{escape(label)}: {value_fmt.format(value)} {escape(unit)}</title></rect>')
        parts.append(f'<text x="{label_w + w + 6:.1f}" y="{y + 16}">{value_fmt.format(value)} {escape(unit)}</text>')
    parts.append("</svg>")
    return "\n".join(parts)
