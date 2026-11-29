"""Liest die öffentlichen Produktdaten (Shopify products.json) der Röster und
schreibt eine normalisierte Bohnenliste nach data/beans.json.

Übernommen werden nur Fakten (Name, Preis, Gewicht, Herkunft, Aufbereitung,
Varietät, Link). Keine Beschreibungstexte, keine Bilder.
"""
import datetime as dt
import html
import json
import re
import sys
import time
import urllib.request
import urllib.robotparser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = "GanzeBohneBot/1.0 (+https://ganzebohne.de/ueber/)"
TODAY = dt.date.today().isoformat()

ORIGINS = {
    "Äthiopien": ["äthiopien", "aethiopien", "ethiopia", "ethiopian", "yirgacheffe", "guji", "sidamo", "sidama"],
    "Kenia": ["kenia", "kenya"],
    "Kolumbien": ["kolumbien", "colombia"],
    "Brasilien": ["brasilien", "brazil", "brasil"],
    "Panama": ["panama", "boquete"],
    "Guatemala": ["guatemala"],
    "Costa Rica": ["costa rica", "tarrazu", "tarrazú"],
    "Honduras": ["honduras"],
    "El Salvador": ["el salvador"],
    "Nicaragua": ["nicaragua"],
    "Peru": ["peru"],
    "Bolivien": ["bolivien", "bolivia"],
    "Ecuador": ["ecuador"],
    "Mexiko": ["mexiko", "mexico"],
    "Ruanda": ["ruanda", "rwanda"],
    "Burundi": ["burundi"],
    "Uganda": ["uganda"],
    "Tansania": ["tansania", "tanzania"],
    "Indonesien": ["indonesien", "indonesia", "sumatra", "java ", "sulawesi"],
    "Indien": ["indien", "india"],
    "Jemen": ["jemen", "yemen"],
    "Kongo": ["kongo", "congo", "drc"],
    "Malawi": ["malawi"],
    "China": ["china", "yunnan"],
    "Papua-Neuguinea": ["papua"],
    "Hawaii": ["hawaii", "kona"],
}
PROCESSES = {
    "Anaerob": ["anaerob", "anaerobic"],
    "Carbonic Maceration": ["carbonic"],
    "Honey": ["honey"],
    "Natural": ["natural", "naturel", "natur "],
    "Washed": ["washed", "gewaschen", "lavado"],
}
VARIETIES = {
    "Geisha": ["geisha", "gesha"],
    "Sidra": ["sidra"],
    "Pink Bourbon": ["pink bourbon"],
    "Laurina": ["laurina"],
    "Eugenioides": ["eugenioides"],
    "Pacamara": ["pacamara"],
    "SL28/SL34": ["sl28", "sl 28", "sl34", "sl 34"],
    "Wush Wush": ["wush wush", "wushwush"],
    "Typica": ["typica"],
    "Caturra": ["caturra"],
    "Bourbon": ["bourbon"],
    "Heirloom": ["heirloom", "landrace", "74110", "74158"],
}
EXCLUDE = [
    "abo", "subscription", "gutschein", "gift card", "giftcard", "voucher", "tasse", "becher",
    "mug", "mühle", "grinder", "filterpapier", "filter paper", "kapsel", "capsule", "drip bag",
    "dripbag", "merch", "shirt", "tote", "kurs", "course", "workshop", "tasting box", "probier",
    "sample", "set", "box", "bundle", "kalender", "calendar", "instant", "cold brew can", "tee ",
    "tea", "chocolate", "schokolade", "waage", "scale", "kettle", "wasserkocher", "dripper",
]
COFFEE_HINTS = ["kaffee", "coffee", "espresso", "filter", "bohne", "beans", "omni"]


def find(text, table):
    return [label for label, keys in table.items() if any(k in text for k in keys)]


def grams_of(variant):
    g = variant.get("grams") or 0
    if 80 <= g <= 1100:
        return g
    title = (variant.get("title") or "").lower().replace(",", ".")
    m = re.search(r"(\d+(?:\.\d+)?)\s*(kg|g)\b", title)
    if not m:
        return 0
    val = float(m.group(1))
    return int(val * 1000) if m.group(2) == "kg" else int(val)


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))


def allowed(base, path):
    rp = urllib.robotparser.RobotFileParser()
    rp.set_url(base + "/robots.txt")
    try:
        req = urllib.request.Request(base + "/robots.txt", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=15) as r:
            rp.parse(r.read().decode("utf-8", "ignore").splitlines())
    except Exception:
        return True
    return rp.can_fetch(UA, base + path)


