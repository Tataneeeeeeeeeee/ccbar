/* ccbar's site: the gallery's filters and the colors of its presets. Without it every card shows, each preset in
   its own theme. A preview's colors are names (tools/site.py), each theme a class of the page's <style> that gives
   them their shades: showing a preset in a theme changes the class of its preview, th-NAME, nothing else. The
   words are the page's (the data- attributes of #g-tools, from tools/site.py): this file has none of its own. */
(function () {
  "use strict";
  var tools = document.getElementById("g-tools");
  var all = document.getElementById("g-theme");
  var query = document.getElementById("g-q");
  if (!tools || !all || !query) return;
  var status = tools.querySelector("[role=status]");
  var none = document.querySelector(".g-none");
  var sections = document.querySelectorAll(".g-section[data-kind]");
  var word = function (key) { return tools.getAttribute("data-" + key); };
  var fold = function (text) { // accents and case ignored
    return (text.normalize ? text.normalize("NFD").replace(/[̀-ͯ]/g, "") : text).toLowerCase();
  };
  var items = [];
  Array.prototype.forEach.call(sections, function (section) {
    Array.prototype.forEach.call(section.querySelectorAll(".g-card"), function (card) {
      var name = card.querySelector("h3").firstChild.textContent.trim();
      var desc = card.querySelector(".g-body p");
      items.push({ card: card, name: name, kind: section.getAttribute("data-kind"), source: card.getAttribute("data-source"),
                   text: fold(name + " " + (desc ? desc.textContent : "")) });
    });
  });

  // the filters: what kind, where from, and words of the name or the description
  var filters = { kind: "", source: "" };
  var timer = null;
  var say = function (text, wait) { // emptied first, so the same words twice are said twice
    clearTimeout(timer);
    status.textContent = "";
    timer = setTimeout(function () { status.textContent = text; }, wait);
  };
  var apply = function (wait) {
    var words = fold(query.value).split(/\s+/).filter(Boolean);
    var shown = 0;
    items.forEach(function (it) {
      var ok = (!filters.kind || it.kind === filters.kind) && (!filters.source || it.source === filters.source)
        && words.every(function (w) { return it.text.indexOf(w) >= 0; });
      it.card.hidden = !ok;
      if (ok) shown++;
    });
    Array.prototype.forEach.call(sections, function (section) {
      section.hidden = !section.querySelector(".g-card:not([hidden])");
    });
    if (none) none.hidden = shown > 0;
    say(shown ? (shown === 1 ? word("shown-one") : word("shown-many")).replace("{n}", shown) : word("shown-zero"), wait);
  };
  var press = function (attr, value) {
    filters[attr] = value;
    Array.prototype.forEach.call(tools.querySelectorAll("button[data-" + attr + "]"), function (b) {
      b.setAttribute("aria-pressed", b.getAttribute("data-" + attr) === value ? "true" : "false");
    });
  };
  Array.prototype.forEach.call(tools.querySelectorAll("button[data-kind], button[data-source]"), function (button) {
    var attr = button.hasAttribute("data-kind") ? "kind" : "source";
    button.addEventListener("click", function () {
      press(attr, button.getAttribute("data-" + attr));
      apply(50);
    });
  });
  query.addEventListener("input", function () { apply(600); }); // said once the typing pauses
  query.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && query.value) { query.value = ""; apply(50); }
  });

  // the colors of the presets: a picker on each, and one for all of them (its first option: each preset in its own theme)
  var presets = items.filter(function (it) { return it.kind === "preset"; });
  var paint = function (it, theme) {
    var preview = it.card.querySelector(".pv");
    preview.className = preview.className.replace(/(^|\s)th-\S+/, "$1th-" + theme);
    preview.setAttribute("aria-label", word("preset-alt-theme").replace("{name}", it.name).replace("{theme}", theme));
    it.picker.value = theme;
  };
  presets.forEach(function (it) {
    var label = document.createElement("label");
    var text = document.createElement("span");
    var picker = all.cloneNode(true);
    picker.removeAttribute("id");
    picker.remove(0); // the first option: each in its own
    picker.value = it.card.getAttribute("data-theme");
    picker.addEventListener("change", function () { paint(it, picker.value); });
    label.className = "g-pick";
    text.textContent = word("colors-pick");
    label.appendChild(text);
    label.appendChild(picker);
    it.picker = picker;
    var body = it.card.querySelector(".g-body");
    body.insertBefore(label, body.querySelector(".copyable"));
  });
  var paintAll = function () {
    presets.forEach(function (it) { paint(it, all.value || it.card.getAttribute("data-theme")); });
  };
  all.addEventListener("change", paintAll);

  // a theme's card: try it on the presets (every preset in it, the presets only, the picker in view)
  items.forEach(function (it) {
    if (it.kind !== "theme") return;
    var button = document.createElement("button");
    button.type = "button";
    button.className = "g-try";
    button.textContent = word("try-theme");
    button.addEventListener("click", function () {
      all.value = it.card.getAttribute("data-theme");
      paintAll();
      press("kind", "preset");
      apply(50);
      all.focus();
    });
    var body = it.card.querySelector(".g-body");
    body.insertBefore(button, body.querySelector(".copyable"));
  });

  tools.hidden = false;
  var tabs = document.querySelector(".g-head .tabs"); // the filters replace the links to the sections
  if (tabs) tabs.hidden = true;
  if (all.value) paintAll(); // what the browser kept of a previous visit
  if (query.value) apply(600);
})();
