/* =========================================================================
   Background photo crossfade (quiz only) — plain JavaScript.
   Each page load remembers which photo it showed (sessionStorage). On a quiz
   page, if the previous page showed a DIFFERENT photo (the topic changed),
   the old photo is laid on top for a moment and faded out over 400 ms, so the
   new one appears to dissolve in. With prefers-reduced-motion the new photo
   simply appears. Without JavaScript nothing happens and nothing breaks.
   ========================================================================= */
(function () {
  "use strict";
  const img = document.getElementById("bg-img");
  if (!img) return;                                   // no photo on this page (files missing)
  const now = img.currentSrc || img.src;              // currentSrc = the file actually chosen (phone or desktop)
  let before = null;
  try { before = sessionStorage.getItem("gl-bg"); } catch (e) { /* storage off */ }
  const remember = () => { try { sessionStorage.setItem("gl-bg", img.currentSrc || img.src); } catch (e) { /* ignore */ } };

  const onQuiz = document.body.dataset.page === "quiz";
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (onQuiz && !reduce && before && before !== now) {
    const old = document.createElement("img");      // the previous photo, on top, fading out
    old.src = before;
    old.alt = "";
    old.className = "bg-fade";
    img.parentNode.parentNode.insertBefore(old, img.parentNode.nextSibling);
    requestAnimationFrame(() => requestAnimationFrame(() => old.classList.add("out")));
    old.addEventListener("transitionend", () => old.remove());
  }
  if (img.complete) remember(); else img.addEventListener("load", remember);
})();
