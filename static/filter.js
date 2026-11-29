(function () {
  var rows = Array.prototype.slice.call(document.querySelectorAll("table.beans tbody tr"));
  var q = document.getElementById("q"), o = document.getElementById("f-origin"),
      u = document.getElementById("f-use"), p = document.getElementById("f-process"),
      m = document.getElementById("f-max"), c = document.getElementById("count");
  function run() {
    var t = (q.value || "").toLowerCase().trim(), max = parseFloat(m.value), n = 0;
    rows.forEach(function (r) {
      var ok = (!t || r.dataset.text.indexOf(t) > -1) &&
        (!o.value || r.dataset.origin === o.value) &&
        (!u.value || r.dataset.use.split(",").indexOf(u.value) > -1) &&
        (!p.value || r.dataset.process === p.value) &&
        (isNaN(max) || parseFloat(r.dataset.ppk) <= max);
      r.style.display = ok ? "" : "none";
      if (ok) n++;
    });
    c.textContent = n + " Kaffees";
  }
  [q, o, u, p, m].forEach(function (el) { el.addEventListener("input", run); });
  run();
})();
