#!/usr/bin/env python3
"""Builds the two detail pages of the SDG site:

  calculated.html     how each value was calculated from a survey file, the check of each one,
                      and the values read from published reports with the page they came from
  below-country.html  the values by state, province or district

Reads data/sdg_calculations.json, data/sdg_reports.json and data/sdg_below_country.json.
The page head and the brand bar are taken from index.html so the pages stay alike.

  python3 tools/build_detail.py
"""
import sys
sys.exit("Retired on 19 Dec 2026: calculated.html and below-country.html now forward to index.html, the single SDG page. "
         "Its data is built by tools/build_site.py.")
import html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
E = lambda s: html.escape(str(s if s is not None else ""))
J = lambda f: json.load(open(P("data", f), encoding="utf-8"))

# short names for indicators that only come from reports (the same names as on the portal)
RNAME = {"1.2.1": "Poverty", "2.2.1": "Child stunting", "2.2.2": "Child wasting", "3.1.2": "Skilled birth care", "3.8.1": "Antenatal care",
         "4.2.1": "Early childhood development", "4.2.2": "Organised learning before primary", "4.4.1": "ICT skills", "5.3.1": "Married before 18",
         "8.3.1": "Informal work", "8.5.2": "Unemployment", "8.7.1": "Child labour", "10.3.1": "Felt discriminated against",
         "16.1.4": "Feeling safe walking alone", "16.2.1": "Violent discipline of children", "17.8.1": "Internet use"}
calc, reports, below = J("sdg_calculations.json"), J("sdg_reports.json")["values"], J("sdg_below_country.json")
home = open(P("index.html"), encoding="utf-8").read()
style = re.search(r"<style>.*?</style>", home, re.S).group(0)
fonts = "".join(re.findall(r'<link[^>]+fonts[^>]*>', home))
brand = re.search(r'<div class="brandbar">.*?</div>\s*(?=<section)', home, re.S).group(0)
script = open(P("tools", "fds_values.py"), encoding="utf-8").read()

GOALS = {1: "#E5243B", 2: "#DDA63A", 4: "#C5192D", 6: "#26BDE2", 7: "#FCC30B", 8: "#A21942", 10: "#DD1367", 11: "#FD9D24", 16: "#00689D", 17: "#19486A"}
goal = lambda code: int(str(code).split(".")[0])
gcol = lambda code: GOALS.get(goal(code), "#3b71b9")
order = lambda code: [int(x) if x.isdigit() else 99 for x in str(code).split(".")]
num = lambda n: format(int(n), ",")
pct = lambda v: "" if v is None else ("%s%%" % (round(v * 10) / 10)).replace(".0%", "%")
plural = lambda n, one, many: "%s %s" % (num(n), one if n == 1 else many)
IND = {i["code"]: i for i in calc["indicators"]}
PORTAL = "https://egrisstats.github.io/egriss-portal/"

CHECK = {"ok": ("ok", "Checked", "The recalculation from the survey file gives the published value."),
         "near": ("tbc", "Within 1 point", "The recalculation is within one percentage point of the published value."),
         "diff": ("flag", "Not reproduced", "The recalculation does not give the published value."),
         "fix": ("flag", "Corrected", "The published value does not follow the definition. The value shown is the recalculation."),
         "new": ("new", "New", "Not in the published values file."),
         "none": ("tbc", "Not recalculated", "The survey file was not available for a recalculation.")}

