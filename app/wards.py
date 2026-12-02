"""
GreenLoop app — data for the Community page's hex ward map
=========================================================

Reads the ward table written by experiments/exp5_community.py (results/ is only
READ here, never written) and lays the 12 wards out as hexagons: 3 rows of 4,
every second row shifted half a hexagon to the right, like a honeycomb.
The layout is stylised: these are NOT real ward boundaries.
"""

from __future__ import annotations

import csv
import math
from pathlib import Path

R = 46                                  # hexagon "radius" (centre to corner), in SVG units
W = math.sqrt(3) * R                    # width of a pointy-top hexagon
# Colour steps for "per-person footprint compared with the city average".
# Light to dark kumkum; each text colour reaches 4.5:1 on its fill (contrast checked in SPEC §14).
STEPS = [(0.95, "#F8E3E6", "#1F2A52", "below 0.95x"),
         (1.05, "#EFB9C0", "#1F2A52", "0.95-1.05x"),
         (1.15, "#C9606E", "#0B0F18", "1.05-1.15x"),
         (math.inf, "#B83242", "#FFFFFF", "1.15x or more")]
DOMAIN_WORDS = {"electricity": "electricity", "transport": "travel", "diet": "food",
                "waste": "waste", "water": "water", "none": "no single area"}


def hex_points(cx: float, cy: float) -> str:
    """The 6 corners of a pointy-top hexagon centred on (cx, cy), as an SVG points string."""
    pts = []
    for k in range(6):
        a = math.radians(60 * k - 90)                 # start at the top corner
        pts.append(f"{cx + R * math.cos(a):.1f},{cy + R * math.sin(a):.1f}")
    return " ".join(pts)


def load_wards(results_dir: Path, city_kg: float | None) -> list[dict]:
    """One dict per ward: numbers from exp5, plus the hexagon position and colour."""
    path = results_dir / "exp5_ward_table.csv"
    if not path.exists():
        return []
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    city = city_kg or (sum(float(r["total_kg_pc"]) * int(r["people"]) for r in rows)
                       / sum(int(r["people"]) for r in rows))
    out = []
    for r in rows:
        i = int(r["ward_id"])
        row, col = divmod(i, 4)
        cx = 8 + W / 2 + col * W + (row % 2) * W / 2  # odd rows shift right by half a hexagon
        cy = 8 + R + row * 1.5 * R                    # rows overlap by a quarter (honeycomb)
        kg = float(r["total_kg_pc"])
        ratio = kg / city
        fill, text, _ = next((f, t, lbl) for top, f, t, lbl in STEPS if ratio < top)
        problem = r["main_problem_at_1.10"] or "none"
        out.append({
            "id": i, "cx": round(cx, 1), "cy": round(cy, 1), "points": hex_points(cx, cy),
            "fill": fill, "text": text, "kg": kg, "ratio": ratio,
            "households": int(r["households"]), "archetype": r["ward_archetype"].replace("_", " "),
            "problem": DOMAIN_WORDS.get(problem, problem),
            "problem_ratio": float(r[f"ratio_{problem}"]) if problem in DOMAIN_WORDS and problem != "none" else None,
            "weakest_topic": r["weakest_topic"], "top_actions": r["top_actions"].split(),
        })
    return out


def map_size() -> tuple[float, float]:
    """viewBox width and height that fit 3 rows of 4 hexagons plus the half-shift."""
    return round(16 + 4.5 * W, 1), round(16 + 2 * R + 2 * 1.5 * R, 1)


def leaderboard(progress: dict, min_people: int = 3) -> tuple[list, list]:
    """
    Wards ranked by the share of committed actions marked done. A ward is ranked
    only when at least `min_people` participants there have committed to
    something, so no one person's progress can be read off the board.
    Returns (ranked, too_few) where too_few lists ward ids not shown yet.
    """
    ranked, too_few = [], []
    for ward, p in progress.items():
        if p["people"] >= min_people:
            ranked.append({"ward": ward, "share": p["done"] / p["committed"],
                           "done": p["done"], "committed": p["committed"], "people": p["people"]})
        else:
            too_few.append(ward)
    ranked.sort(key=lambda x: (-x["share"], x["ward"]))
    return ranked, sorted(too_few)
