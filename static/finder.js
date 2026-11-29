(function () {
  var form = document.querySelector(".finder-form"), out = document.getElementById("finder-out");
  if (!form || !out) return;
  var data = null;
  function eur(x, d) {
    return x.toLocaleString("de-DE", { minimumFractionDigits: d, maximumFractionDigits: d }) + " €";
  }
  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; });
  }
  function val(name) { var el = form.querySelector('input[name="' + name + '"]:checked'); return el ? el.value : ""; }
  function render() {
    if (!data) return;
    var t = val("t"), u = val("u"), k = parseFloat(val("k"));
    var hits = data.filter(function (b) {
      return b.t === t && b.k <= k && (!u || b.u.indexOf(u) > -1 || b.u.indexOf("Omni") > -1);
    });
    hits.sort(function (a, b) { return k > 1000 ? b.k - a.k : a.k - b.k; });
    if (!hits.length) {
      out.innerHTML = '<p class="muted">Dazu haben die Röstereien gerade nichts im Angebot. Probier ein höheres Budget oder eine andere Zubereitung.</p>';
      return;
    }
    var html = '<p class="count">' + hits.length + (hits.length === 1 ? " passender Kaffee" : " passende Kaffees") +
      (hits.length > 6 ? ", hier die ersten sechs" : "") + "</p><ul class=\"beans\">";
    hits.slice(0, 6).forEach(function (b) {
      var meta = [b.r];
      if (b.o !== "Blend" && b.o !== "Unbekannt") meta.push(b.o);
      if (b.p !== "–") meta.push(b.p);
      html += '<li class="bean"><div class="bean-main"><a class="bean-name" href="' + esc(b.l) +
        '" target="_blank" rel="' + (b.s ? "sponsored " : "") + 'nofollow noopener">' + esc(b.n) + "</a>" +
        '<span class="bean-meta">' + esc(meta.join(", ")) + "</span>" + (b.s ? ' <span class="tag ad">Anzeige</span>' : "") +
        '</div><div class="bean-price"><span class="kg">' + eur(b.k, 0) + '/kg</span><span class="cupp">' + eur(b.c, 2) +
        " pro Tasse</span></div></li>";
    });
    out.innerHTML = html + "</ul>";
  }
  form.addEventListener("change", render);
  fetch("/static/finder.json").then(function (r) { return r.json(); }).then(function (d) { data = d; render(); })
    .catch(function () { out.innerHTML = '<p class="muted">Die Vorschläge konnten nicht geladen werden. Lade die Seite neu.</p>'; });
})();