CSS = """<style>
.plain{color:var(--soft);font-size:14px;line-height:1.7}.plain a,.fl a,.rsrc a,.jump a{color:var(--accent)}
.jump{display:flex;flex-wrap:wrap;gap:8px;margin:6px 0 0}
.jump a{font-size:12.5px;font-weight:600;text-decoration:none;border:1px solid var(--line);border-radius:999px;padding:6px 12px;background:var(--panel);white-space:nowrap}
.jump a:hover{border-color:var(--accent)}
.ind{border-top:4px solid var(--gc,var(--accent));border-radius:14px;background:var(--panel);border-left:1px solid var(--line);border-right:1px solid var(--line);border-bottom:1px solid var(--line);padding:18px;margin:34px 0 12px;box-shadow:var(--shadow);scroll-margin-top:80px}
.ind h2{margin:0 0 2px;font-size:1.25rem}.ind .code{font-family:"IBM Plex Mono",monospace;font-size:11.5px;letter-spacing:.12em;text-transform:uppercase;color:var(--soft);font-weight:600}
.frac{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:12px 0 4px}
.frac div{border:1px solid var(--line);border-radius:10px;padding:10px 12px;font-size:13.5px}
.frac small,.hk{display:block;font-family:"IBM Plex Mono",monospace;font-size:10.5px;letter-spacing:.1em;text-transform:uppercase;color:var(--faint);font-weight:600}
.row{border:1px solid var(--line);border-radius:12px;background:var(--panel);padding:16px;margin:10px 0;scroll-margin-top:80px}
.row:target,.rep:target,.ind:target,.ctry:target{outline:2px solid var(--accent);outline-offset:2px}
.rh{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;align-items:baseline}.rh b{font-size:1.02rem}.rh span{color:var(--soft);font-size:13px}
.vals{display:grid;gap:6px;margin:10px 0 12px}
.vbar{display:grid;grid-template-columns:minmax(110px,190px) 1fr 52px;gap:10px;align-items:center;font-size:13px}
.vbar .track{height:9px;border-radius:5px;background:var(--line);overflow:hidden}.vbar .track i{display:block;height:100%;background:var(--gc,var(--accent));border-radius:5px}
.vbar.h .track i{background:var(--faint)}.vbar b{text-align:right;font-variant-numeric:tabular-nums}
.how{display:grid;grid-template-columns:88px 1fr;gap:7px 14px;font-size:13.5px;margin:0}
.how dt{margin:0;padding-top:2px}.how dd{margin:0;color:var(--ink);overflow-wrap:anywhere}
.mono{font-family:"IBM Plex Mono",monospace;font-size:12.5px;color:var(--soft)}
.var{font-family:"IBM Plex Mono",monospace;font-size:12px;border:1px solid var(--line);border-radius:6px;padding:1px 6px;margin-right:4px;white-space:nowrap}
.fl{display:flex;gap:10px;align-items:flex-start;font-size:13px;color:var(--soft);margin:10px 0 0}
.fl .pill{flex:none}
.pill.ok{background:color-mix(in srgb,var(--green) 15%,transparent);border-color:color-mix(in srgb,var(--green) 40%,transparent);color:var(--ink)}
.pill.flag{background:color-mix(in srgb,var(--coral) 12%,transparent);border-color:color-mix(in srgb,var(--coral) 42%,transparent);color:var(--ink)}
.pill.tbc,.pill.new{background:color-mix(in srgb,var(--gold) 14%,transparent);border-color:color-mix(in srgb,var(--gold) 45%,transparent);color:var(--ink)}
details{margin:10px 0 0;font-size:13px}details summary{cursor:pointer;color:var(--accent);font-weight:600}
.qs{margin:8px 0 0;padding:0;list-style:none;display:grid;gap:8px}.qs li{border-left:2px solid var(--line);padding-left:10px;color:var(--soft)}
.qs li b{color:var(--ink);font-weight:600}
pre.syn{background:color-mix(in srgb,var(--ink) 5%,var(--panel));border:1px solid var(--line);border-radius:10px;padding:14px;overflow:auto;max-height:520px;font:400 12px/1.55 "IBM Plex Mono",monospace;color:var(--ink);white-space:pre}
.ctry{scroll-margin-top:80px}.ctry h2{margin-bottom:2px}
.rep{border:1px solid var(--line);border-left:4px solid var(--gc,var(--accent));border-radius:12px;background:var(--panel);padding:14px 16px;margin:10px 0;scroll-margin-top:80px}
.rep .top{display:flex;justify-content:space-between;gap:14px;align-items:baseline}.rep .top b.v{font-size:1.4rem;font-weight:800;font-family:"Poppins",sans-serif;white-space:nowrap}
.rep small{color:var(--soft);font-size:12.5px;display:block}
.rep figure{margin:12px 0 6px}.rep img{max-width:100%;height:auto;border:1px solid var(--line);border-radius:8px;display:block;background:#fff}
.rsrc{font-size:12.5px;color:var(--soft);margin:6px 0 0}
.tw{overflow-x:auto;margin:8px 0 0}
table.snt{border-collapse:collapse;width:100%;font-size:13px;min-width:420px}
table.snt th{text-align:left;font-family:"IBM Plex Mono",monospace;font-size:10.5px;letter-spacing:.08em;text-transform:uppercase;color:var(--faint);font-weight:600;padding:7px 10px;border-bottom:1px solid var(--line)}
table.snt td{padding:7px 10px;border-bottom:1px solid var(--line);vertical-align:top}
table.snt td .v{font-weight:700;font-variant-numeric:tabular-nums}table.snt td .n{color:var(--faint);font-size:12px}
table.snt tr.nat td{background:color-mix(in srgb,var(--accent) 6%,transparent)}
.sm{font-family:"IBM Plex Mono",monospace;font-size:10px;border:1px solid color-mix(in srgb,var(--gold) 45%,transparent);border-radius:10px;padding:1px 6px;color:var(--ink);background:color-mix(in srgb,var(--gold) 14%,transparent);margin-left:4px}
.blk{border:1px solid var(--line);border-radius:12px;background:var(--panel);padding:16px;margin:12px 0;scroll-margin-top:80px}
.blk h3{margin:0 0 2px;font-size:1rem}.blk:target{outline:2px solid var(--accent);outline-offset:2px}
.mapbox{border:1px solid var(--line);border-radius:14px;background:var(--panel);padding:14px;margin:12px 0;box-shadow:var(--shadow)}
.mapbox svg{width:100%;height:auto;display:block;max-height:520px}
.mapbox .ctl{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 8px;align-items:center}
.mapbox .ctl span{font-family:"IBM Plex Mono",monospace;font-size:10.5px;letter-spacing:.1em;text-transform:uppercase;color:var(--faint);font-weight:600;margin-right:4px}
.mapbox button{font:600 12.5px "IBM Plex Sans",sans-serif;border:1px solid var(--line);border-radius:999px;padding:6px 12px;background:var(--panel);color:var(--ink);cursor:pointer}
.mapbox button[aria-pressed="true"]{background:var(--accent);border-color:var(--accent);color:#fff}
.mapbox button:focus-visible,.jump a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.mapbox path{stroke:var(--bg);stroke-width:1.2}.mapbox path.none{fill:color-mix(in srgb,var(--faint) 16%,var(--panel));stroke:var(--line)}
.mapbox text{font:600 11px "IBM Plex Sans",sans-serif;fill:var(--ink);paint-order:stroke;stroke:var(--panel);stroke-width:3px;text-anchor:middle;pointer-events:none}
.mapbox circle{fill:var(--panel);stroke:var(--ink);stroke-width:1.4}
.lg{display:flex;align-items:center;gap:8px;font-size:12px;color:var(--soft);margin-top:8px;flex-wrap:wrap}
.lg i{display:inline-block;width:120px;height:9px;border-radius:5px;background:linear-gradient(90deg,color-mix(in srgb,var(--accent) 12%,var(--panel)),var(--accent))}
.lg u{display:inline-block;width:14px;height:9px;border-radius:3px;background:color-mix(in srgb,var(--faint) 16%,var(--panel));border:1px solid var(--line);text-decoration:none}
@media(max-width:640px){.frac{grid-template-columns:1fr}.how{grid-template-columns:1fr;gap:2px 0}.how dt{margin-top:8px}.vbar{grid-template-columns:1fr 60px 48px}.kpis{grid-template-columns:repeat(2,1fr)}}
</style>"""


