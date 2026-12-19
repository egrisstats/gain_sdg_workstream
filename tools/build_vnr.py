#!/usr/bin/env python3
"""Builds vnr.html: the countries presenting a Voluntary National Review, what this
site holds for each, and the mock-ups of how the figures could appear in a review.

Reads data/vnr_2027.json (the list and the mock-ups) and data/sdg_values.json (the values).
The page head and the brand bar are taken from index.html so the two stay alike.

  python3 tools/build_vnr.py
"""
import sys
sys.exit("Retired on 19 Dec 2026: vnr.html now forward to index.html, the single SDG page. "
         "Its data is built by tools/build_site.py.")
import html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
E = html.escape

vnr = json.load(open(P("data", "vnr_2027.json"), encoding="utf-8"))
values = json.load(open(P("data", "sdg_values.json"), encoding="utf-8"))["values"]
home = open(P("index.html"), encoding="utf-8").read()

style = re.search(r"<style>.*?</style>", home, re.S).group(0)
fonts = "".join(re.findall(r'<link[^>]+fonts[^>]*>', home))
brand = re.search(r'<div class="brandbar">.*?</div>\s*(?=<section)', home, re.S).group(0)

per = {}
for r in values:
    per.setdefault(r["country"], []).append(r)
year = vnr["year"]
names = sorted(vnr["countries"].values())
have = [n for n in names if n in per]
rest = [n for n in names if n not in per]
mock_by = {m["country"]: m for m in vnr["mockups"]}


def plural(n, one, many):
    return "%d %s" % (n, one if n == 1 else many)


rows = []
for n in have:
    rs = per[n]
    inds = sorted({r["sdg"] for r in rs}, key=lambda c: [int(x) if x.isdigit() else 99 for x in c.split(".")])
    pops = sorted({r["population"] for r in rs if r["population"]})
    m = mock_by.get(n)
    rows.append(
        '<div class="vrow"><div><b>%s</b><small>%s · indicators %s</small><small>%s</small></div>'
        '<div class="vact"><a href="sdg-map.html#country=%s">Values on the map</a>%s</div></div>' % (
            E(n), plural(len(rs), "value", "values"), E(", ".join(inds)), E("; ".join(pops)),
            E(n.replace(" ", "%20")), '<a href="%s">Mock-up</a>' % E(m["path"]) if m else ""))

cards = []
for m in vnr["mockups"]:
    presenting = m["country"] in names
    cards.append('<a class="mcard" href="%s"><span class="tag">%s</span><b>%s</b><small>%s</small></a>' % (
        E(m["path"]), "Presents in %d" % year if presenting else "National SDG reporting", E(m["country"]), E(m["about"])))
c = vnr["chapter"]
cards.append('<a class="mcard" href="%s"><span class="tag">Any country</span><b>%s</b><small>A chapter on displaced and stateless people that could stand on its own in a review</small></a>' % (
    E(c["path"]), E(c["about"])))

page = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Voluntary National Reviews %(year)d · EGRISS SDG workstream</title>
<meta name="description" content="The countries presenting a Voluntary National Review in %(year)d, the SDG values for displaced and stateless people this site holds for them, and mock-ups of how those figures could appear in a review.">
%(fonts)s
%(style)s
<style>
.vrow{display:flex;justify-content:space-between;gap:16px;align-items:center;padding:14px 16px;border:1px solid var(--line);border-radius:12px;background:var(--panel);margin:8px 0}
.vrow b{font-size:1.02rem}.vrow small{display:block;color:var(--soft);font-size:12.5px;margin-top:2px}
.vact{display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end}
.vact a{font-size:13px;font-weight:600;color:var(--accent);text-decoration:none;border:1px solid var(--line);border-radius:999px;padding:7px 13px;white-space:nowrap}
.vact a:hover,.mcard:hover{border-color:var(--accent)}
.mgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px;margin:14px 0}
.mcard{display:block;text-decoration:none;color:var(--ink);border:1px solid var(--line);border-radius:14px;padding:16px;background:var(--panel);box-shadow:var(--shadow)}
.mcard b{display:block;font-size:1.05rem;margin:6px 0 4px}.mcard small{color:var(--soft);font-size:12.5px;line-height:1.45;display:block}
.tag{font-family:"IBM Plex Mono",monospace;font-size:10.5px;letter-spacing:.12em;text-transform:uppercase;color:var(--gold);font-weight:600}
.plain{color:var(--soft);font-size:14px;line-height:1.7}
.warn{border-left:3px solid var(--gold);padding:8px 14px;color:var(--soft);font-size:13.5px;margin:10px 0 0}
@media(max-width:640px){.vrow{flex-direction:column;align-items:flex-start}.vact{justify-content:flex-start}.kpis{grid-template-columns:repeat(2,1fr)}}
</style></head>
<body><div class="wrap">
  %(brand)s
  <section class="hero"><div class="hero-in">
    <p class="eyebrow">EGRISS · SDG workstream</p>
    <h1>Voluntary National Reviews %(year)d</h1>
    <p class="lede">%(n)d countries present their review of progress on the SDGs at the %(forum)s. For <b>%(nh)d of them</b> this site holds SDG values for refugees, IDPs or stateless people that can feed the review.</p>
    <a class="cta" href="#mockups">See the mock-ups →</a>
    <a class="cta ghost" href="index.html">SDG workstream home →</a>
  </div></section>

  <div class="kpis" style="grid-template-columns:repeat(3,1fr)">
    <div class="kpi"><b>%(n)d</b><span>countries presenting in %(year)d</span></div>
    <div class="kpi"><b>%(nh)d</b><span>with SDG values on this site</span></div>
    <div class="kpi"><b>%(nm)d</b><span>mock-ups of review pages</span></div>
  </div>

  <h2 id="mockups">How the figures could appear in a review</h2>
  <p class="note">Each mock-up follows the layout of that country's own last review</p>
  <div class="mgrid">%(cards)s</div>
  <p class="warn">These are mock-ups by the EGRISS Secretariat with provisional figures. They are not government documents.</p>

  <h2>Presenting in %(year)d, with values here</h2>
  <p class="note">%(nh)d of %(n)d countries</p>
  %(rows)s

  <h2>Presenting in %(year)d, no values here yet</h2>
  <p class="plain">%(rest)s.</p>

  <p class="plain" style="margin-top:28px">List of presenting countries from <a href="%(source)s" style="color:var(--accent)">hlpf.un.org</a>, read %(read)s.</p>
</div></body></html>
""" % dict(year=year, fonts=fonts, style=style, brand=brand, n=len(names), nh=len(have), nm=len(vnr["mockups"]) + 1,
           forum=E(vnr["forum"]), cards="".join(cards), rows="\n  ".join(rows), rest=E(", ".join(rest)),
           source=E(vnr["source"]), read=E(vnr["read"]))

open(P("vnr.html"), "w", encoding="utf-8").write(page)
print("wrote vnr.html: %d presenting, %d with values, %d mock-ups" % (len(names), len(have), len(vnr["mockups"]) + 1))
