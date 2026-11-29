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
    "dripbag", "drip coffee bags", "drip bags", "merch", "shirt", "tote", "kurs", "course", "workshop", "tasting box", "probier",
    "sample", "set", "box", "bundle", "kalender", "calendar", "instant", "cold brew can", "tee ",
    "tea", "chocolate", "schokolade", "waage", "scale", "kettle", "wasserkocher", "dripper",
    "siebträger", "portafilter", "sieb", "tds", "meter", "pitcher", "brush", "bürste", "paper",
    "papier", "kombucha", "löffel", "spoon", "water", "wasser", "cleaner", "reiniger", "kanne",
    "bereiter", "brewer", "tamper", "v60", "kalita", "chemex", "aeropress", "gear", "glas", "glass",
    "cup", "cups", "tassen", "lanze", "server", "carafe", "karaffe", "buch", "book", "sirup", "syrup",
    "milch", "milk", "maschine", "machine", "mill", "handmühle", "hario", "fellow", "comandante",
    "timemore", "goat story", "rhino", "acaia", "gutscheinkarte", "poster", "cap", "hoodie", "socken",
    "adventskalender", "rohkaffee", "green coffee", "cold brew", "tonic", "canister", "kanister",
    "dampflanze", "cascara", "leveler", "minerals", "geschenk", "techniques", "advent", "cupping", "grips", "decanter", "thermometer", "jug", "kännchen",
]
EQUIPMENT_TYPES = ["zubehör", "zubehor", "equipment", "accessor", "merch", "brew gear", "gear", "hardware"]
COFFEE_HINTS = ["kaffee", "coffee", "espresso", "filter", "bohne", "beans", "omni"]


GEAR = {
    "Waagen": ["waage", "scale", "balanza"],
    "Wasserkocher": ["wasserkocher", "kettle", "hervidor", "stagg"],
    "Siebträger": ["siebträger", "espressomaschine", "espresso machine", "lelit", "rancilio", "profitec", "la marzocco",
                   "ascaso", "rocket espresso", "bezzera", "flair", "la pavoni", "sage bambino", "sage barista", "sage oracle", "sage dual"],
    "Handfilter": ["dripper", "v60", "kalita", "chemex", "aeropress", "orea", "origami", "clever", "handfilter",
                   "french press", "moka", "bialetti", "hario switch"],
    "Mühlen": ["mühle", "grinder", "molinillo", "comandante", "1zpresso", "kinu", "fellow ode", "eureka", "niche zero",
               "baratza", "mahlkönig", "df64", "lagom"],
}
GEAR_EXCLUDE = ["filterpapier", "filter paper", "papers", "paper", "papier", "ersatzteil", "spare", "dichtung", "gasket",
                "reiniger", "cleaner", "bürste", "brush", "gutschein", "kurs", "workshop", "shirt", "tasse", "becher",
                "deckel", "lid", "duschsieb", "shower", "o-ring", "abo", "geschenk", "bundle", "set ", "server", "decanter",
                "tray", "holder", "organizer", "book", "buch", "filtros", "reusable filter", "filter full", "filters",
                "kaffee ", "coffee beans", "washed", "natural", "blend", "röstung", "carafe", "karaffe", "ersatz"]


def parse_gear(p, roaster):
    title = html.unescape(p.get("title", "")).strip()
    tags = p.get("tags") or []
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",")]
    head = " " + " ".join([title, p.get("product_type") or "", " ".join(tags)]).lower() + " "
    t = " " + title.lower() + " "
    if any(x in t for x in GEAR_EXCLUDE):
        return None
    cat = next((c for c, keys in GEAR.items() if any(k in t for k in keys)), None)
    if not cat:
        return None
    prices = []
    avail = False
    for v in p.get("variants", []):
        try:
            prices.append(float(v.get("price")))
        except (TypeError, ValueError):
            pass
        avail = avail or bool(v.get("available", True))
    prices = [x for x in prices if x > 0]
    if not prices:
        return None
    price = min(prices)
    floor = {"Mühlen": 40, "Siebträger": 150, "Handfilter": 15, "Waagen": 20, "Wasserkocher": 25}[cat]
    if price < floor:
        return None
    return {
        "id": f"{slug(roaster['name'])}/{p.get('handle')}",
        "name": title, "roaster": roaster["name"], "roaster_slug": slug(roaster["name"]),
        "url": f"{roaster['url']}/products/{p.get('handle')}",
        "category": cat, "price": price, "available": avail,
    }


def find(text, table):
    return [label for label, keys in table.items() if any(k in text for k in keys)]


def grams_of(variant, product_title=""):
    # Gewicht aus dem Variantennamen hat Vorrang; das Feld "grams" ist oft das Versandgewicht.
    for text in (variant.get("title") or "", product_title):
        m = re.search(r"(\d+(?:[.,]\d+)?)\s*(kg|g)\b", text.lower())
        if m:
            val = float(m.group(1).replace(",", "."))
            g = int(val * 1000) if m.group(2) == "kg" else int(val)
            if 50 <= g <= 5000:
                return g
    g = variant.get("grams") or 0
    return g if 80 <= g <= 1100 else 0


