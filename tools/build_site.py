#!/usr/bin/env python3
"""Build the data behind index.html, the SDG deep dive of the EGRISS portal.

Reads this repository's data files and, for maps, the egriss-portal repository
checked out next to this one (../egriss-portal). Writes:

  site/sdg.json          values, comparisons, report pages, calculations,
                         values below country level, VNR 2027, outreach
  site/cm.json           country outlines, neighbours and GAIN locations
  site/world.json        world outlines
  site/relief/<ISO>.jpg  shaded relief for each country with values
  sdg/<n>.png            official SDG goal icons that are missing here

The world relief image (site/world_relief.jpg) is made once with
tools/mk_world_relief.py from Natural Earth; it is not rebuilt here.

  python3 tools/build_site.py
"""
import csv, json, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
PORTAL = os.path.join(os.path.dirname(ROOT), "egriss-portal")
OUT = P("site")
os.makedirs(P("site", "relief"), exist_ok=True)

ISO = {"Norway": "NOR", "Lebanon": "LBN", "United Kingdom": "GBR", "Morocco": "MAR", "Rwanda": "RWA", "Egypt": "EGY",
       "Kenya": "KEN", "Uganda": "UGA", "Zambia": "ZMB", "Honduras": "HND", "Italy": "ITA", "Jordan": "JOR", "Somalia": "SOM",
       "Colombia": "COL", "Burkina Faso": "BFA", "Peru": "PER", "Nigeria": "NGA", "DR Congo": "COD",
       "Democratic Republic of the Congo": "COD", "Mexico": "MEX", "Moldova": "MDA", "Republic of Moldova": "MDA",
       "Cameroon": "CMR", "Malawi": "MWI", "Mozambique": "MOZ", "Pakistan": "PAK", "South Sudan": "SSD", "Ecuador": "ECU",
       "Bangladesh": "BGD", "State of Palestine": "PSE"}
NAME = {"1.2.1": "Poverty", "1.4.1": "Basic services", "1.4.2": "Land tenure", "2.1.2": "Food insecurity",
        "2.2.1": "Child stunting", "2.2.2": "Child wasting", "3.1.2": "Skilled birth care", "3.8.1": "Antenatal care",
        "4.1.1": "Learning", "4.1.2": "School completion or attendance", "4.2.1": "Early childhood development",
        "4.2.2": "Organised learning before primary", "4.4.1": "ICT skills", "5.3.1": "Married before 18",
        "6.1.1": "Drinking water", "6.2.1": "Sanitation", "7.1.1": "Electricity", "8.3.1": "Informal work",
        "8.5.2": "Unemployment", "8.7.1": "Child labour", "10.3.1": "Felt discriminated against", "11.1.1": "Housing",
        "16.1.4": "Feeling safe", "16.2.1": "Violent discipline", "16.9.1": "Birth registration",
        "16.b.1": "Equal treatment", "17.8.1": "Internet use"}

num = lambda s: float(re.sub(r"[^0-9.]", "", s)) if s and re.search(r"\d", s) else None
J = lambda f: json.load(open(P("data", f), encoding="utf-8"))

src = J("sdg_values.json")
pri = src["priority_indicators"]
nat = J("sdg_national.json")["values"]

RANGES = {(x["country"], x["sdg"]): x for x in J("sdg_area_ranges.json")["values"]}


def comparison(r):
    c = comparison_one(r)
    x = RANGES.get((r["country"], r["sdg"]))
    if c or not x:
        return c
    vs = sorted(x["areas"].values())
    return {"kind": "range", "lo": vs[0], "hi": vs[-1], "v": None, "areas": x["areas"], "year": x["year"],
            "label": x["label"] + ", " + x["year"], "src": x["source"], "url": x["url"]}


def comparison_one(r):
    same = [n for n in nat if n["country"] == r["country"] and n["sdg"] == r["sdg"] and n["value"] == r["value"] and n.get("same_source")]
    if same:
        n = same[0]
        return {"v": num(n["national"]), "kind": "same", "year": n["year"], "label": "Whole population, same source, " + n["year"],
                "src": n["source"], "url": n.get("url", "")}
    if r["host"]:
        return {"v": num(r["host"]), "kind": "host", "label": "Host population, same survey"}
    hit = [n for n in nat if n["country"] == r["country"] and n["sdg"] == r["sdg"] and n["value"] == r["value"]] or \
          [n for n in nat if n["country"] == r["country"] and n["sdg"] == r["sdg"] and not n["value"]]
    if not hit:
        return None
    n = hit[0]; yr, v = (n.get("match") or [n["year"], n["national"]])
    same = n.get("same_source")
    return {"v": num(v), "kind": "same" if same else "nat", "year": yr,
            "label": ("Whole population, same source, " if same else "Whole country, ") + yr,
            "src": n["source"], "url": n.get("url", "")}

