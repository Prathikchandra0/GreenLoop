"""Stage 11: figures and tables are regenerated from results/ only, and match it."""

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = [ROOT / "experiments" / "make_figures.py", ROOT / "experiments" / "make_tables.py"]
FIGURES = ["fig_strategy_comparison", "fig_theoretical_vs_realised", "fig_gain_vs_budget",
           "fig_ablation", "fig_adoption_model", "fig_ward_map"]
TABLES = ["tab_validation", "tab_adoption", "tab_strategies", "tab_hypotheses", "tab_ablation",
          "tab_no_budget", "tab_sensitivity", "tab_wards", "tab_quiz"]


def results_hash():
    h = hashlib.sha256()
    for f in sorted((ROOT / "results").iterdir()):
        h.update(f.name.encode()); h.update(f.read_bytes())
    return h.hexdigest()


@pytest.fixture(scope="module")
def regenerated():
    before = results_hash()
    for s in SCRIPTS:
        subprocess.run([sys.executable, str(s)], check=True, cwd=ROOT, capture_output=True)
    return before, results_hash()


def test_scripts_never_import_the_simulation():
    for s in SCRIPTS:
        imports = [l for l in s.read_text(encoding="utf-8").splitlines() if re.match(r"\s*(from|import)\s", l)]
        assert not any("greenloop" in l or "sklearn" in l for l in imports), s.name


def test_regeneration_leaves_results_untouched(regenerated):
    before, after = regenerated
    assert before == after


def test_all_outputs_exist_with_embedded_fonts(regenerated):
    for f in FIGURES:
        pdf = ROOT / "figures" / "paper" / f"{f}.pdf"
        assert pdf.exists() and (ROOT / "figures" / "paper" / f"{f}.png").exists()
        data = pdf.read_bytes()
        assert b"/FontFile2" in data          # TrueType (Type 42) fonts embedded, as IEEE requires
    for t in TABLES:
        assert (ROOT / "paper" / "tables" / f"{t}.tex").exists()


def test_table_numbers_match_results(regenerated):
    e2 = json.load(open(ROOT / "results" / "exp2_summary.json"))
    c = json.load(open(ROOT / "results" / "exp1_ceilings.json"))
    strat = (ROOT / "paper" / "tables" / "tab_strategies.tex").read_text(encoding="utf-8")
    for k in ["random", "max_saving", "cost_effective", "greenloop"]:
        assert f"{e2['strategies'][k]['mean_realised_kg']:.2f}" in strat
    hyp = (ROOT / "paper" / "tables" / "tab_hypotheses.tex").read_text(encoding="utf-8")
    assert "+0.44" in hyp and "0.337" in hyp and "not supported" in hyp
    adop = (ROOT / "paper" / "tables" / "tab_adoption.tex").read_text(encoding="utf-8")
    assert f"{c['oracle_auc_with_noise']:.3f}" in adop and f"{c['oracle_auc_without_noise']:.3f}" in adop
    assert "accuracy" not in adop.lower() and "precision" not in adop.lower()   # SPEC §6 reporting rule


def test_tables_are_balanced_latex(regenerated):
    for t in TABLES:
        tex = (ROOT / "paper" / "tables" / f"{t}.tex").read_text(encoding="utf-8")
        assert tex.count(r"\begin{") == tex.count(r"\end{")
        assert tex.count("$") % 2 == 0, t
        assert "Section~X" not in tex and "TODO" not in tex
        cols = len(re.search(r"\\begin\{tabular\}\{([a-z]+)\}", tex).group(1))
        for line in tex.splitlines():
            if line.endswith(r"\\") and not line.startswith(r"\par"):
                assert line.count(" & ") == cols - 1, (t, line)
