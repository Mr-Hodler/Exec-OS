/* product-demo export snippet, for a page built by hand. It lets that page be held to the rules of
   build_demo.py: the page hands over its data and its tabs, the snippet builds the export, and
   `build_demo.py --check-export export.json` checks it. A page that bypasses the engine is not delivered
   until its export passes.

   How to use it (the format is in references/export-format.md):
   1. Paste this file into the page, in its own <script>, before the page's own script.
   2. Mark each tab: <section data-export-tab="brief" data-export-title="Brief">. Ids from the list in the
      format (brief, prototype, complexity, threats, trail, decision) take their default word budgets.
   3. Mark what is not prose: the device, the sources list, and every claim (exported with its assertion)
      carry data-export-skip. Detail shown only on a click carries data-export-skip too.
   4. Once the page knows its data, inside its own scope:  productDemoExport.use(data)
      where data holds the keys of the format (mode, variants, flows, facts, sources, judge, competitors,
      complexity, claims, threats, assumptions, thirty, glossary, watch, budget, repeats).
   5. scripts/export_text.py <page> <folder> calls productDemoExport() and writes export.json; or call it
      in the browser console and save the text it returns.

   It reads nothing from the network, stores nothing, evaluates nothing, and adds one name to the page:
   productDemoExport. It is plain ES5 so that it runs wherever the page runs. */
(function () {
  "use strict";
  var KEYS = ["mode", "product", "variants", "flows", "facts", "sources", "judge", "competitors", "complexity", "claims",
              "threats", "assumptions", "thirty", "glossary", "watch", "budget", "repeats"];
  var given = null;
  function copy(x) { return JSON.parse(JSON.stringify(x)); }
  function textOf(e) {
    var skip = e.querySelectorAll("[data-export-skip]"), was = [], style = e.getAttribute("style"), out, i;
    for (i = 0; i < skip.length; i++) { was.push(skip[i].hidden); skip[i].hidden = true; }
    if (!e.getClientRects().length) e.style.setProperty("display", "block", "important");
    out = String(e.innerText || "").split(/\n+/).map(function (s) { return s.replace(/\s+/g, " ").trim(); }).filter(Boolean);
    if (style === null) e.removeAttribute("style"); else e.setAttribute("style", style);
    for (i = 0; i < skip.length; i++) skip[i].hidden = was[i];
    return out;
  }
  function tabs() {
    var list = document.querySelectorAll("[data-export-tab]"), out = [], i;
    for (i = 0; i < list.length; i++) {
      out.push({id: list[i].getAttribute("data-export-tab"), title: list[i].getAttribute("data-export-title") || list[i].getAttribute("data-export-tab"), text: textOf(list[i])});
    }
    return out;
  }
  function exportText() {
    var d = given || {}, x = {"export": "product-demo/1"}, i;
    for (i = 0; i < KEYS.length; i++) if (Object.prototype.hasOwnProperty.call(d, KEYS[i])) x[KEYS[i]] = copy(d[KEYS[i]]);
    x.tabs = tabs();
    return JSON.stringify(x, null, 1);
  }
  exportText.use = function (data) { given = data && typeof data === "object" ? data : null; };
  try { Object.defineProperty(window, "productDemoExport", {value: Object.freeze(exportText), enumerable: true}); } catch (e) {}
})();