rows = []
for r in src["values"]:
    v = num(r["value"])
    if v is None:
        continue
    rows.append({"c": r["country"], "i": r["sdg"], "n": NAME.get(r["sdg"], r["sdg"]), "v": v, "how": r["how"],
                 "layer": r["layer"], "pop": r["population"], "yr": r["year"], "src": r["source"],
                 "pri": r["sdg"] in pri, "cmp": comparison(r)})

ev = {}
for e in J("sdg_reports.json")["values"]:
    if not os.path.exists(P(e["image"])):
        continue
    ev.setdefault(e["country"], []).append({"i": e["sdg"], "v": e["value"], "pop": e["population"], "img": e["image"],
        "w": e["w"], "h": e["h"], "t": e["title"], "p": e["publisher"], "pg": e["page"], "u": e["url"]})

def rd(f):
    return list(csv.DictReader(open(P("data", f), encoding="utf-8-sig")))
out = [{"c": r["country"], "what": r["source"], "who": r["ask_who"], "pop": r["population"], "ask": r["ask"],
        "st": r["status"], "kind": "Census or national survey"} for r in rd("nso_census_targets.csv")]
out += [{"c": r["country"], "what": r["survey"], "who": r["ask_who"], "pop": r["population"], "ask": r["what_we_need"],
         "st": r["status"], "kind": "MICS"} for r in rd("mics_acquisition_targets.csv")]

# maps come from the portal, so the two sites draw the same countries the same way
s = open(os.path.join(PORTAL, "index.html"), encoding="utf-8").read()
Q, _ = json.JSONDecoder().raw_decode(s[s.index("const Q = ") + 10:])
NAME_OF = {v: k for k, v in ISO.items()}
gen = {k: {**Q["sub"]["gen"][k], "map": Q["sub"]["map"].get(k)} for k in ("KEN", "RWA", "MWI") if k in Q["sub"]["gen"]}
isos = sorted({ISO[r["c"]] for r in rows})
cm = {}
for k in isos:
    m = Q["cm"].get(k)
    if not m:
        continue
    pts = sorted(m["pts"], key=lambda p: -(len(p) > 4 and bool(p[4])))[:400]
    cm[k] = {x: m.get(x) for x in ("w", "h", "land", "near", "nlab")}; cm[k]["pts"] = pts
    rel = os.path.join(PORTAL, "relief", k + ".jpg")
    if os.path.exists(rel):
        shutil.copy(rel, P("site", "relief", k + ".jpg"))
for n in range(1, 18):
    a, b = os.path.join(PORTAL, "sdg", f"{n}.png"), P("sdg", f"{n}.png")
    if os.path.exists(a) and not os.path.exists(b):
        shutil.copy(a, b)

# Nigeria and DR Congo: the survey tables by state or province go on the portal's state outlines, so they get a map
below = J("sdg_below_country.json")
LV = {l["country"]: l for l in below["levels"]}
STATE_MAPS = {
    "NGA": {"lv": "Nigeria", "g": ["IDP", "Host"], "unit": "state", "alias": {}, "wtxt": "using the survey weight"},
    "COD": {"lv": "DR Congo", "g": ["IDP", "Returned IDP", "Repatriated refugee", "Host community"], "unit": "province",
            "alias": {"Kasaï": "KASAI", "Kasaï-Central": "KASAI CENTRAL", "Kasaï-Oriental": "KASAI ORIENTAL"},
            "wtxt": "unweighted, as the file has no weight variable"},
}
for k, o in STATE_MAPS.items():
    st, T = (Q["cm"].get(k) or {}).get("states"), below["tables"].get(k)
    if not st or not T or k in below["maps"]:
        continue
    below["maps"][k] = {"areas": [{"n": x[1], "d": x[0]} for x in st]}
    below["surveys"][k] = {"name": below["names"][k], "survey": LV[o["lv"]]["survey"], "g": o["g"], "unit": o["unit"],
                           "alias": o["alias"], "wtxt": o["wtxt"]}
    below["values"][k] = {c: {"nat": {}, "areas": A} for c, A in T["ind"].items()}
    del below["tables"][k]

# Cameroon, Mozambique, Somalia, Bangladesh: outlines made once by tools/mk_area_maps.py
AM = J("area_maps.json")
GRP = {"CMR": ["IDP household", "Non-displaced household"], "MOZ": ["IDPs in Camps", "IDPs in HC", "Non-displaced Household"],
       "SOM": ["IDP", "Host"], "BGD": ["Refugee camp", "Host"]}
