/* ccbar's site: search the docs, in the page, with no service. tools/site.py writes the index, search-index.js
   (JSON in a script, so it loads from disk too), which is loaded the first time the box is used. Without JS the box
   stays hidden. Keys: / goes to the box, the arrows choose a result, Enter opens it, Escape closes the results,
   a second Escape leaves the box. The form names the index of its page's language (data-index: search-index.js, or
   fr/search-index.js) and gives the texts to show in that language (data-none, data-one…), English by default. */
(function () {
  "use strict";
  var form = document.querySelector("form.search");
  var script = document.currentScript;
  if (!form || !script || !window.URL || !"".normalize) return;
  var input = form.querySelector("input");
  var list = form.querySelector(".search-results");
  var none = form.querySelector(".search-none");
  var status = form.querySelector("[role=status]");
  var root = new URL("../", script.src).href; // the site's root: the script is in assets/
  function text(key, fallback) { return form.getAttribute("data-" + key) || fallback; }
  var MAX = 8;
  var sections = null;
  var loading = false;
  var shown = [];
  var active = -1;

  function fold(text) { // lower case, without accents: "Español" is found by "espanol"
    return text.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
  }

  function load() {
    if (sections || loading) return;
    loading = true;
    window.ccbarSearchIndex = function (index) {
      sections = index.sections.map(function (s, i) {
        var page = index.pages[s[0]];
        return {
          order: i, url: root + page[0] + "#" + s[1], page: page[1], heading: s[2], text: s[3],
          h: fold(s[2]), t: fold(s[3]), p: fold(page[1])
        };
      });
      update();
    };
    var tag = document.createElement("script");
    tag.src = root + text("index", "search-index.js");
    tag.onerror = function () {
      loading = false;
      say(text("error", "The search index could not be loaded."));
    };
    document.head.appendChild(tag);
  }

  function say(text) { status.textContent = text; }

  function terms(query) {
    return fold(query).split(/\s+/).filter(function (t) { return t; });
  }

  function count(text, word, from) {
    var n = 0;
    for (var i = from; i >= 0; i = text.indexOf(word, i + word.length)) n++;
    return n;
  }

  function atWord(text, i) { return i === 0 || /[^a-z0-9]/.test(text.charAt(i - 1)); }

  // every word must be in the section (its heading, page title or text); headings weigh most, then the page's title,
  // then the text, more for a word that starts there and for each time it comes back
  function search(words) {
    var found = [];
    sections.forEach(function (s) {
      var score = 0;
      for (var k = 0; k < words.length; k++) {
        var w = words[k];
        var h = s.h.indexOf(w), p = s.p.indexOf(w), t = s.t.indexOf(w);
        if (h < 0 && p < 0 && t < 0) return;
        if (h >= 0) score += atWord(s.h, h) ? 12 : 6;
        if (p >= 0) score += 3;
        if (t >= 0) score += (atWord(s.t, t) ? 2 : 1) + 0.5 * Math.min(count(s.t, w, t) - 1, 6);
      }
      found.push({ s: s, score: score });
    });
    found.sort(function (a, b) { return b.score - a.score || a.s.order - b.s.order; });
    return found.slice(0, MAX).map(function (f) { return f.s; });
  }

  // text, with the words found in <mark>: built as nodes, never as HTML
  function marked(node, text, words) {
    var folded = fold(text);
    var spans = [];
    words.forEach(function (w) {
      for (var i = folded.indexOf(w); i >= 0; i = folded.indexOf(w, i + w.length)) {
        if (atWord(folded, i)) spans.push([i, i + w.length]); // "light" in "light theme", not in "highlighted"
      }
    });
    spans.sort(function (a, b) { return a[0] - b[0]; });
    var at = 0;
    spans.forEach(function (r) {
      if (r[0] < at) { r[0] = at; }
      if (r[1] <= at) return;
      node.appendChild(document.createTextNode(text.slice(at, r[0])));
      var m = document.createElement("mark");
      m.textContent = text.slice(r[0], r[1]);
      node.appendChild(m);
      at = r[1];
    });
    node.appendChild(document.createTextNode(text.slice(at)));
    return node;
  }

  // a piece of the text around the rarest of the words in it (the one that sets this section apart)
  function excerpt(s, words) {
    var at = -1;
    var fewest = Infinity;
    words.forEach(function (w) {
      var i = s.t.indexOf(w);
      var n = i >= 0 ? count(s.t, w, i) : 0;
      for (var j = i; j >= 0; j = s.t.indexOf(w, j + 1)) {
        if (atWord(s.t, j)) { i = j; break; } // where it starts a word, if it does somewhere
      }
      if (n && n < fewest) {
        fewest = n;
        at = i;
      }
    });
    var text = s.text;
    if (at < 0) return text.length > 140 ? text.slice(0, 140).replace(/\s+\S*$/, "") + " …" : text;
    var start = Math.max(0, at - 50);
    var end = Math.min(text.length, start + 160);
    if (start > 0) start = text.indexOf(" ", start) + 1 || start;
    var cut = text.slice(start, end);
    if (end < text.length) cut = cut.replace(/\s+\S*$/, "");
    return (start > 0 ? "… " : "") + cut + (end < text.length ? " …" : "");
  }

  function open(isOpen) {
    list.hidden = !isOpen;
    input.setAttribute("aria-expanded", isOpen ? "true" : "false");
    if (!isOpen) {
      none.hidden = true;
      choose(-1);
    }
  }

  function choose(k) {
    var items = list.children;
    if (active >= 0 && items[active]) items[active].setAttribute("aria-selected", "false");
    active = k;
    if (k >= 0 && items[k]) {
      items[k].setAttribute("aria-selected", "true");
      input.setAttribute("aria-activedescendant", items[k].id);
      if (items[k].scrollIntoView) items[k].scrollIntoView({ block: "nearest" });
    } else {
      input.removeAttribute("aria-activedescendant");
    }
  }

  function update() {
    var query = input.value.trim();
    var words = terms(query);
    list.textContent = "";
    shown = [];
    if (!words.length) { open(false); say(""); return; }
    if (!sections) { load(); return; }
    shown = search(words);
    shown.forEach(function (s, k) {
      var li = document.createElement("li");
      li.id = "search-result-" + k;
      li.setAttribute("role", "option");
      li.setAttribute("aria-selected", "false");
      var a = document.createElement("a");
      a.href = s.url;
      a.tabIndex = -1;
      var where = document.createElement("span");
      where.className = "search-where";
      if (s.heading === s.page) {
        marked(where, s.page, words); // the page's own title: its first section
      } else {
        where.appendChild(document.createTextNode(s.page + " › "));
        marked(where, s.heading, words);
      }
      var what = document.createElement("span");
      what.className = "search-what";
      marked(what, excerpt(s, words), words);
      a.appendChild(where);
      a.appendChild(what);
      li.appendChild(a);
      li.addEventListener("mousemove", function () { if (active !== k) choose(k); });
      list.appendChild(li);
    });
    active = -1;
    open(shown.length > 0);
    none.hidden = shown.length > 0;
    none.textContent = shown.length ? "" : text("none", "Nothing in the docs for “{query}”").replace("{query}", query);
    var found = shown.length === MAX ? text("capped", "{n} results shown")
      : shown.length === 1 ? text("one", "{n} result") : text("many", "{n} results");
    say(shown.length ? found.replace("{n}", shown.length) : text("zero", "No results"));
  }

  function go(k) {
    if (shown[k]) window.location.href = shown[k].url;
  }

  form.hidden = false;
  form.addEventListener("submit", function (e) { e.preventDefault(); });
  input.addEventListener("focus", function () {
    load();
    if (input.value.trim()) update();
  });
  input.addEventListener("input", update);
  input.addEventListener("keydown", function (e) {
    var n = shown.length;
    if (e.key === "ArrowDown" || e.key === "Down") {
      if (!n) return;
      e.preventDefault();
      if (list.hidden) open(true);
      choose((active + 1) % n);
    } else if (e.key === "ArrowUp" || e.key === "Up") {
      if (!n) return;
      e.preventDefault();
      choose(active <= 0 ? n - 1 : active - 1);
    } else if (e.key === "Enter") {
      e.preventDefault();
      go(active >= 0 ? active : 0);
    } else if (e.key === "Escape" || e.key === "Esc") {
      e.preventDefault();
      if (!list.hidden || !none.hidden) {
        open(false);
      } else {
        input.value = "";
        say("");
        input.blur();
      }
    }
  });
  list.addEventListener("click", function () { open(false); }); // the link goes; on this page, the list must go too
  document.addEventListener("click", function (e) {
    if (!form.contains(e.target)) open(false);
  });
  document.addEventListener("keydown", function (e) {
    if (e.key !== "/" || e.ctrlKey || e.metaKey || e.altKey || e.defaultPrevented) return;
    var t = e.target;
    var tag = t && t.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || (t && t.isContentEditable)) return;
    e.preventDefault();
    input.focus();
    input.select();
  });
})();
