"""Tests for Module 4 — ward aggregation, main-problem threshold, SVG map (SPEC §8)."""

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from greenloop import community as cm                                     # noqa: E402
from greenloop.datagen import generate_population                          # noqa: E402
from greenloop.footprint import DOMAINS, compute_footprints, load_factors  # noqa: E402
from greenloop.quiz import TOPICS, load_bank, simulate_quiz_scores         # noqa: E402
from greenloop.svgmap import PALETTE, bin_edges, bin_index, render_svg     # noqa: E402

SVG = "{http://www.w3.org/2000/svg}"


@pytest.fixture(scope="module")
def city():
    pop = generate_population(600, seed=42)
    fp = compute_footprints(pop, load_factors())
    quiz = simulate_quiz_scores(pop, load_bank(), seed=42)
    return pop, fp, quiz, cm.ward_table(pop, fp, quiz)


def test_aggregation_sums_back_to_the_city(city):
    pop, fp, _, wards = city
    assert len(wards) == 12
    assert wards["households"].sum() == len(pop)
    assert wards["people"].sum() == pop["household_size"].sum()
    for d in DOMAINS + ["total"]:
        # ward per-capita x ward people, summed over wards = city total emissions
        assert (wards[f"{d}_kg_pc"] * wards["people"]).sum() == pytest.approx(fp[d].sum())
    c = cm.city_per_capita(pop, fp)
    assert c["total"] == pytest.approx(fp["total"].sum() / pop["household_size"].sum())


def test_ward_per_capita_matches_hand_calculation(city):
    pop, fp, quiz, wards = city
    m = pop["ward_id"] == 3
    expected = fp.loc[m, "total"].sum() / pop.loc[m, "household_size"].sum()
    assert wards.set_index("ward_id").loc[3, "total_kg_pc"] == pytest.approx(expected)
    q = quiz.set_index("user_id").loc[pop.loc[m, "user_id"], "quiz_waste"].mean()
    assert wards.set_index("ward_id").loc[3, "quiz_waste"] == pytest.approx(q)


@pytest.mark.parametrize("ratios, threshold, expected", [
    ({"transport": 2.1, "electricity": 0.9}, 1.10, "transport"),
    ({"transport": 1.09, "electricity": 1.02}, 1.10, cm.NO_STANDOUT),
    ({"transport": 1.10, "electricity": 1.02}, 1.10, "transport"),     # exactly 1.10 counts
    ({"waste": 1.07, "water": 1.01}, 1.05, "waste"),
    ({"waste": 1.07, "water": 1.01}, 1.20, cm.NO_STANDOUT),
])
def test_main_problem_threshold(ratios, threshold, expected):
    assert cm.main_problem(ratios, threshold)[0] == expected


def test_weakest_topic_and_priority_line():
    row = pd.Series({f"quiz_{t}": 0.6 for t in TOPICS} | {"quiz_water": 0.3})
    assert cm.weakest_topic(row) == "water"
    line = cm.priority_line(7, "transport", 2.13, "transport", ["T7", "T1", "T3"])
    assert line == "Ward 7: transport 2.1x city average, weakest topic transport; most-recommended actions: T7, T1, T3"
    assert cm.NO_STANDOUT in cm.priority_line(2, cm.NO_STANDOUT, 1.04, "waste", ["W5"])


def test_recommendation_shares():
    pop = pd.DataFrame({"user_id": [0, 1, 2, 3], "ward_id": [0, 0, 1, 1]})
    recs = pd.DataFrame({"user_id": [0, 1, 2, 3], "actions": ["E1 T1", "E1", "W5", ""]})
    s = cm.recommendation_shares(recs, pop)
    assert s.loc[0, "E1"] == 1.0 and s.loc[0, "T1"] == 0.5
    assert s.loc[1, "W5"] == 0.5 and s.loc[1, "E1"] == 0.0


@pytest.mark.parametrize("standalone", [True, False])
def test_svg_is_valid_xml_with_12_wards_and_legend(standalone):
    values = {w: 1.3 + 0.05 * w for w in range(12)}
    root = ET.fromstring(render_svg(values, standalone=standalone).encode("utf-8"))
    assert root.tag == f"{SVG}svg"
    wards = [g for g in root.iter(f"{SVG}g") if g.get("class") == "ward"]
    assert len(wards) == 12 and len(root.findall(f".//{SVG}polygon")) == 12
    legend = [g for g in root.iter(f"{SVG}g") if g.get("id") == "legend"]
    assert len(legend) == 1 and len(legend[0].findall(f"{SVG}rect")) == len(PALETTE)
    text = render_svg(values, standalone=standalone)
    assert "http://" not in text.replace("http://www.w3.org/2000/svg", "")   # nothing external
    assert "<link" not in text and "@import" not in text and "<image" not in text


def test_colour_bins():
    edges = bin_edges(1.0, 2.0)
    assert bin_index(1.0, edges) == 0 and bin_index(2.0, edges) == len(PALETTE) - 1
    assert bin_index(1.5, edges) == 2
