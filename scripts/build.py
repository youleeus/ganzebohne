"""Baut die statische Seite aus data/beans.json nach dist/."""
import datetime as dt
import json
import shutil
import statistics
from collections import defaultdict
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
SITE = json.loads((ROOT / "config/site.json").read_text())
MIN = SITE["min_entries_per_page"]
TEXTE = json.loads((ROOT / "config/texte.json").read_text())
GRAMS_PER_CUP = 15


def slug(s):
    import re
    s = s.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def eur(x):
    return f"{x:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def eur0(x):
    return f"{x:,.0f} €".replace(",", ".")


def de_date(iso):
    d = dt.date.fromisoformat(iso)
    months = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August",
              "September", "Oktober", "November", "Dezember"]
    return f"{d.day}. {months[d.month - 1]} {d.year}"


def load():
    p = ROOT / "data/beans.json"
    if not p.exists():
        return {"updated": dt.date.today().isoformat(), "beans": []}
    return json.loads(p.read_text())


def previous_prices(updated):
    files = sorted((ROOT / "data/history").glob("*.json"))
    older = [f for f in files if f.stem < updated]
    return json.loads(older[-1].read_text()) if older else {}


def summary(beans):
    ppk = [b["price_per_kg"] for b in beans]
    if not ppk:
        return None
    lo = min(beans, key=lambda b: b["price_per_kg"])
    hi = max(beans, key=lambda b: b["price_per_kg"])
    return {
        "count": len(beans),
        "roasters": len({b["roaster"] for b in beans}),
        "median": statistics.median(ppk),
        "low": lo, "high": hi,
    }


def main():
    data = load()
    updated = data["updated"]
    prev = previous_prices(updated)
    beans = [b for b in data["beans"] if b.get("available", True)]
    upd_date = dt.date.fromisoformat(updated)
    for b in beans:
        old = prev.get(b["id"])
        b["change"] = round((b["price_per_kg"] - old) / old * 100, 1) if old else None
        b["new"] = (upd_date - dt.date.fromisoformat(b.get("first_seen", updated))).days <= 7 and bool(prev)
        aff = SITE.get("affiliate", {}).get(b["roaster_slug"])
        b["link"] = aff.replace("{url}", b["url"]) if aff else b["url"]
        b["sponsored"] = bool(aff)
        b["per_cup"] = round(b["price_per_kg"] * GRAMS_PER_CUP / 1000, 2)

    groups = {
        "roester": defaultdict(list), "herkunft": defaultdict(list),
        "sorte": defaultdict(list), "zubereitung": defaultdict(list),
    }
    for b in beans:
        groups["roester"][b["roaster"]].append(b)
        if b["origin"] not in ("Blend", "Unbekannt"):
            groups["herkunft"][b["origin"]].append(b)
        for v in b["varieties"]:
            groups["sorte"][v].append(b)
        for u in b["use"]:
            groups["zubereitung"][u].append(b)

    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape())
    env.filters.update(eur=eur, eur0=eur0, de_date=de_date, slug=slug)
    impressum_ok = "PLATZHALTER" not in json.dumps(SITE["impressum"])
    indexable = SITE["launch"] and impressum_ok
    common = {"site": SITE, "updated": updated, "indexable": indexable,
              "year": upd_date.year, "now": dt.date.today().isoformat()}

    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    shutil.copytree(ROOT / "static", DIST / "static")
    urls = []

    def render(tpl, path, **ctx):
        out = DIST / path.strip("/") / "index.html" if path != "/" else DIST / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(env.get_template(tpl).render(**common, path=path, **ctx))
        urls.append(path)

    hubs = {}
    labels = {"roester": "Röster", "herkunft": "Herkunft", "sorte": "Varietät", "zubereitung": "Zubereitung"}
    for key, grp in groups.items():
        pages = []
        for name, items in sorted(grp.items()):
            if len(items) < MIN:
                continue
            p = f"/{key}/{slug(name)}/"
            items = sorted(items, key=lambda b: b["price_per_kg"])
            related = [{"name": n, "path": f"/{key}/{slug(n)}/"} for n, it in sorted(grp.items(), key=lambda x: -len(x[1]))
                       if n != name and len(it) >= MIN][:8]
            render("list.html", p, kind=key, kind_label=labels[key], name=name,
                   beans=items, s=summary(items), filters=len(items) >= 12,
                   intro=TEXTE.get(key, {}).get(name), related=related)
            pages.append({"name": name, "path": p, "s": summary(items)})
        hubs[key] = pages
        render("hub.html", f"/{key}/", kind=key, kind_label=labels[key], pages=pages)

    all_sorted = sorted(beans, key=lambda b: b["price_per_kg"])
    if all_sorted:
        render("list.html", "/bohnen/", kind="alle", kind_label="Alle Bohnen", name="Alle Bohnen",
               beans=all_sorted, s=summary(all_sorted), filters=True)

    origin_stats = sorted(
        ({"name": p["name"], "path": p["path"], **p["s"]} for p in hubs["herkunft"]),
        key=lambda x: x["median"], reverse=True)
    changes = [b for b in beans if b["change"]]
    render("market.html", "/marktueberblick/", s=summary(beans), origin_stats=origin_stats,
           ups=sorted([b for b in changes if b["change"] > 0], key=lambda b: -b["change"])[:10],
           downs=sorted([b for b in changes if b["change"] < 0], key=lambda b: b["change"])[:10])

    newest = [b for b in beans if b["new"]][:12]
    geisha = sorted(groups["sorte"].get("Geisha", []), key=lambda b: b["price_per_kg"])
    render("index.html", "/", s=summary(beans), newest=newest, geisha=geisha[:8], hubs=hubs)
    for page in ("ueber", "impressum", "datenschutz"):
        render(f"{page}.html", f"/{page}/")
    (DIST / "404.html").write_text(env.get_template("404.html").render(**common, path="/404"))

    if indexable:
        (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE['base_url']}/sitemap.xml\n")
        sm = "".join(f"<url><loc>{SITE['base_url']}{u}</loc><lastmod>{updated}</lastmod></url>"
                     for u in urls if u not in ("/impressum/", "/datenschutz/"))
        (DIST / "sitemap.xml").write_text(
            f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>')
    else:
        (DIST / "robots.txt").write_text("User-agent: *\nDisallow: /\n")
    (DIST / "CNAME").write_text(SITE["domain"] + "\n")
    (DIST / ".nojekyll").write_text("")
    print(f"{len(urls)} Seiten gebaut, {len(beans)} Bohnen, indexierbar: {indexable}")


if __name__ == "__main__":
    main()
