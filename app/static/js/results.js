/* =========================================================================
   Results page: the WHAT-IF (SPEC §14) — plain JavaScript, no libraries.
   When "Try it on my house" is ticked on plan cards:
     * the living house shows those actions (data-actions on the SVG),
     * the meter needle and number drop to the new kg per person,
     * a line under the meter gives the new bill total.
   It uses only numbers already on the page (each card's data-saving and the
   bill's per-domain totals). Like the study, savings in one area can never
   remove more than that area's footprint (the per-domain cap).
   Nothing is sent to the server or stored: trying is not committing.
   ========================================================================= */
(function () {
  "use strict";
  const box = document.getElementById("whatif");
  const house = document.querySelector(".results-side svg.house");
  const meter = document.getElementById("meter");
  if (!box || !house || !meter) return;
  const M = window.GLMeter;

  const total = Number(box.dataset.total);
  const people = Number(box.dataset.people);
  const domains = JSON.parse(box.dataset.domains);    // e.g. {"electricity": 1278, ...}
  const needle = meter.querySelector(".needle");
  const out = document.getElementById("meter-value");
  const delta = document.getElementById("meter-delta");
  const MAX = Number(meter.dataset.max);
  let shown = total / people;
  let deltaTimer = null;

  function cut(ticked) {
    // Add the savings per area, then cap each area at its own footprint.
    const byDomain = {};
    ticked.forEach((card) => {
      const d = card.dataset.domain;
      byDomain[d] = (byDomain[d] || 0) + Number(card.dataset.saving);
    });
    return Object.keys(byDomain).reduce((sum, d) => sum + Math.min(byDomain[d], domains[d] || 0), 0);
  }

  function update() {
    const cards = Array.from(document.querySelectorAll(".plan-card"));
    cards.forEach(c => c.classList.toggle("trying", c.querySelector("input.whatif").checked));
    const ticked = cards.filter(c => c.classList.contains("trying"));

    // House: the ticked actions (plants appear with any action), same tokens as My actions.
    const ids = ticked.map(c => c.dataset.action);
    house.setAttribute("data-actions", ids.length ? ids.concat("plants").join(" ") : "");

    // Meter + bill line.
    const saved = cut(ticked);
    const perPerson = (total - saved) / people;
    needle.style.transform = `rotate(${Math.min(perPerson, MAX) / MAX * 180}deg)`;
    const change = M ? M.changeLabel(shown, perPerson) : "";
    out.textContent = Math.round(perPerson).toLocaleString("en-IN");
    if (change) {
      delta.textContent = change + " kg";
      delta.classList.toggle("up", change.startsWith("+"));
      delta.hidden = false;
      clearTimeout(deltaTimer);
      deltaTimer = setTimeout(() => { delta.hidden = true; }, 2200);
    }
    shown = perPerson;
    box.hidden = ids.length === 0;
    document.getElementById("whatif-total").textContent = Math.round(total - saved).toLocaleString("en-IN");
    document.getElementById("whatif-cut").textContent = Math.round(saved).toLocaleString("en-IN");
  }

  document.querySelectorAll("input.whatif").forEach(cb => cb.addEventListener("change", update));
})();
