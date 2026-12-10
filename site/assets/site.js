/* ccbar's site: the copy buttons, the docs menu on small screens, and where you are in "on this page".
   Everything works without it: the copy buttons stay hidden, the menu stays open. */
(function () {
  "use strict";

  // copy buttons: a button.copy copies the text of the <code> beside it (in the same parent), as shown but
  // for its prompt (.ps) and a trailing newline. Shown only where the Clipboard API is; the words it shows after a
  // click, and the live region that says them, are the page's #copy-status (tools/site.py writes them).
  var status = document.getElementById("copy-status");
  var copyButtons = document.querySelectorAll("button.copy");
  if (status && copyButtons.length && navigator.clipboard && navigator.clipboard.writeText) {
    var say = function (text) { // emptied first, so the same words twice are said twice
      status.textContent = "";
      setTimeout(function () { status.textContent = text; }, 50);
    };
    Array.prototype.forEach.call(copyButtons, function (button) {
      var source = button.parentNode.querySelector("code");
      if (!source) return;
      var label = button.textContent;
      var timer = null;
      button.hidden = false;
      button.addEventListener("click", function () {
        var shown = source.cloneNode(true);
        Array.prototype.forEach.call(shown.querySelectorAll(".ps"), function (ps) { ps.parentNode.removeChild(ps); });
        var text = shown.textContent.replace(/\n+$/, "");
        clearTimeout(timer);
        navigator.clipboard.writeText(text).then(function () {
          button.textContent = status.getAttribute("data-copied");
          say(status.getAttribute("data-copied-status"));
        }, function () { // refused: the text is selected, to copy with the keyboard
          var range = document.createRange();
          range.selectNodeContents(source);
          var sel = window.getSelection();
          sel.removeAllRanges();
          sel.addRange(range);
          button.textContent = status.getAttribute("data-copy-failed");
          say(status.getAttribute("data-copy-failed-status"));
        });
        timer = setTimeout(function () {
          button.textContent = label;
          status.textContent = "";
        }, 2000);
      });
    });
  }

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
