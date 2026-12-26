// Runs before first paint so the page never flashes the wrong theme.
(function () {
  var stored = null;
  try {
    stored = localStorage.getItem("stylefit.theme");
  } catch {
    /* storage is blocked: fall back to the system setting */
  }
  var dark = stored ? stored === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
  document.documentElement.dataset.theme = dark ? "dark" : "light";
})();
