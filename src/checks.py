"""Independent checks. Usage: python checks.py seeds|compliance|review <dois.txt>|labels <labels.csv>"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config, util, labeling
from whitelist import load, load_manual, build_index, norm
from util import ndoi, read_csv

def results(path="output/results.csv"): return read_csv(path)

def seeds():
    got = {r["doi"] for r in results()}
    for s in util.load_json("data/seeds.json"):
        print(s["doi"], "RETRIEVED" if s["doi"] in got else "MISSED", "|", s["journal"])

def compliance():
    idx = build_index(load(config.MJL_CSV)); rs = results()
    man = build_index(load_manual(config.MANUAL_CSV))
    bad = [r["doi"] for r in rs if norm(r["issn"]) not in idx and norm(r["issn"]) not in man]
    ovr = [r["doi"] for r in rs if norm(r["issn"]) not in idx and norm(r["issn"]) in man]
    print(f"{len(rs)-len(bad)-len(ovr)}/{len(rs)} output ISSNs found in MJL file")
    print(f"{len(ovr)} from MANUAL_OVERRIDE journals (not verified as WoS): {ovr}"); print("violations:", bad)

def review(path):
    """path: text file of reference-list DOIs (2024+, WoS journals) from independent reviews"""
    got = {r["doi"] for r in results()}
    refs = [ndoi(l) for l in open(path) if l.strip()]
    hit = [d for d in refs if d in got]
    print(f"recall {len(hit)}/{len(refs)} = {len(hit)/max(1,len(refs)):.1%}"); print("missed:", [d for d in refs if d not in got])

def kappa(a, b):
    n = len(a); cats = set(a) | set(b)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in cats)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0

def labels(path):
    """CSV with doi and per-domain 0/1 columns education,processing,learning,linguistics (human labels)."""
    rs = results(); labeling.annotate(rs)
    mine = {r["doi"]: set(r["domains"].split("|")) for r in rs}
    H = read_csv(path)
    for d in ["education", "processing", "learning", "linguistics"]:
        a = [int(h[d]) for h in H if ndoi(h["doi"]) in mine]
        b = [int(d in mine[ndoi(h["doi"])]) for h in H if ndoi(h["doi"]) in mine]
        print(d, "n=", len(a), "kappa=", round(kappa(a, b), 3))

def scope(path):
    """Score the rule-based scope tier against YOUR blind labels.
    path: label_sample.csv after you filled 'my_scope(core/adjacent/out)'. Needs output/results_labeled.csv."""
    pred = {ndoi(r["doi"]): r["scope"] for r in read_csv("output/results_labeled.csv")}
    H = [r for r in read_csv(path) if r.get("my_scope(core/adjacent/out)", "").strip()]
    a = [r["my_scope(core/adjacent/out)"].strip().lower() for r in H]; b = [pred.get(ndoi(r["doi"]), "?") for r in H]
    print("labelled:", len(H), "| agreement:", f"{sum(x == y for x, y in zip(a, b)) / max(1, len(H)):.1%}", "| kappa:", round(kappa(a, b), 3))
    for s in ("core", "adjacent", "out"):
        tp = sum(1 for x, y in zip(a, b) if x == s and y == s); pp = sum(1 for y in b if y == s); ap = sum(1 for x in a if x == s)
        print(f"  {s:9s} precision {tp}/{pp} = {tp / max(1, pp):.0%}   recall {tp}/{ap} = {tp / max(1, ap):.0%}")
    print("  (target: core precision >= 90%; also check core recall - papers you call core that the rules pushed to adjacent/out)")

if __name__ == "__main__":
    {"seeds": seeds, "compliance": compliance, "review": lambda: review(sys.argv[2]), "labels": lambda: labels(sys.argv[2]), "scope": lambda: scope(sys.argv[2])}[sys.argv[1]]()