def page(title, desc, body):
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>%s · EGRISS SDG workstream</title>
<meta name="description" content="%s">
%s
%s
%s</head>
<body><div class="wrap">
  %s
%s
</div></body></html>
""" % (E(title), E(desc), fonts, style, CSS, brand, body)


def hero(title, lede, ctas):
    return """  <section class="hero"><div class="hero-in">
    <p class="eyebrow">EGRISS · SDG workstream</p>
    <h1>%s</h1>
    <p class="lede">%s</p>
    %s
  </div></section>""" % (title, lede, "\n    ".join('<a class="cta%s" href="%s">%s</a>' % (" ghost" if i else "", h, E(t)) for i, (h, t) in enumerate(ctas)))


def kpis(items):
    return '<div class="kpis" style="grid-template-columns:repeat(%d,1fr)">%s</div>' % (
        len(items), "".join('<div class="kpi"><b>%s</b><span>%s</span></div>' % (E(a), E(b)) for a, b in items))


# ------------------------------------------------------------------ calculated.html
def var_chip(v):
    return '<span class="var">%s</span>' % E(v)


def questions(r):
    out = []
    for v in list(r.get("vars") or []) + [r.get("gv"), r.get("w")]:
        q = v and calc["variables"].get("%s:%s" % (r["country"], v))
        if not q or any(v == x[0] for x in out):
            continue
        cats = " · ".join("%s = %s" % (a, b) for a, b in q.get("cats") or [])
        more = " · and %d more" % q["more"] if q.get("more") else ""
        out.append((v, '<li><b>%s</b> %s%s%s%s</li>' % (
            E(v), E(q.get("q", "")), '<br><span class="mono">%s%s</span>' % (E(cats), E(more)) if cats else "",
            "<br>" + E(q["note"]) if q.get("note") else "",
            ' <a href="%s" target="_blank" rel="noopener">%s ↗</a>' % (E(q["url"]), E(q.get("src") or "Data dictionary")) if q.get("url") else (" · " + E(q["src"]) if q.get("src") else ""))))
    return '<details><summary>The questions as asked, with answer codes</summary><ul class="qs">%s</ul></details>' % "".join(x[1] for x in out) if out else ""


def check_line(r):
    v = r.get("v") or {"st": "none"}
    cls, lab, tip = CHECK[v["st"]]
    if v["st"] == "none":
        return '<div class="fl"><i class="pill %s">%s</i><span>%s</span></div>' % (cls, lab, tip)
    rc = [pct(x) for x in v.get("rc") or [] if x is not None]
    pub = ["%s%%" % x for x in v.get("pub") or [] if x is not None]
    n = [num(x) for x in v.get("n") or [] if x]
    third = "".join(" %s: %s (%s records)." % (E(k), pct(x[0]), num(x[1])) for k, x in (v.get("third") or {}).items())
    s = '<div class="fl"><i class="pill %s" title="%s">%s</i><span>Recalculated from the file: <b style="color:var(--ink)">%s</b>%s.%s%s</span></div>' % (
        cls, E(tip), lab, " and ".join(rc), " · published: " + " and ".join(pub) if pub else "",
        " Records: %s." % " and ".join(n) if n else "", third)
    if v.get("note"):
        s += '<div class="fl"><i class="pill %s">%s</i><span>%s</span></div>' % ("flag" if v["st"] == "fix" else "", "Why" if v["st"] == "fix" else "Note", E(v["note"]))
    return s


def calc_row(r, code):
    w = r.get("w") or ""
    wv = w and w not in ("weighted", "unweighted") and " " not in w
    weight = ('<i class="pill flag">Unweighted</i>' if w == "unweighted" else var_chip(w) if wv else
              'Weighted <span class="mono">(variable not recorded)</span>' if w == "weighted" else E(w))
    bar = lambda lab, v, cls: '<div class="vbar %s"><span>%s</span><div class="track"><i style="width:%s%%"></i></div><b>%s%%</b></div>' % (cls, E(lab), v, v)
    how = [("Asked", "%s<br>%s" % (E(r.get("what")), "".join(var_chip(v) for v in r.get("vars") or []) or '<span class="mono">variable not named</span>')),
           ("Counted", E(r.get("rule")))]
    if r.get("den"):
        how.append(("Among", E(r["den"]) + (' <span class="mono">· unit: %s</span>' % E(r["lvl"].lower()) if r.get("lvl") else "")))
    how.append(("Groups", (var_chip(r["gv"]) if r.get("gv") else "Whole sample ") + E(" · ".join(x for x in r.get("gc") or [] if x))))
    how.append(("Weight", weight))
    if r.get("file"):
        how.append(("File", '<span class="mono">%s</span>' % E(r["file"])))
    sk = (r.get("v") or {}).get("script")
    where = ('<p class="rsrc">Script: <a href="#script">the Forced Displacement Survey script on this page</a>.</p>' if sk == "fds" else
             '<p class="rsrc">Recalculated with a script kept with the Secretariat\'s working files. It is not shown here yet.</p>' if sk else "")
    return """<article class="row" id="%s" style="--gc:%s">
  <div class="rh"><b>%s%s</b><span>%s</span></div>
  <div class="vals">%s%s</div>
  <dl class="how">%s</dl>
  %s%s%s%s
  <p class="rsrc"><a href="sdg-map.html#country=%s">%s on the map</a> · <a href="%s#sdg/%s">%s in the EGRISS portal ↗</a></p>
