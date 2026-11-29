(function () {
  var input = document.getElementById("sq"), out = document.getElementById("sr"), data = null;
  if (!input) return;
  var q = new URLSearchParams(location.search).get("q") || "";
  input.value = q;
  function norm(s) { return s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, ""); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function eur(x, d) { return x.toLocaleString("de-DE", { minimumFractionDigits: d, maximumFractionDigits: d }) + " €"; }
  function run() {
    if (!data) return;
    var terms = norm(input.value).split(/\s+/).filter(Boolean);
    if (!terms.length) { out.innerHTML = ""; return; }
    var hits = data.filter(function (d) {
      var h = norm(d.n + " " + d.r + " " + d.o + " " + d.t);
      return terms.every(function (t) { return h.indexOf(t) > -1; });
    }).slice(0, 40);
    if (!hits.length) { out.innerHTML = '<p class="muted">Nichts gefunden. Versuch es mit einer Herkunft wie „Kenia“ oder einer Rösterei.</p>'; return; }
    out.innerHTML = '<p class="muted">' + hits.length + (hits.length === 40 ? "+" : "") + " Treffer</p><ul class=\"beans\">" + hits.map(function (d) {
      var ext = d.t !== "Kaffee";
      return '<li class="bean"><div class="bean-main"><a class="bean-name" href="' + esc(d.u) + '"' + (ext ? ' target="_blank" rel="nofollow noopener"' : "") + ">" + esc(d.n) +
        '</a><span class="bean-meta">' + esc(d.r) + ", " + esc(d.o) + '</span></div><div class="bean-price"><span class="kg">' +
        (ext ? eur(d.k, 2) : eur(d.k, 0) + "/kg") + "</span></div></li>";
    }).join("") + "</ul>";
  }
  input.addEventListener("input", run);
  fetch("/static/search.json").then(function (r) { return r.json(); }).then(function (d) { data = d; run(); });
})();
