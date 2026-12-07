"""Step 3: self-contained interactive map (a single HTML file, Leaflet embedded).

Each municipality with 5,000+ inhabitants is a circle coloured by its rate, or by the gap to
what its density would predict; a second layer colours the départements.
Run after crimes.py.
"""
import base64
import json

import numpy as np
import pandas as pd

from crimes import TYPES, VARIABLES

TYPE_NAMES = list(TYPES.values())


def centres():
    """Approximate centre of each municipality: mean of the vertices of its largest outline."""
    out = {}
    for f in json.load(open("data/communes.geojson"))["features"]:
        g = f["geometry"]
        if not g:
            continue
        rings = [p[0] for p in g["coordinates"]] if g["type"] == "MultiPolygon" else [g["coordinates"][0]]
        a = np.array(max(rings, key=len))
        out[f["properties"]["code"]] = (f["properties"]["nom"], a[:, 1].mean(), a[:, 0].mean())
    return out


def style_css():
    """Shared web style of the maps, with the Inter font embedded in base64 (no network call)."""
    font = base64.b64encode(open("style/inter-latin-wght-normal.woff2", "rb").read()).decode()
    return open("style/map-ash.css", encoding="utf-8").read().replace("__INTER_WOFF2__", font)


def main():
    df = pd.read_csv("tables/municipalities.csv", dtype={"code": str}).set_index("code")
    dep = pd.read_csv("tables/departements.csv", dtype={"dep": str}).set_index("dep")
    res = json.load(open("results.json"))
    geo = centres()

    # Rate expected from density alone: regression line of log(rate) on log(density)
    for t in TYPE_NAMES:
        ok = df[t] > 0
        slope, const = np.polyfit(df.loc[ok, "log_density"], np.log(df.loc[ok, t]), 1)
        df["ratio " + t] = df[t] / np.exp(const + slope * df.log_density)

    municipalities, missing = [], 0
    for code, c in df.iterrows():
        if code not in geo:
            missing += 1
            continue
        name, lat, lon = geo[code]
        val = lambda x, n: None if pd.isna(x) else round(float(x), n)
        municipalities.append([round(lat, 4), round(lon, 4), name, code[:2], int(c.population)]
                              + [val(c[t], 2) for t in TYPE_NAMES]
                              + [val(c["ratio " + t], 2) for t in TYPE_NAMES]
                              + [val(c.density, 0), val(c.income, 0), val(c.poverty, 1), val(c.unemployment, 1),
                                 val(c.youth, 1), val(c.social_housing, 1), val(c.second_homes, 1)])
    departements = {d: [None if pd.isna(dep.loc[d, t]) else float(dep.loc[d, t]) for t in TYPE_NAMES]
                    for d in dep.index}
    partial = {t: [round(res["partial_correlation"][v][t], 2) for v in VARIABLES if v != "log_density"]
               for t in TYPE_NAMES}

    outlines = json.load(open("data/departements.geojson"))
    rnd = lambda c: [round(c[0], 3), round(c[1], 3)] if isinstance(c[0], float) else [rnd(x) for x in c]
    for f in outlines["features"]:
        f["geometry"]["coordinates"] = rnd(f["geometry"]["coordinates"])

    replace = {
        "__MUNICIPALITIES__": municipalities, "__DEPARTEMENTS__": departements, "__OUTLINES__": outlines,
        "__TYPES__": TYPE_NAMES, "__PARTIAL__": partial,
        "__VARIABLES__": [label for v, label in VARIABLES.items() if v != "log_density"],
    }
    page = open("map_template.html", encoding="utf-8").read()
    for key, value in replace.items():
        page = page.replace(key, json.dumps(value, ensure_ascii=False, separators=(",", ":")))
    page = (page.replace("__STYLE_CSS__", style_css())
                .replace("__STYLE_JS__", open("style/map-ash.js", encoding="utf-8").read())
                .replace("__LEAFLET_CSS__", open("vendor/leaflet.css").read())     # Leaflet 1.9.4 embedded:
                .replace("__LEAFLET_JS__", open("vendor/leaflet.js").read()))      # the page works offline
    open("crime_map.html", "w", encoding="utf-8").write(page)
    print(f"crime_map.html: {len(municipalities)} municipalities ({missing} without outline), {len(page) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