</article>""" % (
        E(r["id"]), gcol(code), E(r["country"]), " · " + E(r["year"]) if r.get("year") else "", E(r.get("fam")),
        bar(r.get("g1") or "", r["r"], "r"),
        bar(r.get("g2") or "Host", r["h"], "h") if r.get("h") is not None else '<span class="mono">No comparison group in this survey</span>',
        "".join('<dt class="hk">%s</dt><dd>%s</dd>' % x for x in how),
        check_line(r), questions(r), where,
        '<div class="fl"><i class="pill">Before 2018</i><span>Outside the map\'s time scope.</span></div>' if r.get("old") else "",
        E(r["country"].replace(" ", "%20")), E(r["country"]), PORTAL, E(r["iso"]), E(r["country"]))


def build_calculated():
    rows = [r for i in calc["indicators"] for r in i["rows"]]
    st = lambda *k: sum(1 for r in rows if (r.get("v") or {}).get("st") in k)
    # how many of these rows are among the values the map shows (data/sdg_values.json)
    shown = J("sdg_values.json")["values"]
    alias = {"Democratic Republic of the Congo": "DR Congo", "Republic of Moldova": "Moldova"}

    def on_map(items, calculated):
        left = {}
        for v in shown:
            if (v["how"] == "calculated") == calculated:
                left[(v["country"], v["sdg"])] = left.get((v["country"], v["sdg"]), 0) + 1
        n = 0
        for country, code in items:
            k = (alias.get(country, country), code)
            if left.get(k):
                left[k] -= 1
                n += 1
        return n
    calc_on = on_map([(r["country"], i["code"]) for i in calc["indicators"] for r in i["rows"]], True)
    rep_on = on_map([(r["country"], r["sdg"]) for r in reports], False)
    n_old = sum(1 for r in rows if r.get("old"))
    secs = []
    for i in sorted(calc["indicators"], key=lambda i: order(i["code"])):
        g = goal(i["code"])
        secs.append("""<section class="ind" id="i-%s" style="--gc:%s">
  <p class="code">SDG %s%s · %s</p><h2>%s</h2>
  <div class="frac"><div><small>Numerator</small>%s</div><div><small>Denominator</small>%s</div></div>
  <div class="fl"><i class="pill">Official</i><span>%s. <a href="https://unstats.un.org/sdgs/metadata/?Text=&Goal=%d&Target=%s" target="_blank" rel="noopener">UN metadata ↗</a></span></div>
  %s
