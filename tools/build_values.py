#!/usr/bin/env python3
"""One source for the SDG values on this site.

data/sdg_values.json is the file to edit: one row per value.
This script turns it into what the pages use:

  data/sdg_values.js   kept for other sites that load it
  site/sdg.json        rebuilt by tools/build_site.py, which this script runs last
  index.html counts every figure itself from site/sdg.json

  python3 tools/build_values.py          rebuild
  python3 tools/build_values.py --check  change nothing; exit 1 if the pages
                                         are out of step with the file

It also prints where the two download files (gain_sdg_values_calculated.csv,
gain_sdg_values_promoted.csv) differ from what the pages show.
"""
import csv, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
CHECK = "--check" in sys.argv

src = json.load(open(P("data", "sdg_values.json"), encoding="utf-8"))
rows = src["values"]
prio = src["priority_indicators"]

# ---- the file itself ----
problems = []
seen = set()
for r in rows:
    k = (r["country"], r["sdg"], r["how"], r["layer"])
    if k in seen:
        problems.append("listed twice: %s %s (%s, %s)" % k)
    seen.add(k)
    if r["how"] not in ("calculated", "extracted"):
        problems.append("how must be calculated or extracted: %s %s" % (r["country"], r["sdg"]))
    if r["layer"] not in ("displaced", "stateless"):
        problems.append("layer must be displaced or stateless: %s %s" % (r["country"], r["sdg"]))
    if not r["value"]:
        problems.append("no value: %s %s" % (r["country"], r["sdg"]))
if problems:
    print("data/sdg_values.json has problems:")
    for p in problems:
        print("  -", p)
    sys.exit(1)

n_calc = sum(r["how"] == "calculated" for r in rows)
n_ext = sum(r["how"] == "extracted" for r in rows)
figures = {
    "total": len(rows),
    "countries": len({r["country"] for r in rows}),
    "calculated": n_calc,
    "extracted": n_ext,
    "stateless": sum("tateless" in r["population"] for r in rows),
    "priority_values": sum(r["sdg"] in prio for r in rows),
    "priority_have": len({r["sdg"] for r in rows} & set(prio)),
    "priority_all": len(prio),
}
widths = {"calculated": round(100 * n_calc / len(rows)), "extracted": round(100 * n_ext / len(rows))}

stale = []


def put(path, text):
    old = open(path, encoding="utf-8").read() if os.path.exists(path) else None
    if old == text:
        return
    if CHECK:
        stale.append(os.path.relpath(path, ROOT))
    else:
        open(path, "w", encoding="utf-8").write(text)
        print("wrote", os.path.relpath(path, ROOT))


# ---- data/sdg_values.js ----
js = ("// Built from data/sdg_values.json by tools/build_values.py. Do not edit.\n"
      "window.SDG_VALUES=" + json.dumps({"values": rows, "figures": figures}, ensure_ascii=False, separators=(",", ":")) + ";\n")
put(P("data", "sdg_values.js"), js)

# ---- counts printed on the pages ----
# Every element marked data-v="<figure>" is rewritten. index.html must carry all of them.
for page, required in ():  # index.html now counts from site/sdg.json; nothing to rewrite
    html = open(P(page), encoding="utf-8").read()
    new = html
    for key, val in figures.items():
        pat = re.compile(r'(<(\w+)[^>]*\bdata-v="%s"[^>]*>)[^<]*' % key)
        if required and not pat.search(new):
            problems.append('%s has no element marked data-v="%s"' % (page, key))
        new = pat.sub(lambda m: m.group(1) + str(val), new)
    for key, w in widths.items():
        new = re.sub(r'(data-w="%s" style="width:)\d+%%' % key, lambda m: m.group(1) + "%d%%" % w, new)
    put(P(page), new)

# ---- the download files against the pages ----
def table(name):
    return list(csv.DictReader(open(P("data", name), encoding="utf-8-sig")))


calc = table("gain_sdg_values_calculated.csv")
prom = table("gain_sdg_values_promoted.csv")
calc_set = {(r["country"], r["sdg"], r["refugee_value"]) for r in calc}
prom_set = {(r["country"], r["sdg"], r["value"]) for r in prom}
on_page = {(r["country"], r["sdg"], r["value"]) for r in rows}
notes = []
for r in rows:
    k = (r["country"], r["sdg"], r["value"])
    home = calc_set if r["how"] == "calculated" else prom_set
    if k not in home:
        notes.append("on the pages, not in the %s file: %s %s %s" % (
            "calculated" if r["how"] == "calculated" else "extracted", *k))
for r in calc:
    k = (r["country"], r["sdg"], r["refugee_value"])
    if k not in on_page:
        notes.append("in the calculated file, not on the pages: %s %s %s (%s)" % (*k, r["source"]))
for r in prom:
    k = (r["country"], r["sdg"], r["value"])
    if k not in on_page:
        notes.append("in the extracted file, not on the pages: %s %s %s (%s)" % (*k, r["population"]))

print("figures:", json.dumps(figures))
print("download files: %d calculated rows, %d extracted rows; pages: %d values" % (len(calc), len(prom), len(rows)))
if notes:
    print("differences between the download files and the pages (%d):" % len(notes))
    for n in notes:
        print("  -", n)
if problems:
    for p in problems:
        print("PROBLEM:", p)
    sys.exit(1)
if stale:
    print("OUT OF STEP with data/sdg_values.json:", ", ".join(stale), "- run tools/build_values.py")
    sys.exit(1)

if not CHECK:
    import subprocess
    subprocess.run([sys.executable, P("tools", "build_site.py")], check=True)
