"""Stage 12: the paper kit matches results/ exactly and contains no finished prose."""

import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper"
KIT_DOCS = [PAPER / "outline.md", PAPER / "limitations.md", PAPER / "titles.md", ROOT / "report" / "outline.md"]

# Numbers that legitimately appear in the kit without being results: counts and
# design constants fixed in SPEC, statistical thresholds, years, cited figures.
ALLOWED = {
    0.02,                     # ECE gate (SPEC §6 addendum)
    0.75,                     # the original (replaced) AUC target / quiz r target
    0.147, 0.33, 0.474,       # Romano et al. Cliff's delta thresholds
    0.5,                      # classification threshold mentioned as NOT reported
    0.7,                      # g(k) = 0.3 + 0.7 k
    1.05, 1.10, 1.20,         # ward main-problem thresholds
    4.7, 13.3,                # SDG targets
    27.0, 39.0,               # Armitage & Conner (2001), quoted from the abstract
    5.5,                      # MNRE FAQ: 4 to 5.5 units per kWp per clear day (cited figure)
    18.0, 25.0, 30.0, 60.0,   # reference-count target (18-25); pilot size (30-60)
    70.0, 85.0,               # 70/15/15 split
    95.0,                     # "95% CI" confidence level
    42.0,                     # random seed
    50.0, 100.0,              # exp4 budget sweep settings written as "50k", "100k"
}


def numbers_md():
    """{value (float) for every number in numbers.md}, plus the set of IDs."""
    vals, ids = set(), set()
    for line in (PAPER / "numbers.md").read_text(encoding="utf-8").splitlines():
        m = re.match(r"\| `([^`]+)` \| ([^|]+) \|", line)
        if m:
            ids.add(m.group(1))
            for tok in re.findall(r"-?\d[\d,]*\.?\d*", m.group(2)):
                vals.add(abs(float(tok.replace(",", ""))))
    return vals, ids


def numbers_in(text):
    text = re.sub(r"\[[a-z0-9_.]+\]", " ", text)                  # [id] references
    text = re.sub(r"`[^`]*`", " ", text)                             # code/keys/paths
    text = re.sub(r"\b(19|20)\d\d(-\d\d-\d\d)?\b", " ", text)        # years and dates
    text = re.sub(r"§\s*\d+(\.\d+)?", " ", text)                     # SPEC section refs
    text = re.sub(r"(?m)^\s*-\s*\**\d+\.\d+\s", "- ", text)       # report section numbers, e.g. "- 4.2 Data flow"
    text = re.sub(r"Python \d+\.\d+", " ", text)                    # software version
    text = text.replace("−", "-")
    # A number not glued to a letter/underscore on its left (excludes E3, H1, beta1, QC5 ...)
    toks = re.findall(r"(?<![A-Za-z_\d.])\d[\d,]*(?:\.\d+)?", text)
    return [float(t.replace(",", "")) for t in toks]


def academic_sections():
    s = (ROOT / "docs" / "ACADEMIC.md").read_text(encoding="utf-8")
    part_d = s[s.index("## PART D"):s.index("## PART E")]
    note = s[s.index("> **Updated 2026-11-30"):s.index("**Target length:**")]
    return part_d + note


@pytest.fixture(scope="module")
def nums():
    subprocess.run([sys.executable, str(ROOT / "experiments" / "make_numbers.py")], check=True,
                   cwd=ROOT, capture_output=True)
    return numbers_md()


@pytest.mark.parametrize("doc", KIT_DOCS + ["ACADEMIC"], ids=lambda d: getattr(d, "name", d))
def test_every_number_in_the_kit_comes_from_numbers_md(nums, doc):
    vals, _ = nums
    text = academic_sections() if doc == "ACADEMIC" else doc.read_text(encoding="utf-8")
    bad = sorted({n for n in numbers_in(text)
                  if not (n <= 30 and n == int(n))           # small counts: 3 per topic, 12 wards, 28 actions...
                  and n not in ALLOWED and abs(n) not in vals})
    assert not bad, f"{getattr(doc, 'name', doc)}: numbers not in numbers.md: {bad}"


