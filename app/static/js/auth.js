/* =========================================================================
   Show / hide password (log-in and sign-up pages) — plain JavaScript.
   The eye button is hidden in the page and only appears when this script
   runs, so without JavaScript the field is a normal password field.
   ========================================================================= */
(function () {
  "use strict";
  document.querySelectorAll("button.eye").forEach((button) => {
    const field = document.getElementById(button.getAttribute("aria-controls"));
    if (!field) return;
    button.hidden = false;
    button.addEventListener("click", () => {
      const show = field.type === "password";
      field.type = show ? "text" : "password";
      button.setAttribute("aria-pressed", String(show));   // screen readers: "Show password, pressed"
      button.querySelector("use").setAttribute("href", show ? "#i-eye-off" : "#i-eye");
    });
    // Always send the form from a password field, so browsers never store it as plain text.
    if (field.form) field.form.addEventListener("submit", () => { field.type = "password"; });
  });
})();
