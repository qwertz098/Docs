/* wb-themes: choose and apply the colour scheme of the Werkbank suite (Konventionen, section 5; values in
   wb-themes.css). A plain script, no module, no dependencies: load it in <head> before the app so the page never shows
   the wrong scheme first. It sets on <html>:
     data-theme  wbLight | wbDark | solLight | solDark | scLight | scDark  (auto: Werkbank, following the system)
     data-look   standard | contrast
     data-mode   light | dark  (for an app's own tokens: shadows, highlights)
   The choice is kept per browser in localStorage ("wb-theme", "wb-look"). API: window.WbThemes. */
(function () {
  "use strict";
  var SCHEMES = ["auto", "wbLight", "wbDark", "solLight", "solDark", "scLight", "scDark"];
  var DARK = { wbDark: true, solDark: true, scDark: true };
  var LOOKS = ["standard", "contrast"];
  var NAMES = {
    de: { auto: "Automatisch (Werkbank, wie das System)", wbLight: "Werkbank hell", wbDark: "Werkbank dunkel",
          solLight: "Solarized hell", solDark: "Solarized dunkel", scLight: "SolidCraft hell", scDark: "SolidCraft dunkel",
          standard: "Normal", contrast: "Kontrast" },
    en: { auto: "Automatic (Werkbank, like the system)", wbLight: "Werkbank light", wbDark: "Werkbank dark",
          solLight: "Solarized light", solDark: "Solarized dark", scLight: "SolidCraft light", scDark: "SolidCraft dark",
          standard: "Normal", contrast: "Contrast" }
  };
  var root = document.documentElement;
  var media = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;
  var listeners = [];

  function read(key, allowed, fallback) {
    try { var v = localStorage.getItem(key); return allowed.indexOf(v) >= 0 ? v : fallback; } catch (e) { return fallback; }
  }
  function write(key, v) { try { localStorage.setItem(key, v); } catch (e) { /* private mode: for this page only */ } }

  var scheme = read("wb-theme", SCHEMES, "auto");
  var look = read("wb-look", LOOKS, "standard");

  /** The scheme shown: the chosen one, or for "auto" Werkbank light or dark as the system is. */
  function shown() { return scheme !== "auto" ? scheme : (media && media.matches ? "wbDark" : "wbLight"); }

  function apply() {
    var s = shown();
    root.setAttribute("data-theme", s);
    root.setAttribute("data-look", look);
    root.setAttribute("data-mode", DARK[s] ? "dark" : "light");
    for (var i = 0; i < listeners.length; i++) { try { listeners[i](s, look); } catch (e) { /* one listener does not stop the others */ } }
  }
  if (media) {
    var onSystem = function () { if (scheme === "auto") apply(); };
    if (media.addEventListener) media.addEventListener("change", onSystem); else if (media.addListener) media.addListener(onSystem);
  }
  window.addEventListener("storage", function (e) {  // another tab of the same app changed it
    if (e.key === "wb-theme") scheme = read("wb-theme", SCHEMES, "auto");
    else if (e.key === "wb-look") look = read("wb-look", LOOKS, "standard");
    else return;
    apply();
  });

  window.WbThemes = {
    schemes: SCHEMES.slice(),
    looks: LOOKS.slice(),
    /** The label of a scheme or look in "de" or "en" (other languages: English). */
    name: function (id, lang) { return (NAMES[lang] || NAMES.en)[id] || id; },
    get scheme() { return scheme; },
    get look() { return look; },
    get shown() { return shown(); },
    get dark() { return !!DARK[shown()]; },
    setScheme: function (s) { if (SCHEMES.indexOf(s) < 0) return; scheme = s; write("wb-theme", s); apply(); },
    setLook: function (l) { if (LOOKS.indexOf(l) < 0) return; look = l; write("wb-look", l); apply(); },
    /** Called with (shown scheme, look) after every change; returns a function that stops it. */
    onChange: function (fn) {
      listeners.push(fn);
      return function () { var i = listeners.indexOf(fn); if (i >= 0) listeners.splice(i, 1); };
    }
  };
  apply();
})();