def test_every_number_id_referenced_exists(nums):
    _, ids = nums
    for doc in KIT_DOCS:
        refs = set(re.findall(r"\[([a-z0-9_]+(?:\.[a-z0-9_]+)+)\]", doc.read_text(encoding="utf-8")))
        missing = {r for r in refs if r not in ids}
        assert not missing, (doc.name, missing)


def test_every_cited_key_is_in_refs_bib():
    bib = (PAPER / "refs.bib").read_text(encoding="utf-8")
    keys = set(re.findall(r"@\w+\{([^,]+),", bib))
    for doc in KIT_DOCS + [ROOT / "docs" / "ACADEMIC.md"]:
        cited = set(re.findall(r"`([a-z_]+\d{4}[a-z]*)`", doc.read_text(encoding="utf-8")))
        assert cited <= keys, (doc.name, cited - keys)


def test_every_bib_entry_says_how_it_was_checked():
    bib = (PAPER / "refs.bib").read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(bib):
        if line.startswith("@"):
            before = " ".join(bib[max(0, i - 6):i])
            assert re.search(r"VERIFIED|NOT-VERIFIED|PARTLY-VERIFIED|None of these could be opened", before), line


def test_main_tex_has_structure_but_no_prose():
    tex = (PAPER / "main.tex").read_text(encoding="utf-8")
    body = tex[tex.index(r"\begin{document}"):]
    for line in body.splitlines():
        s = line.strip()
        # Allowed: blank, comments, LaTeX commands, braces, and TODO placeholders (e.g. "TODO: emails").
        if not s or s.startswith("%") or s.startswith("\\") or s in {"}", "{"} or s.startswith("TODO"):
            continue
        pytest.fail(f"prose found in main.tex: {s!r}")
    for t in (PAPER / "tables").glob("*.tex"):
        assert rf"\input{{tables/{t.stem}}}" in tex, t.stem
    for f in (ROOT / "figures" / "paper").glob("*.pdf"):
        assert rf"\includegraphics[width=" in tex and f"{{{f.stem}}}" in tex, f.stem
    assert tex.count("% TODO: students write this") >= 10


def test_acknowledgement_names_the_ai_and_the_uses():
    ack = (PAPER / "acknowledgement_draft.txt").read_text(encoding="utf-8")
    assert "Claude (Anthropic)" in ack
    for word in ["code", "experiments", "figures", "tables", "acknowledgments section"]:
        assert word in ack, word


def test_illustrative_example_is_marked_everywhere():
    assert "ILLUSTRATIVE ONLY" in (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    assert "ILLUSTRATIVE ONLY" in (ROOT / "docs" / "ACADEMIC.md").read_text(encoding="utf-8")


def test_refs_bib_parses_cleanly():
    """
    Simple structural check matching what bibtex needs (user-reported errors, 2026-11-30):
      * bibtex treats ANY "@" outside an entry as the start of a new entry, so no comment
        line (or other text between entries) may contain "@";
      * braces must balance, and every entry must be closed before the next one starts;
      * entry types for which bibtex requires a year must have a year field.
    """
    text = (PAPER / "refs.bib").read_text(encoding="utf-8")
    depth, entries, entry_type, fields = 0, 0, None, set()
    needs_year = {"article", "inproceedings", "incollection", "techreport", "manual", "book"}
    missing_year = []
    for n, line in enumerate(text.splitlines(), 1):
        if depth == 0:
            assert "@" not in line or re.match(r"@\w+\{[^,\s]+,\s*$", line), \
                f"line {n}: '@' outside an entry start (bibtex reads it as a new entry): {line!r}"
            assert line.strip() != "}", f"line {n}: stray closing brace"
            m = re.match(r"@(\w+)\{", line)
            if m:
                entries += 1
                entry_type, fields = m.group(1).lower(), set()
        else:
            f = re.match(r"\s*(\w+)\s*=", line)
            if f:
                fields.add(f.group(1).lower())
        for ch in line:
            depth += (ch == "{") - (ch == "}")
            assert depth >= 0, f"line {n}: more closing than opening braces"
        if depth == 0 and entry_type:
            if entry_type in needs_year and "year" not in fields:
                missing_year.append(n)
            entry_type = None
    assert depth == 0, "unclosed entry at end of file"
    assert entries == len(re.findall(r"^@\w+\{", text, flags=re.M)) >= 30
    assert not missing_year, f"entries without a year ending at lines {missing_year}"