</section>
%s""" % (E(i["code"]), gcol(i["code"]), E(i["code"]), " · ◆ EGRISS priority" if i["priority"] else " · supplementary",
         plural(len(i["rows"]), "survey", "surveys"), E(i["name"]), E(i["numerator"]), E(i["denominator"]), E(i["official"]), g,
         ".".join(i["code"].split(".")[:2]),
         '<div class="fl"><i class="pill flag">Check</i><span>%s</span></div>' % E(i["check"]) if i["check"] else "",
         "\n".join(calc_row(r, i["code"]) for r in i["rows"])))
    by = {}
    for r in reports:
        by.setdefault(r["country"], []).append(r)
    reps = []
    for c in sorted(by):
        cards = []
        for r in sorted(by[c], key=lambda r: order(r["sdg"])):
            name = IND[r["sdg"]]["name"] if r["sdg"] in IND else RNAME.get(r["sdg"], "Indicator " + r["sdg"])
            pg = r.get("page")
            cards.append("""<div class="rep" style="--gc:%s"><div class="top"><span><b>%s · %s</b><small>%s</small></span><b class="v">%s</b></div>
  %s%s
  <p class="rsrc">%s%s%s%s</p></div>""" % (
                gcol(r["sdg"]), E(r["sdg"]), E(name), E(r["population"]), E(r["value"]),
                '<div class="fl"><i class="pill flag">Check</i><span>The report page says something different: %s</span></div>' % E(r["check"]) if r.get("check") else "",
                '<figure><a href="%s"><img loading="lazy" src="%s" width="%s" height="%s" alt="Report page showing the value%s"></a></figure>' % (
                    E(r["image"]), E(r["image"]), r["w"], r["h"], ", page %s" % E(pg) if pg else "") if r.get("image") else "",
                E(r.get("title") or r["source"]), " · " + E(r["publisher"]) if r.get("publisher") else "", " · page %s" % E(pg) if pg else "",
                ' · <a href="%s" target="_blank" rel="noopener">Open the report ↗</a>' % E(r["url"]) if r.get("url") else ""))
        reps.append('<section class="ctry" id="rep-%s"><h2>%s</h2><p class="note">%s from published reports</p>%s</section>' % (
            E(by[c][0]["iso"]), E(c), plural(len(by[c]), "value", "values"), "\n".join(cards)))
    DS = J("sdg_datasets.json")["datasets"]
    ids = {r["id"] for r in rows}
    ds_table = '<div class="tw"><table class="snt"><tr><th>Country</th><th>Survey</th><th>Year</th><th>Indicators</th><th>Where to get it</th></tr>%s</table></div>' % "".join(
        "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
            E(d["country"]), E(d["survey"]), E(d["year"]),
            ", ".join('<a href="#%s-%s" style="color:var(--accent)">%s</a>' % (E(d["iso"]), E(c), E(c)) if "%s-%s" % (d["iso"], c) in ids else E(c) for c in d["indicators"]),
            '%s · <a href="%s" target="_blank" rel="noopener" style="color:var(--accent)">Request or download ↗</a><br><span class="mono">%s</span>' % (E(d["holder"]), E(d["url"]), E(d["access"])) if d["holder"]
            else '<i class="pill tbc">To confirm</i> Holder and link still to add') for d in sorted(DS, key=lambda d: d["country"]))
    body = hero("How each value was calculated",
                "<b>%d values</b> were calculated from survey files. Each one was calculated again from the file as a check, and the result is shown beside it. "
                "<b>%d values</b> were read from published reports, and each is shown with the page it came from." % (len(rows), len(reports)),
                [("#indicators", "Calculated from survey files →"), ("#reports", "Read from reports →"), ("index.html", "SDG workstream home →")])
    body += "\n  " + kpis([(str(len(rows)), "values calculated from survey files"), (str(st("ok")), "gave the published value when recalculated"),
                           (str(len(reports)), "values read from published reports"), (str(len(calc["indicators"])), "indicators with a calculation")])
    body += """
  <h2 id="indicators">Calculated from survey files</h2>
  <p class="note">%d indicators · select one</p>
  <div class="jump">%s</div>
  <p class="plain" style="margin-top:14px">For each survey: the question that was asked, which answers were counted, among whom, how the groups were told apart, the weight, and the file. Only percentages and record counts leave the licensed files.</p>
  <p class="plain">%s</p>
