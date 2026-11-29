(function () {
  var rows = Array.prototype.slice.call(document.querySelectorAll("table.beans tbody tr"));
  var q = document.getElementById("q"), o = document.getElementById("f-origin"),
      u = document.getElementById("f-use"), p = document.getElementById("f-process"),
      m = document.getElementById("f-max"), c = document.getElementById("count"),
      so = document.getElementById("f-sort"), body = rows.length ? rows[0].parentNode : null;
  function sort() {
    var v = so.value;
    rows.sort(function (a, b) {
      if (v === "name") return a.dataset.roaster.localeCompare(b.dataset.roaster, "de");
      var d = parseFloat(a.dataset.ppk) - parseFloat(b.dataset.ppk);
      return v === "-ppk" ? -d : d;
    });
    rows.forEach(function (r) { body.appendChild(r); });
  }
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
  so.addEventListener("change", function () { sort(); run(); });
  run();
})();