def varieties_of(head, body):
    found = find(" " + head + " ", VARIETIES)
    if found:
        return found[:3]
    # Aus dem Beschreibungstext nur eine ausdrückliche Varietäts-Angabe ("Varietät: ...") werten,
    # und seltene Varietäten nur aus dem Titel, damit Querverweise nicht zu falschen Geishas führen.
    snippets = " ".join(m.group(1) for m in re.finditer(r"(?:varietät|varietaet|variety|varietal|varietals|sorte)\s*:\s*([^.\n<]{0,60})", body))
    rare = {"Geisha", "Sidra", "Laurina", "Eugenioides", "Pink Bourbon", "Wush Wush"}
    return [v for v in find(" " + snippets + " ", VARIETIES) if v not in rare][:3]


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
    ptype = (p.get("product_type") or "").lower()
    if any(e in ptype for e in EQUIPMENT_TYPES):
        return None
    if re.match(r"^\d+\.\s", title):  # Einzeltürchen aus Adventskalendern
        return None
    origins_head = find(" " + head + " ", ORIGINS)
    coffee_head = any(h in head for h in COFFEE_HINTS) or "blend" in head
    if not origins_head and not (coffee_head and find(full, ORIGINS)):
        return None
    variants = []
    for v in p.get("variants", []):
        g = grams_of(v, title)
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
    if not (15 <= ppk <= 1200):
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
        "varieties": varieties_of(head, body.lower()),
        "use": use,
        "grams": best["grams"],
        "price": best["price"],
        "price_per_kg": ppk,
        "available": any(v["available"] for v in variants),
        "decaf": any(k in head for k in ["decaf", "entkoffeiniert"]),
    }


def woo_to_shopify(w):
    """WooCommerce-Store-API-Produkt in die Form bringen, die parse_product erwartet."""
    pr = w.get("prices") or {}
    unit = 10 ** int(pr.get("currency_minor_unit", 2) or 2)
    rng = pr.get("price_range") or {}
    lo = float(rng.get("min_amount") or pr.get("price") or 0) / unit
    hi = float(rng.get("max_amount") or pr.get("price") or 0) / unit
    weights = []
    for a in w.get("attributes") or []:
        for t in a.get("terms") or []:
            m = re.search(r"(\d+(?:[.,]\d+)?)\s*(kg|g)\b", t.get("name", "").lower())
            if m:
                val = float(m.group(1).replace(",", "."))
                weights.append(int(val * 1000) if m.group(2) == "kg" else int(val))
    weights = sorted(set(weights))
    stock = bool(w.get("is_in_stock", True))
    if weights:
        variants = [{"title": f"{weights[0]} g", "price": str(lo), "grams": 0, "available": stock}]
        if len(weights) > 1:
            variants.append({"title": f"{weights[-1]} g", "price": str(hi), "grams": 0, "available": stock})
    else:
        variants = [{"title": "", "price": str(lo), "grams": 0, "available": stock}]
    slug_ = (w.get("permalink") or "").rstrip("/").rsplit("/", 1)[-1] or str(w.get("id"))
    return {
        "title": html.unescape(w.get("name", "")),
        "handle": slug_,
        "product_type": " ".join(c.get("name", "") for c in w.get("categories") or []),
        "tags": [t.get("name", "") for t in w.get("tags") or []],
        "body_html": (w.get("short_description") or "") + " " + (w.get("description") or ""),
        "variants": variants,
        "_url": w.get("permalink"),
    }


def fetch_woo(r):
    base = r["url"].rstrip("/")
    beans = []
    for page in range(1, 6):
        prods = get_json(f"{base}/wp-json/wc/store/v1/products?per_page=100&page={page}")
        if not isinstance(prods, list):
            break
        for w in prods:
            p = woo_to_shopify(w)
            b = parse_product(p, r)
            if b:
                b["url"] = p["_url"] or b["url"]
                beans.append(b)
            else:
                g = parse_gear(p, r)
                if g:
                    g["url"] = p["_url"] or g["url"]
                    GEAR_FOUND.append(g)
        if len(prods) < 100:
            break
        time.sleep(1.5)
    return beans, "ok"


def fetch_roaster(r):
    base = r["url"].rstrip("/")
    if r.get("platform") == "woocommerce":
        if not allowed(base, "/wp-json/wc/store/v1/products"):
            return [], "robots.txt verbietet Abruf"
        return fetch_woo(r)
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
            else:
                g = parse_gear(p, r)
                if g:
                    GEAR_FOUND.append(g)
        if len(prods) < 250:
            break
        time.sleep(1.5)
    return beans, "ok"


GEAR_FOUND = []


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
    gear = list({g["id"]: g for g in GEAR_FOUND}.values())
    (ROOT / "data/gear.json").write_text(json.dumps({"updated": TODAY, "gear": sorted(gear, key=lambda g: (g["category"], g["price"]))}, ensure_ascii=False, indent=1))
    print(f"{len(gear)} Ausrüstungsartikel.")
    print(f"\n{len(unique)} Bohnen von {sum(1 for x in report if x['beans'])} Röstern.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