%s

  <h2 id="script">The script for the Forced Displacement Survey files</h2>
  <p class="note">South Sudan 2023 · Pakistan 2024 · Zambia 2025</p>
  <p class="plain">This is the script that was run on the three Forced Displacement Survey files. It reads the licensed files from a local folder and writes percentages only. <a href="tools/fds_values.py">Open the file</a>.</p>
  <details><summary>Show the script</summary><pre class="syn">%s</pre></details>

  <h2 id="datasets">The survey datasets behind the calculated values</h2>
  <p class="note">%d datasets · where to get each</p>
  <p class="plain">These are the survey files the values above were calculated from. This site holds none of them: each is requested from its holder.</p>
  %s

  <h2 id="reports">Read from published reports</h2>
  <p class="note">%d values · %d countries</p>
  <p class="plain">These values were read from the published report, not calculated from a survey file. The page image is the one the value was read from. %d of the %d are on the map; the others are still being matched with it.</p>
  <div class="jump">%s</div>
%s
""" % (len(calc["indicators"]),
       "".join('<a href="#i-%s">%s%s · %s</a>' % (E(i["code"]), E(i["code"]), " ◆" if i["priority"] else "", E(i["name"])) for i in sorted(calc["indicators"], key=lambda i: order(i["code"]))),
       "%d of the %d values are on the map. %d are from surveys before 2018, outside the map's time scope, and %d are new and not on the map yet." % (calc_on, len(rows), n_old, st("new")),
       "\n".join(secs), E(script), len(DS), ds_table, len(reports), len(by), rep_on, len(reports),
       "".join('<a href="#rep-%s">%s · %d</a>' % (E(by[c][0]["iso"]), E(c), len(by[c])) for c in sorted(by)), "\n".join(reps))
    open(P("calculated.html"), "w", encoding="utf-8").write(page(
        "How each value was calculated",
        "How each SDG value for refugees, IDPs and stateless people was calculated from a survey file, the check of each one, and the values read from published reports.", body))
    return len(rows), len(reports)


# ------------------------------------------------------------------ below-country.html
MAPJS = r"""const BELOW=__DATA__;
document.querySelectorAll('.mapbox').forEach(box=>{
  const D=BELOW[box.dataset.iso], M=D.map, codes=Object.keys(D.ind); let ind=codes[0], g=0;
  const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const rev={}; Object.entries(D.alias).forEach(([a,b])=>{rev[a]=b;rev[b]=a});
  function draw(){
    const A=D.ind[ind].areas, C=D.ind[ind].camps, G=D.g[g];
    const val=n=>A[n+'|'+G]||A[(rev[n]||n)+'|'+G];
    box.querySelector('.mi').innerHTML=codes.map(c=>`<button type="button" data-i="${c}" aria-pressed="${c===ind}">${c} · ${esc(D.ind[c].n)}</button>`).join(' ');
    box.querySelector('.mg').innerHTML=D.g.map((x,i)=>`<button type="button" data-g="${i}" aria-pressed="${i===g}">${esc(x)}</button>`).join(' ');
    const camps=g===0?(M.camps||[]).filter(c=>C[c.k]):[];
    box.querySelector('.mapsvg').innerHTML=`<svg viewBox="0 0 ${M.w} ${M.h}" role="img" aria-label="${esc(D.ind[ind].n)}, ${esc(G)}, by ${esc(D.unit)}. The same values are in the table below.">`
      +M.areas.map(a=>{const v=val(a.n); return v?`<path d="${a.d}" style="fill:color-mix(in srgb,var(--accent) ${Math.round(12+v[0]*.88)}%,var(--panel))"><title>${esc(a.n)}: ${v[0]}% (n=${v[1]})</title></path>`:`<path class="none" d="${a.d}"><title>${esc(a.n)}: not sampled</title></path>`}).join('')
      +camps.map(c=>`<circle cx="${c.x}" cy="${c.y}" r="4"><title>${esc(c.n)}: ${C[c.k][0]}% (n=${C[c.k][1]})</title></circle>`).join('')
      +M.areas.map(a=>{const v=val(a.n); return v?`<text x="${a.cx}" y="${a.cy}">${Math.round(v[0])}%</text>`:''}).join('')+'</svg>';
    box.querySelector('.lo').textContent='0%'; box.querySelector('.hi').textContent='100%';
    box.querySelector('.cl').textContent=camps.length?'○ camp or settlement: point at it for its value':'';
  }
  box.addEventListener('click',e=>{const b=e.target.closest('button'); if(!b) return; if(b.dataset.i) ind=b.dataset.i; if(b.dataset.g) g=+b.dataset.g; draw()});
  const h=location.hash.slice(1).split('-'); if(h[0]===box.dataset.iso&&D.ind[h[1]]) ind=h[1];
  draw();
});
"""
SMALL = 50
iname = lambda code: IND[code]["name"] if code in IND else code


def cell(c, rnd=False):
    if not c:
        return '<td><span class="n">not sampled</span></td>'
    return '<td><span class="v">%s%%</span> <span class="n">n=%s</span>%s</td>' % (
        round(c[0]) if rnd else c[0], num(c[1]), '<span class="sm">small</span>' if c[1] < SMALL else "")


def build_below():
    S, V, T, R, names = below["surveys"], below["values"], below["tables"], below["report_tables"], below["names"]
    secs, jump, n_tables, mapdata = [], [], 0, {}
    for iso in sorted(set(V) | set(T) | set(R), key=lambda k: names[k]):
        parts = []
        if iso in V:
            m = S[iso]
            gs = m["g"]
            parts.append('<p class="plain">%s. Values by %s, weighted with <span class="var">%s</span> (%s).</p>' % (E(m["survey"]), E(m["unit"]), E(m["w"]), E(m["wl"])))
            parts.append("""<div class="mapbox" data-iso="%s"><div class="ctl"><span>Indicator</span><span class="mi"></span></div><div class="ctl"><span>Group</span><span class="mg"></span></div>
  <div class="mapsvg"></div><div class="lg"><span class="lo"></span><i></i><span class="hi"></span><u></u><span>not sampled</span><span class="cl"></span></div></div>""" % E(iso))
            mapdata[iso] = {"map": below["maps"][iso], "g": gs, "alias": m.get("alias") or {}, "unit": m["unit"],
                            "ind": {c: {"n": iname(c), "areas": V[iso][c]["areas"], "camps": V[iso][c].get("camps") or {}} for c in V[iso]}}
            for code in sorted(V[iso], key=order):
                x = V[iso][code]
                areas = sorted({k.split("|")[0] for k in x["areas"]})
                rows = "".join("<tr><td>%s</td>%s</tr>" % (E(a), "".join(cell(x["areas"].get("%s|%s" % (a, g))) for g in gs)) for a in areas)
                nat = '<tr class="nat"><td><b>National, recalculated</b></td>%s</tr>' % "".join(
                    '<td><span class="v">%s%%</span></td>' % x["nat"][g][0] if g in x["nat"] else "<td></td>" for g in gs)
                camps = sorted((x.get("camps") or {}).items(), key=lambda kv: -kv[1][0])
                cn = {c["k"]: c["n"] for c in below["maps"][iso].get("camps") or []}
                ct = ('<h3 style="margin-top:14px">Refugees by camp or settlement</h3><div class="tw"><table class="snt"><tr><th>Camp</th><th>Refugees</th></tr>%s</table></div>' %
                      "".join("<tr><td>%s</td>%s</tr>" % (E(cn.get(k, k)), cell(c)) for k, c in camps)) if camps else ""
                parts.append('<div class="blk" id="%s-%s" style="border-top:3px solid %s"><h3>%s · %s</h3><div class="tw"><table class="snt"><tr><th>%s</th>%s</tr>%s%s</table></div>%s<p class="rsrc"><a href="calculated.html#%s-%s">How it was calculated</a></p></div>' % (
                    E(iso), E(code), gcol(code), E(code), E(iname(code)), E(m["unit"]), "".join("<th>%s</th>" % E(g) for g in gs), rows, nat, ct, E(iso), E(code)))
                n_tables += 1
        if iso in T:
            t = T[iso]
            parts.append('<p class="plain">Calculated by %s with the same definition as the national value. No boundaries for these areas yet, so there is no map.</p>' % E(t["unit"]))
            for code in sorted(t["ind"], key=order):
                x = t["ind"][code]
                areas = list(dict.fromkeys(k.split("|")[0] for k in x))
                gs = list(dict.fromkeys(k.split("|")[1] for k in x if "|" in k)) or [""]
                key = lambda a, g: "%s|%s" % (a, g) if g else a
                parts.append('<div class="blk" id="%s-%s" style="border-top:3px solid %s"><h3>%s · %s</h3><div class="tw"><table class="snt"><tr><th>%s</th>%s</tr>%s</table></div></div>' % (
                    E(iso), E(code), gcol(code), E(code), E(iname(code)), E(t["unit"]), "".join("<th>%s</th>" % E(g or "Value") for g in gs),
                    "".join("<tr><td>%s</td>%s</tr>" % (E(t["names"].get(a, a)), "".join(cell(x.get(key(a, g)), True) for g in gs)) for a in areas)))
                n_tables += 1
        if iso in R:
            r = R[iso]
            parts.append('<p class="plain">%s. Published tables by %s: the variables behind them are not in our files.</p>' % (E(r["src"]), E(r["unit"])))
            for k, x in r["ind"].items():
                parts.append("""<div class="blk" id="%s-%s"><h3>%s</h3>
  <div class="frac"><div><small>Numerator</small>%s</div><div><small>Denominator</small>%s</div></div>
  <div class="tw"><table class="snt"><tr><th>%s</th><th>Value</th><th>Estimated %s</th></tr>%s<tr class="nat"><td><b>All seven states</b></td><td><span class="v">%s%%</span></td><td></td></tr></table></div>
  <p class="rsrc">%s</p></div>""" % (E(iso), E(k), E(x["n"]), E(x["num"]), E(x["den"]), E(r["unit"]), E(x["nl"]),
                                    "".join('<tr><td>%s</td><td><span class="v">%s%%</span></td><td><span class="n">%s</span>%s</td></tr>' % (
                                        E(s), v[0], num(v[1]), '<span class="sm">small</span>' if v[1] < 500 else "") for s, v in x["vals"].items()),
                                    x["all"], E(x["tbl"])))
                n_tables += 1
        jump.append('<a href="#%s">%s</a>' % (E(iso), E(names[iso])))
        secs.append('<section class="ctry" id="%s"><h2>%s</h2>%s<p class="rsrc"><a href="sdg-map.html#country=%s">%s on the map</a> · <a href="%s#sdg/%s">%s in the EGRISS portal ↗</a></p></section>' % (
            E(iso), E(names[iso]), "\n".join(parts), E(names[iso].replace(" ", "%20")), E(names[iso]), PORTAL, E(iso), E(names[iso])))
    lv = below["levels"]
    levels = '<div class="tw"><table class="snt"><tr><th>Country</th><th>Survey</th><th>Level</th><th>Groups</th><th>Status</th><th>Note</th></tr>%s</table></div>' % "".join(
        "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
            E(x["country"]), E(x["survey"]), E(x["level"]), E(x["groups"]),
            {"calc": '<i class="pill ok">Calculated</i>', "can": '<i class="pill tbc">Possible</i>'}.get(x["status"], '<i class="pill">%s</i>' % E(x["status"])), E(x["note"])) for x in lv)
    nc = len(secs)
    body = hero("Values below country level",
                "For <b>%d countries</b> a survey or a published report gives SDG values for refugees or IDPs by state, province or district. Three of them can be seen on a map." % nc,
                [("#countries", "See the countries →"), ("calculated.html", "How each value was calculated →"), ("index.html", "SDG workstream home →")])
    body += "\n  " + kpis([(str(nc), "countries with values below country level"), (str(n_tables), "tables by area"), (str(len(V)), "countries with a map")])
    body += """
  <h2 id="countries">Countries</h2>
  <p class="note">%d countries · select one</p>
  <div class="jump">%s</div>
  <p class="plain" style="margin-top:14px">n is the number of records behind a value. Values from fewer than %d records are marked <span class="sm">small</span> and should be read with care.</p>
%s

  <h2 id="levels">What each survey can support</h2>
  <p class="note">%d surveys looked at</p>
  %s
""" % (nc, "".join(jump), SMALL, "\n".join(secs), len(lv), levels)
    body += "<script>\n" + MAPJS.replace("__DATA__", json.dumps(mapdata, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")) + "</script>\n"
    open(P("below-country.html"), "w", encoding="utf-8").write(page(
        "Values below country level",
        "SDG values for refugees and IDPs by state, province or district, from survey files and published reports.", body))
    return nc, n_tables


a = build_calculated()
b = build_below()
print("wrote calculated.html: %d calculated, %d from reports" % a)
print("wrote below-country.html: %d countries, %d tables" % b)
