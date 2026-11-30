/* =========================================================================
   GreenLoop meter logic — small PURE functions (no page access).
   Used by wizard.js in the browser, and tested from Python with Node.js
   (tests/test_meterlogic.py), so the behaviour is checked automatically.
   ========================================================================= */
(function (root) {
  "use strict";

  /**
   * The line under the meter saying how much of the number rests on real answers.
   * total  = number of choice questions (tile groups), chosen = how many are answered.
   * Sliders start at typical values, so they are not counted as answers.
   */
  function choiceSummary(chosen, total) {
    if (total > 0 && chosen >= total) return "Based on all your choices. Sliders show your values.";
    return `Based on ${chosen} of ${total} choices so far. Sliders start at typical values.`;
  }

  /**
   * What the meter should do with a server reply.
   *   ok:   HTTP status was 2xx
   *   body: the JSON reply ({per_person_kg, hints} or {errors})
   * Returns { update: bool, value, note, fields } where `fields` are the questions
   * to highlight. On an error the old number stays but is marked out of date.
   */
  function previewResult(ok, body) {
    if (ok && body && typeof body.per_person_kg === "number") {
      const hints = body.hints || {};
      const firstHint = Object.values(hints)[0] || "";
      return { update: true, value: body.per_person_kg, note: firstHint, fields: Object.keys(hints) };
    }
    const fields = body && body.errors ? Object.keys(body.errors) : [];
    return { update: false, value: null, note: "Finish the highlighted answer to update.", fields: fields };
  }

  /**
   * The value a slider should jump to when its question is revealed:
   * keep what the user typed, otherwise use the typical value (e.g. 4 AC hours).
   */
  function revealValue(current, typical) {
    const n = Number(current);
    return (current === "" || current === null || Number.isNaN(n) || n === 0) ? String(typical) : String(current);
  }

  /** Signed change for the small "+533" label next to the meter value. */
  function changeLabel(before, after) {
    if (before === null || before === undefined) return "";
    const d = Math.round(after - before);
    if (d === 0) return "";
    return (d > 0 ? "+" : "−") + Math.abs(d).toLocaleString("en-IN");
  }

  const api = { choiceSummary, previewResult, revealValue, changeLabel };
  if (typeof module !== "undefined" && module.exports) module.exports = api;   // Node (tests)
  else root.GLMeter = api;                                                     // browser
})(this);
