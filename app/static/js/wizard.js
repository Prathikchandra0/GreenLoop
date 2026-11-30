/* =========================================================================
   GreenLoop profile wizard (SPEC §14) — plain JavaScript, no libraries.
   What it does, in order:
     1. Shows one step (fieldset) at a time with Back / Next buttons.
     2. Keeps each slider and its number box in sync.
     3. Shows follow-up questions (AC hours, second-mode km) only when they
        apply; a revealed slider starts at a typical value, not 0.
     4. Copies answers onto the living house (data-* attributes; CSS draws).
     5. Asks the server for the footprint (POST /api/footprint) and moves the
        meter needle. The maths lives only on the server (footprint.py).
   The small decisions (counting choices, reading the server reply) are pure
   functions in meterlogic.js, which the Python tests run with Node.js.
   Without JavaScript the page still works: every step is shown at once.
   ========================================================================= */
(function () {
  "use strict";
  const form = document.getElementById("wizard");
  if (!form || !window.GLMeter) return;
  const M = window.GLMeter;

  const steps = Array.from(form.querySelectorAll("fieldset.step"));
  const dots = Array.from(form.querySelectorAll(".steps li"));
  const back = document.getElementById("back");
  const next = document.getElementById("next");
  const finish = document.getElementById("finish");
  const bar = document.getElementById("progress-bar");
  const house = form.querySelector("svg.house");
  let current = 0;

  /* ---------- 1. Steps ---------------------------------------------------- */
  function showStep(i, focus) {
    current = Math.max(0, Math.min(i, steps.length - 1));
    steps.forEach((s, k) => s.classList.toggle("active", k === current));
    dots.forEach((d, k) => {
      d.classList.toggle("done", k < current);
      if (k === current) d.setAttribute("aria-current", "step"); else d.removeAttribute("aria-current");
    });
    bar.style.width = ((current + 1) / steps.length * 100) + "%";
    back.hidden = current === 0;
    const last = current === steps.length - 1;
    next.hidden = last;
    finish.hidden = !last;
    if (!last) next.firstChild.textContent = steps[current].dataset.next || "Next";
    if (focus) form.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  // A gentle check before moving on: is every choice in this step answered?
  // (The server still validates everything on submit.)
  function stepIsComplete(step) {
    const names = new Set(Array.from(step.querySelectorAll("input[type=radio]")).map(r => r.name));
    for (const name of names) {
      if (!step.querySelector(`input[name="${name}"]:checked`)) {
        const label = document.getElementById("lbl-" + name);
        stepHint(step, `Please choose an option for “${label ? label.textContent : name}”.`);
        step.querySelector(`input[name="${name}"]`).focus();
        return false;
      }
    }
    stepHint(step, "");
    return true;
  }
  function stepHint(step, text) {
    let p = step.querySelector(".step-hint");
    if (!p) { p = document.createElement("p"); p.className = "error step-hint"; p.setAttribute("role", "alert"); step.appendChild(p); }
    p.textContent = text;
    p.hidden = !text;
  }
  next.addEventListener("click", () => { if (stepIsComplete(steps[current])) showStep(current + 1, true); });
  back.addEventListener("click", () => showStep(current - 1, true));
  form.addEventListener("keydown", (e) => {            // Enter moves on instead of submitting early
    if (e.key === "Enter" && e.target.tagName === "INPUT" && current < steps.length - 1) { e.preventDefault(); next.click(); }
  });

  /* ---------- 2. Sliders <-> number boxes --------------------------------- */
  function setNumber(name, v) {
    const box = document.getElementById(name);
    const range = form.querySelector(`input[type=range][data-for="${name}"]`);
    if (box) box.value = v;
    if (range) range.value = v;
  }
  form.querySelectorAll("input[type=range][data-for]").forEach((range) => {
    const box = document.getElementById(range.dataset.for);
    range.addEventListener("input", () => { box.value = range.value; });
    box.addEventListener("input", () => { if (box.value !== "") range.value = box.value; });
  });

  /* ---------- 3. Follow-up questions -------------------------------------- */
  function value(name) {
    const el = form.elements[name];
    return el ? el.value : "";                          // a radio group's .value is the checked option
  }
  function updateReveals() {
    form.querySelectorAll(".reveal[data-show-if]").forEach((box) => {
      const rule = box.dataset.showIf;                 // e.g. "has_ac=yes" or "secondary_mode!=none"
      const neg = rule.includes("!=");
      const [name, want] = rule.split(neg ? "!=" : "=");
      const show = neg ? value(name) !== want && value(name) !== "" : value(name) === want;
      const field = box.querySelector("input[type=number]");
      if (show && box.hidden && field) {
        // Just revealed: start at the typical value (e.g. 4 AC hours), like other sliders.
        setNumber(field.name, M.revealValue(field.value, box.dataset.typical || 0));
      }
      if (!show && field) setNumber(field.name, 0);    // a hidden question must not send a stale number
      box.hidden = !show;
    });
  }

  /* ---------- 4. The living house ----------------------------------------- */
  const VEHICLE = { car_petrol: "car", car_diesel: "car", car_cng: "car", car_electric: "car",
                    two_wheeler_petrol: "scooter", two_wheeler_electric: "scooter",
                    auto_rickshaw_cng: "auto", bus: "bus", metro_rail: "metro", walk_cycle: "walk" };
  function updateHouse() {
    if (!house) return;
    const set = (attr, v) => { if (v) house.setAttribute("data-" + attr, v); };
    set("dwelling", value("dwelling_type"));
    set("ac", value("has_ac"));
    set("light", value("lighting_type"));
    set("vehicle", VEHICLE[value("primary_mode")]);
    set("people", String(Math.max(1, Math.min(8, parseInt(value("household_size") || "4", 10) || 1))));
    set("bins", value("segregates_waste") === "yes" ? "segregated" : (value("segregates_waste") ? "mixed" : ""));
    set("compost", value("composts"));
    set("diet", value("diet_type"));
  }

  /* ---------- 5. The carbon meter ----------------------------------------- */
  const meter = document.getElementById("meter");
  const needle = meter.querySelector(".needle");
  const out = document.getElementById("meter-value");
  const delta = document.getElementById("meter-delta");
  const basis = document.getElementById("meter-basis");
  const note = document.getElementById("meter-note");
  const MAX = Number(meter.dataset.max);
  const groups = Array.from(new Set(Array.from(form.querySelectorAll("input[type=radio]")).map(r => r.name)));
  let shown = null, timer = null, lastRequest = 0, deltaTimer = null;

  // How many choice questions are answered — recounted on EVERY change.
  function updateCount() {
    const chosen = groups.filter(n => form.querySelector(`input[name="${n}"]:checked`)).length;
    basis.textContent = M.choiceSummary(chosen, groups.length);
  }

  function moveNeedle(kg) {
    const angle = Math.min(kg, MAX) / MAX * 180;    // 0 kg = left, MAX = right; CSS eases the turn
    needle.style.transform = `rotate(${angle}deg)`;
    const change = M.changeLabel(shown, kg);
    out.textContent = Math.round(kg).toLocaleString("en-IN");
    if (change) {                                      // briefly show how much the last answer changed it
      delta.textContent = change + " kg";
      delta.classList.toggle("up", change.startsWith("+"));
      delta.hidden = false;
      clearTimeout(deltaTimer);
      deltaTimer = setTimeout(() => { delta.hidden = true; }, 2200);
    }
    shown = kg;
  }

  function markFields(names) {
    form.querySelectorAll(".needs-attention").forEach(el => el.classList.remove("needs-attention"));
    names.forEach((n) => {
      const el = document.getElementById(n) || form.querySelector(`[name="${n}"]`);
      const field = el && el.closest(".field");
      if (field) field.classList.add("needs-attention");
    });
  }

  function askServer() {
    const id = ++lastRequest;                          // ignore replies that arrive out of order
    fetch("/api/footprint", { method: "POST", body: new FormData(form) })
      .then(r => r.json().then(body => ({ ok: r.ok, body })))
      .then(({ ok, body }) => {
        if (id !== lastRequest) return;
        const res = M.previewResult(ok, body);
        if (res.update) moveNeedle(res.value);
        meter.classList.toggle("stale", !res.update); // greyed number = out of date
        note.textContent = res.note;
        note.hidden = !res.note;
        markFields(res.update ? [] : res.fields);
      })
      .catch(() => { meter.classList.add("stale"); note.textContent = "Could not update just now."; note.hidden = false; });
  }

  function changed() {
    updateReveals();
    updateHouse();
    updateCount();                                     // immediate, not waiting for the server
    clearTimeout(timer);
    timer = setTimeout(askServer, 250);                // wait for the user to pause
  }
  form.addEventListener("input", changed);
  form.addEventListener("change", changed);

  /* ---------- Start ------------------------------------------------------- */
  const firstError = steps.findIndex(s => s.querySelector(".error"));
  showStep(firstError >= 0 ? firstError : 0, false);
  changed();
})();
