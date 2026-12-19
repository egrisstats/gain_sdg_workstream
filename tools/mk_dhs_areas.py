"""Whole-population values by region, with the region outlines, from the DHS Program API.

Published survey tables only (no microdata). For each survey below it reads the values by region for
basic drinking water, basic sanitation and electricity, the national value, and the survey's own region
outlines (api.dhsprogram.com/rest/dhs/geometry). Outlines are projected into the portal's country frame,
so they sit on the same relief map. Refugee locations from the GAIN examples are counted per region.

Writes data/dhs_areas.json. Run from this repository:  python3 tools/mk_dhs_areas.py
"""
import json, os, re, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "..", "egriss-portal", "build"))
import cmaps  # noqa: E402

API = "https://api.dhsprogram.com/rest/dhs/"
IND = {"6.1.1": "WS_SRCE_P_BAS", "6.2.1": "WS_TLET_P_BAS", "7.1.1": "HC_ELEC_P_ELC"}
WHAT = {"6.1.1": "people with basic drinking water", "6.2.1": "people with basic sanitation", "7.1.1": "people with electricity at home"}
# key: (country ISO, survey id, survey name, atlas name)
SURVEYS = {
    "UGA": ("UGA", "UG2024MIS", "Uganda Malaria Indicator Survey 2024", "Uganda"),
    "CMR_W": ("CMR", "CM2022MIS", "Cameroon Malaria Indicator Survey 2022", "Cameroon"),
}


def get(path, **q):
    q.update(f="json", perpage=1000)
    u = API + path + "?" + urllib.parse.urlencode(q)
    d = json.load(urllib.request.urlopen(u, timeout=240)); time.sleep(.5)
    return d["Data"]


def inside(x, y, ring):
    c = False
    for i in range(len(ring)):
        (x1, y1), (x2, y2) = ring[i - 1], ring[i]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


story = os.path.join(REPO, "..", "GAIN-story", "assets", "countries")
out = {}
for key, (iso, sid, name, atlas) in SURVEYS.items():
    rows = [x for x in get("data", surveyIds=sid, indicatorIds=",".join(IND.values()), breakdown="subnational") if not x["ByVariableLabel"]]
    nat = {x["IndicatorId"]: x["Value"] for x in get("data", surveyIds=sid, indicatorIds=",".join(IND.values()), breakdown="national") if not x["ByVariableLabel"]}
    geo = get("geometry", surveyIds=sid)
    label = {x["RegionId"]: x["CharacteristicLabel"].lstrip(".") for x in rows}
    P, H = cmaps.projector(atlas)
    pts = [p for p in json.load(open(os.path.join(story, iso + ".json")))["pts"] if p[2] in (0, 3)]
    areas, camps = [], {}
    for g in geo:
        n = label.get(g["RegionID"])
        if not n:
            continue
        d, rings = "", []
        for rs in re.findall(r"\(([^()]+)\)", g["Coordinates"]):
            o = []
            for pair in rs.split(","):
                lon, lat = map(float, pair.split()[:2]); xy = P(lon, lat); xy = (round(xy[0], 1), round(xy[1], 1))
                if not o or abs(xy[0] - o[-1][0]) + abs(xy[1] - o[-1][1]) > 0.9:
                    o.append(xy)
            if len(o) >= 4:
                d += "M" + "L".join("%g %g" % v for v in o) + "Z"; rings.append(o)
        areas.append({"n": n, "d": d})
        k = [p for p in pts if any(inside(p[0], p[1], r) for r in rings)]
        if k:
            camps[n] = [len(k), sorted({p[4] for p in k if len(p) > 4 and p[4]})]
    o = {"iso": iso, "survey": sid, "name": name, "year": sid[2:6], "url": "https://www.statcompiler.com/", "ind": {}, "map": {"areas": areas}, "camps": camps}
    for c, ind in IND.items():
        vals = {label[x["RegionId"]]: x["Value"] for x in rows if x["IndicatorId"] == ind and x["RegionId"] in {g["RegionID"] for g in geo}}
        if vals:
            o["ind"][c] = {"what": WHAT[c], "dhs": ind, "nat": nat.get(ind), "vals": vals}
    out[key] = o
    print(key, sid, len(areas), "areas", {c: len(v["vals"]) for c, v in o["ind"].items()}, len(camps), "with refugee locations")
json.dump(out, open(os.path.join(REPO, "data", "dhs_areas.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
