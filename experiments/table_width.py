"""
Rough width estimate for a generated LaTeX table  (stage 11 review fix)
======================================================================

LaTeX is not installed on the build machine, so this estimates how wide a
`tabular` will print, to catch tables that would overflow a 3.5 in IEEE column.

Method (deliberately simple):
  * strip LaTeX markup from every cell to get the characters actually printed;
  * each column is as wide as its longest cell;
  * an average Times character is about half the font size wide (0.5 em);
  * add 2 x \\tabcolsep per column.
Calibrated on 2026-11-30 against the user's pdflatex run at IEEE dimensions
(old tables: footnotesize, default tabcolsep 6pt): see tests/test_paper_outputs.py.
It is an ESTIMATE — a final compile in the IEEEtran template is still required.
"""

from __future__ import annotations

import re

COLUMN_WIDTH_PT = 252.0        # IEEE column: (7.16 in - 0.17 in) / 2 = 3.495 in = 251.6 pt
PAGE_WIDTH_PT = 516.0          # 7.16 in
FONT_PT = {r"\footnotesize": 8.0, r"\scriptsize": 7.0, r"\small": 9.0, r"\normalsize": 10.0}
EM_FACTOR = 0.5                # average character width as a fraction of the font size


def visible(cell: str) -> str:
    """The characters a cell prints, with LaTeX commands removed."""
    c = cell
    c = re.sub(r"\\(?:textbf|mathrm|text|emph)\{([^{}]*)\}", r"\1", c)
    c = c.replace("$-$", "-").replace(r"\%", "%")
    c = re.sub(r"\\times", "x", c)
    c = re.sub(r"\\(?:delta|dagger|geq)", "d", c)
    c = re.sub(r"\\[a-zA-Z]+", "", c)          # any other command
    c = re.sub(r"[${}^_~\\]", "", c)
    return c.strip()


def table_settings(tex: str) -> tuple:
    """(font size in pt, tabcolsep in pt) declared in the table, with LaTeX defaults."""
    font = next((pt for cmd, pt in FONT_PT.items() if cmd in tex), 10.0)
    m = re.search(r"\\setlength\{\\tabcolsep\}\{([\d.]+)pt\}", tex)
    return font, float(m.group(1)) if m else 6.0


def estimate_width_pt(tex: str) -> float:
    """Estimated printed width of the table's tabular, in points."""
    font, sep = table_settings(tex)
    rows = [l for l in tex.splitlines()
            if l.rstrip().endswith("\\\\") and not l.lstrip().startswith("\\par")]
    cells = [[visible(c) for c in r.rstrip()[:-2].split(" & ")] for r in rows]
    ncol = max(len(r) for r in cells)
    widths = [max((len(r[i]) for r in cells if i < len(r)), default=0) for i in range(ncol)]
    return sum(widths) * font * EM_FACTOR + 2 * sep * ncol


def is_wide(tex: str) -> bool:
    return r"\begin{table*}" in tex
