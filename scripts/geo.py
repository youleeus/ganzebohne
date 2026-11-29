"""Erzeugt SVG-Karten aus TopoJSON (world-atlas, Natural Earth, gemeinfrei)."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ISO-3166 numerisch für unsere deutschen Herkunftsnamen
ISO = {
    "Äthiopien": "231", "Kenia": "404", "Kolumbien": "170", "Brasilien": "076", "Panama": "591",
    "Guatemala": "320", "Costa Rica": "188", "Honduras": "340", "El Salvador": "222",
    "Nicaragua": "558", "Peru": "604", "Bolivien": "068", "Ecuador": "218", "Mexiko": "484",
    "Ruanda": "646", "Burundi": "108", "Uganda": "800", "Tansania": "834", "Indonesien": "360",
    "Indien": "356", "Jemen": "887", "Kongo": "180", "Malawi": "454", "China": "156",
    "Papua-Neuguinea": "598",
}


def _load(name):
    return json.loads((ROOT / "data/geo" / name).read_text())


def _decode(topo):
    sx, sy = topo["transform"]["scale"]
    tx, ty = topo["transform"]["translate"]
    arcs = []
    for arc in topo["arcs"]:
        x = y = 0
        pts = []
        for dx, dy in arc:
            x += dx
            y += dy
            pts.append((x * sx + tx, y * sy + ty))
        arcs.append(pts)
    return arcs


def _ring(arcs, idxs):
    pts = []
    for i in idxs:
        a = arcs[i] if i >= 0 else list(reversed(arcs[~i]))
        pts.extend(a if not pts else a[1:])
    return pts


def countries(name):
    topo = _load(name)
    arcs = _decode(topo)
    out = []
    for g in topo["objects"]["countries"]["geometries"]:
        polys = []
        if g["type"] == "Polygon":
            polys = [g["arcs"]]
        elif g["type"] == "MultiPolygon":
            polys = g["arcs"]
        rings = [_ring(arcs, r) for poly in polys for r in poly]
        out.append({"id": str(g.get("id", "")).zfill(3), "name": g.get("properties", {}).get("name", ""), "rings": rings})
    return out


class Projection:
    """Plattkarte mit Kosinus-Korrektur der Mittelbreite."""

    def __init__(self, lon0, lon1, lat0, lat1, width):
        self.lon0, self.lat1 = lon0, lat1
        k = math.cos(math.radians((lat0 + lat1) / 2))
        self.sx = width / (lon1 - lon0)
        self.sy = self.sx / k
        self.w = width
        self.h = (lat1 - lat0) * self.sy
        self.box = (lon0, lon1, lat0, lat1)

    def __call__(self, lon, lat):
        return ((lon - self.lon0) * self.sx, (self.lat1 - lat) * self.sy)


def path(rings, proj, min_step=0.8):
    m = 10
    d = []
    for ring in rings:
        pts = []
        for lon, lat in ring:
            x, y = proj(lon, lat)
            x = min(max(x, -m), proj.w + m)
            y = min(max(y, -m), proj.h + m)
            if pts and abs(x - pts[-1][0]) + abs(y - pts[-1][1]) < min_step:
                continue
            pts.append((x, y))
        if len(pts) < 3:
            continue
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        if max(xs) - min(xs) < 2 and max(ys) - min(ys) < 2:
            continue
        if max(xs) <= -m + 0.1 or min(xs) >= proj.w + m - 0.1 or max(ys) <= -m + 0.1 or min(ys) >= proj.h + m - 0.1:
            continue
        d.append("M" + "L".join(f"{x:.0f} {y:.0f}" for x, y in pts) + "Z")
    return "".join(d)


def world_map(counts, highlight=None, links=None):
    links = links or {}
    """Kaffeegürtel-Karte: Herkunftsländer nach Anzahl aktueller Kaffees eingefärbt."""
    proj = Projection(-120, 160, -38, 38, 1000)
    mx = max(counts.values()) if counts else 1
    by_iso = {ISO[k]: (k, v) for k, v in counts.items() if k in ISO}
    shapes = []
    for c in countries("countries-110m.json"):
        d = path(c["rings"], proj, 1.6)
        if not d:
            continue
        if c["id"] in by_iso:
            name, n = by_iso[c["id"]]
            level = 1 + min(3, int(3 * n / mx))
            cls = f"o o{level}" + (" hl" if name == highlight else "")
            el = f'<path class="{cls}" d="{d}"><title>{name}: {n} Kaffees</title></path>'
            if name in links:
                el = f'<a href="{links[name]}" aria-label="{name}: {n} Kaffees">{el}</a>'
            shapes.append(el)
        else:
            shapes.append(f'<path class="land" d="{d}"/>')
    y0 = proj(0, 23.44)[1]
    y1 = proj(0, -23.44)[1]
    belt = (f'<rect class="belt" x="0" y="{y0:.1f}" width="{proj.w:.0f}" height="{y1 - y0:.1f}"/>'
            f'<line class="tropic" x1="0" x2="{proj.w:.0f}" y1="{y0:.1f}" y2="{y0:.1f}"/>'
            f'<line class="tropic" x1="0" x2="{proj.w:.0f}" y1="{y1:.1f}" y2="{y1:.1f}"/>')
    return (f'<svg class="map world" viewBox="0 0 {proj.w:.0f} {proj.h:.0f}" role="img" '
            f'aria-label="Weltkarte der Herkunftsländer im Kaffeegürtel">{belt}{"".join(shapes)}</svg>')


def roaster_map(points):
    """Röstereien in Mitteleuropa. points: [{name, lat, lon, count, url}]"""
    proj = Projection(3, 19.5, 45.4, 56.1, 800)
    shapes = []
    for c in countries("countries-50m.json"):
        d = path(c["rings"], proj, 1.6)
        if d:
            cls = "land dach" if c["id"] in ("276", "040", "756") else "land"
            shapes.append(f'<path class="{cls}" d="{d}"/>')
    dots = []
    cities = {}
    for p in points:
        cities.setdefault((p["lat"], p["lon"]), []).append(p)
    for (lat, lon), ps in cities.items():
        x, y = proj(lon, lat)
        n = sum(p["count"] for p in ps)
        r = 4 + min(10, math.sqrt(n) * 1.3)
        names = ", ".join(f'{p["name"]} ({p["count"]})' for p in ps)
        label = ps[0]["city"]
        href = ps[0].get("href") if len(ps) == 1 else None
        open_a, close_a = (f'<a href="{href}">', '</a>') if href else ("", "")
        dots.append(f'{open_a}<g class="city"><circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}"><title>{names}</title></circle>'
                    f'<text x="{x + r + 4:.1f}" y="{y + 4:.1f}">{label}</text></g>{close_a}')
    return (f'<svg class="map europe" viewBox="0 0 {proj.w:.0f} {proj.h:.0f}" role="img" '
            f'aria-label="Karte der Röstereien in Mitteleuropa">{"".join(shapes)}{"".join(dots)}</svg>')
