/* ccbar's site: the copy button, the docs menu on small screens, and where you are in "on this page".
   Everything works without it: the copy button stays hidden, the menu stays open. */
(function () {
  "use strict";

  // copy buttons: <button data-copy="ID"> copies the text of #ID; the page gives the texts in its language
  // (data-label, data-done, data-done-sr, data-failed, data-failed-sr), English by default
  function copyText(text, node) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text);
    }
    return new Promise(function (resolve, reject) {
      var range = document.createRange();
      range.selectNodeContents(node);
      var sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
      var ok = false;
      try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
      if (ok) { sel.removeAllRanges(); resolve(); } else { reject(); }
    });
  }
  Array.prototype.forEach.call(document.querySelectorAll("button[data-copy]"), function (button) {
    var source = document.getElementById(button.getAttribute("data-copy"));
    if (!source) return;
    var status = button.parentNode.querySelector("[role=status]");
    var timer = null;
    var label = button.textContent;
    var text = function (key, fallback) { return button.getAttribute("data-" + key) || fallback; };
    button.hidden = false;
    button.setAttribute("aria-label", text("label", "Copy the command"));
    button.addEventListener("click", function () {
      copyText(source.textContent, source).then(function () {
        button.textContent = text("done", "copied");
        if (status) status.textContent = text("done-sr", "Copied to the clipboard");
      }, function () {
        button.textContent = text("failed", "select it");
        if (status) status.textContent = text("failed-sr", "Could not copy: the command is selected, copy it with your keyboard");
      });
      clearTimeout(timer);
      timer = setTimeout(function () {
        button.textContent = label;
        if (status) status.textContent = "";
      }, 2000);
    });
  });

  // the docs menu: folded on small screens, open beside the article on wide ones
  var menu = document.querySelector(".docnav details");
  if (menu && window.matchMedia) {
    var small = window.matchMedia("(max-width: 760px)");
    var sync = function () { menu.open = !small.matches; };
    sync();
    if (small.addEventListener) small.addEventListener("change", sync); else if (small.addListener) small.addListener(sync);
  }

  // "on this page": mark the section being read
  var links = document.querySelectorAll(".toc a[href^='#']");
  if (links.length && "IntersectionObserver" in window) {
    var byId = {};
    var headings = [];
    Array.prototype.forEach.call(links, function (a) {
      var h = document.getElementById(decodeURIComponent(a.getAttribute("href").slice(1)));
      if (h) { byId[h.id] = a; headings.push(h); }
    });
    var visible = {};
    var mark = function () {
      var current = null;
      for (var i = 0; i < headings.length; i++) {
        if (visible[headings[i].id]) { current = headings[i]; break; }
      }
      if (!current) return;
      Array.prototype.forEach.call(links, function (a) { a.classList.remove("on"); a.removeAttribute("aria-current"); });
      byId[current.id].classList.add("on");
      byId[current.id].setAttribute("aria-current", "location");
    };
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { visible[e.target.id] = e.isIntersecting; });
      mark();
    }, { rootMargin: "0px 0px -70% 0px" });
    headings.forEach(function (h) { observer.observe(h); });
  }
})();
