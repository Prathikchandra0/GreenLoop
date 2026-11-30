/* =========================================================================
   Welcome page: the living house plays ONE short "before -> after" sequence.
   The page is served already in the AFTER state (LED light, solar panels,
   plant, clear sky), so without JavaScript, or with reduced motion, people
   simply see the final picture. This script:
     1. sets the BEFORE state (grey, CO2 clouds, warm old bulbs, no panels),
     2. then, step by step: bulbs -> LED, panels arrive, plant grows,
        clouds fade and colour returns.
   It plays once per browser session (sessionStorage), never on a loop.
   ========================================================================= */
(function () {
  "use strict";
  const house = document.querySelector(".hero svg.house");
  if (!house) return;
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let played = false;
  try { played = sessionStorage.getItem("gl-intro-played") === "1"; } catch (e) { /* storage off: just play */ }
  if (reduce || played) return;                       // keep the final picture as served

  const actions = (house.getAttribute("data-actions") || "").split(/\s+/).filter(Boolean);
  const without = (list, item) => list.filter(a => a !== item);

  // BEFORE: grey, CO2 clouds, warm old bulbs, no panels, no plant (no transition yet).
  house.classList.add("no-anim", "grey");
  house.setAttribute("data-clouds", "co2");
  house.setAttribute("data-light", "incandescent");
  house.setAttribute("data-actions", without(without(actions, "E3"), "plants").join(" "));
  void house.getBoundingClientRect();                 // let the browser draw the before state first
  house.classList.remove("no-anim");

  const steps = [
    [700,  () => house.setAttribute("data-light", "all_led")],                              // bulbs -> LED
    [1500, () => house.setAttribute("data-actions", without(actions, "plants").join(" "))], // panels arrive
    [2300, () => house.setAttribute("data-actions", actions.join(" "))],                     // plant grows
    [3100, () => { house.setAttribute("data-clouds", ""); house.classList.remove("grey"); }],// clouds fade
  ];
  steps.forEach(([ms, fn]) => setTimeout(fn, ms));
  try { sessionStorage.setItem("gl-intro-played", "1"); } catch (e) { /* ignore */ }
})();