def slug(s):
    s = s.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def parse_product(p, roaster):
    title = html.unescape(p.get("title", "")).strip()
    tags = p.get("tags") or []
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",")]
    body = re.sub(r"<[^>]+>", " ", p.get("body_html") or "")
    head = " ".join([title, p.get("product_type") or "", " ".join(tags)]).lower()
    full = (head + " " + body.lower()[:3000] + " ")
    if any(re.search(r"\b" + re.escape(x.strip()) + r"\b", head) for x in EXCLUDE):
        return None
    if not any(h in full for h in COFFEE_HINTS):
        return None
    variants = []
    for v in p.get("variants", []):
        g = grams_of(v)
        try:
            price = float(v.get("price"))
        except (TypeError, ValueError):
            continue
        if not g or price <= 0:
            continue
        variants.append({"grams": g, "price": price, "available": bool(v.get("available", True))})
    if not variants:
        return None
    avail = [v for v in variants if v["available"]] or variants
    best = min(avail, key=lambda v: v["grams"])
    ppk = round(best["price"] / best["grams"] * 1000, 2)
    if not (8 <= ppk <= 3000):
        return None
    origins = find(" " + head + " ", ORIGINS) or find(full, ORIGINS)
    use = []
    if "espresso" in head:
        use.append("Espresso")
    if "filter" in head:
        use.append("Filter")
    if "omni" in head or not use:
        use = use or ["Omni"]
    return {
        "id": f"{slug(roaster['name'])}/{p.get('handle')}",
        "name": title,
        "roaster": roaster["name"],
        "roaster_slug": slug(roaster["name"]),
        "roaster_country": roaster["country"],
        "url": f"{roaster['url']}/products/{p.get('handle')}",
        "origin": origins[0] if len(origins) == 1 else ("Blend" if origins else "Unbekannt"),
        "origins": origins,
        "process": (find(full, PROCESSES) or ["–"])[0],
        "varieties": find(full, VARIETIES)[:3],
        "use": use,
        "grams": best["grams"],
        "price": best["price"],
        "price_per_kg": ppk,
        "available": any(v["available"] for v in variants),
        "decaf": any(k in head for k in ["decaf", "entkoffeiniert"]),
    }


def fetch_roaster(r):
    base = r["url"].rstrip("/")
    if not allowed(base, "/products.json"):
        return [], "robots.txt verbietet Abruf"
    beans = []
    for page in range(1, 5):
        data = get_json(f"{base}/products.json?limit=250&page={page}")
        prods = data.get("products", [])
        for p in prods:
            b = parse_product(p, r)
            if b:
                beans.append(b)
        if len(prods) < 250:
            break
        time.sleep(1.5)
    return beans, "ok"


def main():
    roasters = json.loads((ROOT / "config/roasters.json").read_text())
    old = {}
    old_path = ROOT / "data/beans.json"
    if old_path.exists():
        old = {b["id"]: b for b in json.loads(old_path.read_text()).get("beans", [])}
    all_beans, report = [], []
    for r in roasters:
        try:
            beans, status = fetch_roaster(r)
        except Exception as e:  # ein kaputter Shop stoppt nicht den ganzen Lauf
            beans, status = [], f"Fehler: {type(e).__name__}"
        report.append({"roaster": r["name"], "status": status, "beans": len(beans)})
        print(f"{r['name']:<28} {status:<30} {len(beans)}", flush=True)
        all_beans.extend(beans)
        time.sleep(2)
    seen = set()
    unique = []
    for b in all_beans:
        if b["id"] in seen:
            continue
        seen.add(b["id"])
        b["first_seen"] = old.get(b["id"], {}).get("first_seen", TODAY)
        unique.append(b)
    if len(unique) < 20 and old:
        print("Zu wenige Bohnen gefunden – alte Daten bleiben bestehen.", file=sys.stderr)
        (ROOT / "data/fetch_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
        return 1
    out = {"updated": TODAY, "beans": sorted(unique, key=lambda b: (b["roaster"], b["name"]))}
    old_path.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    hist = {b["id"]: b["price_per_kg"] for b in unique}
    (ROOT / f"data/history/{TODAY}.json").write_text(json.dumps(hist, ensure_ascii=False))
    (ROOT / "data/fetch_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
    print(f"\n{len(unique)} Bohnen von {sum(1 for x in report if x['beans'])} Röstern.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