for k, m in AM.items():
    T = below["tables"].get(k)
    if not T or k in below["maps"]:
        continue
    lv = [l for l in below["levels"] if l["country"] == below["names"][k]]
    lv = next((l for l in lv if l["status"] == "calc"), lv[0] if lv else {"survey": ""})
    nm, al = T.get("names") or {}, m.get("alias") or {}
    key = lambda a: al.get(nm.get(a, a), nm.get(a, a))
    below["maps"][k] = {"areas": m["areas"], "vb": m.get("vb"), "src": m["src"]}
    below["surveys"][k] = {"name": below["names"][k], "survey": lv["survey"], "g": GRP[k], "unit": T["unit"], "alias": {},
                           "wtxt": "", "note": lv.get("note", "").replace(" Areas are codes without names.", "")}
    below["values"][k] = {c: {"nat": {}, "areas": {key(x.split("|")[0]) + "|" + x.split("|")[1]: v for x, v in A.items() if not x.startswith("Unknown|")}}
                          for c, A in T["ind"].items()}
    del below["tables"][k]

# Pakistan: whole population by province from the DHS 2017-18, as one more group on the survey map
PKD = J("dhs_pakistan_2017.json"); WG = "Whole population ✱ (DHS 2017-18)"
if "PAK" in below["surveys"] and WG not in below["surveys"]["PAK"]["g"]:
    below["surveys"]["PAK"]["g"].append(WG)
    below["surveys"]["PAK"]["dhs"] = {"group": WG, "note": PKD["about"]}
    for c, o in PKD["ind"].items():
        V = below["values"]["PAK"].get(c)
        if not V:
            continue
        V["nat"][WG] = [o["nat"], None]
        for a, v in o["vals"].items():
            V["areas"][a + "|" + WG] = [v, None]

# Uganda and Cameroon: whole population by region from the DHS Program (tools/mk_dhs_areas.py)
for k, o in J("dhs_areas.json").items():
    gen[k] = {**o, "cname": NAME_OF.get(o["iso"], o["iso"])}
for k in ("KEN", "RWA", "MWI"):
    if k in gen:
        gen[k]["cname"] = NAME_OF.get(k, k)

# displaced people in every country, for the map of where values are missing
popd = {k: [v["name"], v["ref"] + v["asy"], v["idps"], v["sta"], v["oip"]]
        for k, v in J("displacement_population_all_countries.json").items() if v["total"] > 0}

# where each country's refugees come from (top 5), for the country pages
orig = {k: v[:5] for k, v in J("refugee_origins_by_country.json").items() if k in set(ISO.values())}

cover = {v["iso"]: v["pops"] for v in J("idq_population_overlay.json").values()}

# the largest displaced populations with no SDG values yet: who could supply them
NSO = {"SDN": "Central Bureau of Statistics", "SYR": "Central Bureau of Statistics", "YEM": "Central Statistical Organization",
       "UKR": "State Statistics Service of Ukraine", "MMR": "Central Statistical Organization", "USA": "U.S. Census Bureau",
       "IRN": "Statistical Centre of Iran", "ETH": "Ethiopian Statistics Service", "AFG": "National Statistics and Information Authority",
       "DEU": "Federal Statistical Office (Destatis)", "TUR": "Turkish Statistical Institute (TurkStat)",
       "TCD": "Institut national de la statistique, des études économiques et démographiques (INSEED)",
       "HTI": "Institut haïtien de statistique et d'informatique (IHSI)", "IRQ": "Central Statistical Organization",
       "POL": "Statistics Poland", "NER": "Institut national de la statistique", "FRA": "INSEE", "BRA": "IBGE",
       "ESP": "Instituto Nacional de Estadística (INE)", "AZE": "State Statistical Committee"}
have = set(ISO.values())
dpop = J("displacement_population_all_countries.json")
gaps = []
for k, v in sorted(dpop.items(), key=lambda kv: -kv[1]["total"]):
    if k in have or v["total"] <= 0:
        continue
    c = Q["ctry"].get(k, {})
    ex = sorted(([e[1], e[2], e[3], e[7], e[8]] for e in c.get("ex", [])), key=lambda e: -(e[0] or 0))
    gaps.append({"iso": k, "n": v["name"], "pop": [v["ref"] + v["asy"], v["idps"], v["sta"], v["oip"]], "nso": NSO.get(k, ""),
                 "ex": ex, "idq": [Q["surveys"][i][1] for i in c.get("sv", []) if i < len(Q["surveys"])]})
    if len(gaps) == 20:
        break

D = {"gaps": gaps, "cover": cover, "orig": orig, "rows": rows, "name": NAME, "pri": pri, "iso": ISO, "ev": ev, "popd": popd,
     "calc": J("sdg_calculations.json")["indicators"], "below": below,
     "gen": gen, "vnr": J("vnr_2027.json"), "out": out, "ds": J("sdg_datasets.json")["datasets"]}
json.dump(D, open(P("site", "sdg.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
json.dump(cm, open(P("site", "cm.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
json.dump({"type": "FeatureCollection", "features": Q["geo"]}, open(P("site", "world.json"), "w"), separators=(",", ":"))
print(f"{len(rows)} values, {len({r['c'] for r in rows})} countries, {sum(1 for r in rows if r['cmp'])} with a comparison, "
      f"{sum(len(v) for v in ev.values())} report pages, {len(cm)} country maps")
