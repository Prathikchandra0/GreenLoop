"""
Tests for the wizard's browser-side meter logic (app/static/js/meterlogic.js).

The functions are plain JavaScript with no page access, so Node.js can run them
directly. These tests are skipped (not failed) on a machine without Node.js.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
LOGIC = ROOT / "app" / "static" / "js" / "meterlogic.js"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js not installed")


def js(expr: str):
    """Evaluate `expr` with the meter logic loaded as M; return the JSON result."""
    script = f"const M = require({json.dumps(str(LOGIC))}); console.log(JSON.stringify({expr}));"
    out = subprocess.run([NODE, "-e", script], capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(out.stdout)


def test_choice_count_updates_with_each_answer():
    # The line under the meter changes as choices are made (no server needed).
    assert js("M.choiceSummary(0, 9)") == "Based on 0 of 9 choices so far. Sliders start at typical values."
    assert js("M.choiceSummary(3, 9)") == "Based on 3 of 9 choices so far. Sliders start at typical values."
    assert js("M.choiceSummary(9, 9)") == "Based on all your choices. Sliders show your values."


def test_server_error_shows_the_note_and_keeps_the_old_number():
    res = js("M.previewResult(false, {errors: {household_size: 'must be between 1 and 20'}})")
    assert res["update"] is False                                  # needle stays, marked out of date
    assert res["note"] == "Finish the highlighted answer to update."
    assert res["fields"] == ["household_size"]                     # this question gets highlighted


def test_good_reply_moves_the_meter_and_passes_on_hints():
    res = js("M.previewResult(true, {per_person_kg: 1596.3, hints: {ac_hours_day: 'Using a typical 4 hours a day until you set it.'}})")
    assert res["update"] is True and res["value"] == 1596.3
    assert res["note"].startswith("Using a typical 4 hours")


def test_revealed_slider_starts_at_the_typical_value():
    assert js("M.revealValue('0', 4)") == "4"          # AC hours revealed at 0 -> typical 4
    assert js("M.revealValue('', 4)") == "4"
    assert js("M.revealValue('6', 4)") == "6"          # the user's own value is kept


def test_change_label():
    assert js("M.changeLabel(null, 1350)") == ""
    assert js("M.changeLabel(1350, 1882.5)") == "+533"
    assert js("M.changeLabel(1883, 1350)") == "−533"     # JS rounds halves up, so avoid .5 here
