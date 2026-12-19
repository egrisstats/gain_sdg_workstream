"""Outlines for the values below country level that have no map in the portal yet.

Projects district outlines into the same frame as the portal's country maps, so they sit on the
same relief. Writes data/area_maps.json: {ISO: {"areas": [{"n", "d"}], "vb": "x y w h", "src": ...}}.

Run once, from this repository:
    python3 tools/mk_area_maps.py <folder with BGD.geojson, CMR.geojson, MOZ.geojson>

The outlines are the simplified files of geoBoundaries (gbOpen), which are not kept here:
  BGD ADM3 (upazilas)  Bangladesh Bureau of Statistics and OCHA ROAP, 2020, CC BY 3.0 IGO
  CMR ADM2 (divisions) Open Africa, 2016, CC BY 4.0
  MOZ ADM2 (districts) INE Mozambique and OCHA ROSEA, 2019, CC BY 3.0 IGO
Somalia's regions come from the GAIN story's country file (OCHA common operational datasets), already
in the same frame. The projection is the portal's own (egriss-portal/build/cmaps.py).
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
PORTAL_BUILD = os.path.join(REPO, "..", "egriss-portal", "build")
sys.path.insert(0, PORTAL_BUILD)
import cmaps  # noqa: E402

SRC = {
    "BGD": "Upazila outlines: geoBoundaries, from the Bangladesh Bureau of Statistics and OCHA ROAP (CC BY 3.0 IGO).",
    "CMR": "Division outlines: geoBoundaries, from Open Africa (CC BY 4.0).",
    "MOZ": "District outlines: geoBoundaries, from INE Mozambique and OCHA ROSEA (CC BY 3.0 IGO).",
    "SOM": "Region outlines: OCHA common operational datasets, via HDX.",
}
ATLAS = {"BGD": "Bangladesh", "CMR": "Cameroon", "MOZ": "Mozambique"}
# names in the survey tables -> names in the outlines
ALIAS = {"BGD": {"CHAKARIA": "Chakaria", "UKHIA": "Ukhia", "Naikhongchhori": "Naikhongchhari"},
         "CMR": {"BAMBOUTOS": "Bamboutos", "MENOUA": "Menoua", "MIFI": "Mifi", "NOUN": "Noun"},
         "MOZ": {"Cidade De Pemba": "Cidade De Pemba"}}

below = json.load(open(os.path.join(REPO, "data", "sdg_below_country.json"), encoding="utf-8"))


def table_areas(iso):
    T = below["tables"][iso]
    names = T.get("names") or {}
    return {names.get(k.split("|")[0], k.split("|")[0]) for v in T["ind"].values() for k in v}


def project(iso, gj):
    P, H = cmaps.projector(ATLAS[iso])
    out = []
    for f in json.load(open(gj, encoding="utf-8"))["features"]:
        d, pts = "", []
        for r in cmaps.rings(f["geometry"]):
            o = []
            for v in r:
                xy = P(*v[:2]); xy = (round(xy[0], 1), round(xy[1], 1))
                if not o or abs(xy[0] - o[-1][0]) + abs(xy[1] - o[-1][1]) > 0.35:
                    o.append(xy)
            if len(o) < 4:
                continue
            d += "M" + "L".join("%g %g" % v for v in o) + "Z"; pts += o
        if d:
            out.append({"n": f["properties"]["shapeName"], "d": d,
                        "bb": [min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)]})
    return out


def keep_near(iso, areas, grow=0.9):
    """The areas with values and their neighbours, and a view box around them."""
    want = {ALIAS.get(iso, {}).get(a, a).lower() for a in table_areas(iso)}
    hit = [a for a in areas if a["n"].lower() in want]
    missing = want - {a["n"].lower() for a in hit} - {"unknown"}
    if missing:
        print(iso, "no outline for", sorted(missing), file=sys.stderr)
    x0 = min(a["bb"][0] for a in hit); y0 = min(a["bb"][1] for a in hit)
    x1 = max(a["bb"][2] for a in hit); y1 = max(a["bb"][3] for a in hit)
    s = max(max(x1 - x0, y1 - y0) * (1 + grow), 110); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    X0, Y0, X1, Y1 = cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2
    near = [a for a in areas if a["bb"][2] > X0 and a["bb"][0] < X1 and a["bb"][3] > Y0 and a["bb"][1] < Y1]
    return [{"n": a["n"], "d": a["d"]} for a in near], "%g %g %g %g" % (round(X0, 1), round(Y0, 1), round(s, 1), round(s, 1))


if __name__ == "__main__":
    src = sys.argv[1]
    res = {}
    for iso in ("BGD", "CMR", "MOZ"):
        areas, vb = keep_near(iso, project(iso, os.path.join(src, iso + ".geojson")))
        res[iso] = {"areas": areas, "vb": vb, "alias": ALIAS.get(iso, {}), "src": SRC[iso]}
    story = os.path.join(REPO, "..", "GAIN-story", "assets", "countries", "SOM.json")
    som = json.load(open(story, encoding="utf-8"))
    res["SOM"] = {"areas": [{"n": s[1], "d": s[0]} for s in som["states"]], "alias": {}, "src": SRC["SOM"]}
    json.dump(res, open(os.path.join(REPO, "data", "area_maps.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    for k, v in res.items():
        print(k, len(v["areas"]), "areas", v.get("vb", ""))
