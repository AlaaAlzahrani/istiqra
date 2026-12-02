"""Analysis of the map/corpus -> output/analysis.md + output/cluster_table.csv.   Usage: python run.py --analyze
Needs scikit-learn + numpy. No internet needed."""
import os, sys, csv, json, random, itertools, collections as C
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import labeling, corpus

def md_table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(x) for x in r) + " |" for r in rows])

def pct(a, b): return "%d%%" % round(100.0 * a / b) if b else "-"

def main(path="output/results.csv", out_md="output/analysis.md", seeds_path="data/seeds.json"):
    C_ = corpus.load(path); rows, XY, cl, labels, how, Z = C_.rows, C_.XY, C_.cl, C_.labels, C_.how, C_.Z
    n, k = len(rows), len(labels)
    for i, r in enumerate(rows): r["c"] = int(cl[i])
    yrs = sorted({r["year"] for r in rows if (r.get("year") or "").isdigit()})
    last = max((r.get("pub_date") or "") for r in rows)
    core = [r for r in rows if r["scope"] == "core"]
    L = ["# Arabic language research: map analysis", "",
         "%d papers, %d topic clusters (layout: %s). Latest publication date in the data: %s (the last year is partial)." % (n, k, how, last), ""]
    L += ["## 0. Research areas (rule-based, unvalidated)", "", md_table(["area", "papers (core+adjacent)", "share", "core", "adjacent", "example titles"],
        [[ar, len(g), pct(len(g), sum(1 for r in rows if r["scope"] != "out")), sum(1 for r in g if r["scope"] == "core"), sum(1 for r in g if r["scope"] == "adjacent"), "; ".join(x["title"][:60] for x in g[:2])]
         for ar, g in sorted(((ar, [r for r in rows if r["scope"] != "out" and r["area"] == ar]) for ar in {r["area"] for r in rows}), key=lambda z: -len(z[1])) if g]), ""]
    # ---- A. overview
    L += ["## 1. Corpus", "", md_table(["scope", "papers", "share"], [[s, sum(1 for r in rows if r["scope"] == s), pct(sum(1 for r in rows if r["scope"] == s), n)] for s in ("core", "adjacent", "out")]), ""]
    L += [md_table(["year", "all", "core"], [[y, sum(1 for r in rows if r["year"] == y), sum(1 for r in core if r["year"] == y)] for y in yrs]), ""]
    dom = C.Counter(d for r in core for d in r["domain_list"]); L += ["Core papers by domain (a paper can have several): " + ", ".join("%s %d" % kv for kv in dom.most_common()) + ". Unlabeled core: %d." % sum(1 for r in core if not r["domain_list"]), ""]
    L += ["### Top journals (core papers)", "", md_table(["journal", "papers"], C.Counter(r["journal"] for r in core).most_common(15)), ""]
    # ---- B. clusters
    tab = []
    for c in range(k):
        m = [r for r in rows if r["c"] == c]
        if not m: continue
        yc = C.Counter(r["year"] for r in m); nc = sum(1 for r in m if r["scope"] == "core")
        first, lasty = (yrs[0], yrs[-1]) if yrs else ("", "")
        growth = (yc.get(lasty, 0) + 1.0) / (yc.get(first, 0) + 1.0)
        meth = C.Counter(x for r in m for x in r["methods"]).most_common(1); pop = C.Counter(x for r in m for x in r["populations"]).most_common(1)
        tab.append({"cluster": c, "label": labels[c], "papers": len(m), "core_share": round(nc / float(len(m)), 2),
                    **{("n_" + y): yc.get(y, 0) for y in yrs}, "growth_last_vs_first": round(growth, 2),
                    "top_journals": "; ".join("%s (%d)" % kv for kv in C.Counter(r["journal"] for r in m).most_common(3)),
                    "top_method": meth[0][0] if meth else "", "top_population": pop[0][0] if pop else ""})
    os.makedirs(os.path.dirname(out_md) or ".", exist_ok=True)
    with open(os.path.join(os.path.dirname(out_md) or ".", "cluster_table.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(tab[0].keys())); w.writeheader(); w.writerows(tab)
    L += ["## 2. Topic clusters", "", "Labels are the terms most specific to each cluster. growth = papers in %s / papers in %s (+1 smoothing). Clusters that are mostly out-of-scope (low core share) are not research areas of Arabic language science." % (yrs[-1] if yrs else "?", yrs[0] if yrs else "?"), "",
          md_table(["#", "cluster", "papers", "core", "growth", "main journals", "main method", "main population"],
                   [[t["cluster"], t["label"], t["papers"], "%d%%" % round(100 * t["core_share"]), t["growth_last_vs_first"], t["top_journals"], t["top_method"], t["top_population"]] for t in sorted(tab, key=lambda t: -t["papers"])]), ""]
    emerg = sorted([t for t in tab if t["papers"] >= 30 and t["core_share"] >= 0.5], key=lambda t: -t["growth_last_vs_first"])[:3]
    L += ["### Fastest-growing core-heavy clusters", "", ", ".join("**%s** (growth %.2f)" % (t["label"], t["growth_last_vs_first"]) for t in emerg) or "none with >=30 papers and >=50% core", ""]
    # ---- C. domain x method, method/population by year (core)
    meths = [m for m in labeling.METHODS]; doms = list(labeling.DOMAINS)
    L += ["## 3. What is studied and how (core papers)", "", "### Domain x method (counts)", "",
          md_table(["domain"] + meths, [[d] + [sum(1 for r in core if d in r["domain_list"] and m in r["methods"]) for m in meths] for d in doms]), "",
          "### Method share by year (core papers; one paper can use several methods)", "",
          md_table(["method"] + yrs, [[m] + [pct(sum(1 for r in core if r["year"] == y and m in r["methods"]), sum(1 for r in core if r["year"] == y)) for y in yrs] for m in meths]), "",
          "### Population share by year (core)", "",
          md_table(["population"] + yrs, [[p] + [pct(sum(1 for r in core if r["year"] == y and p in r["populations"]), sum(1 for r in core if r["year"] == y)) for y in yrs] for p in labeling.POPS]), ""]
    L += ["Gaps to look at: methods with very few papers (for example eye-tracking, EEG/ERP) while rule-based method tags are still unvalidated; treat as leads, not findings.", ""]
    # ---- D. layout quality
    L += ["## 4. Is the map trustworthy?", ""]
    try:
        from sklearn.manifold import trustworthiness
        from sklearn.cluster import KMeans
        from sklearn.metrics import adjusted_rand_score
        random.seed(0); idx = random.sample(range(n), min(1500, n))
        tw = trustworthiness(Z[idx], XY[idx], n_neighbors=10)
        labs = [KMeans(k, n_init=1, random_state=s).fit(Z).labels_ for s in range(5)]
        aris = [adjusted_rand_score(a, b) for a, b in itertools.combinations(labs, 2)]
        L += ["- **Trustworthiness (10 neighbours): %.3f.** 1.0 = every map neighbour was also a neighbour in the text space; above ~0.90 is good, below ~0.80 the 2D picture misleads." % tw,
              "- **Cluster stability (ARI across 5 K-means seeds): mean %.2f, min %.2f.** Above ~0.6 the clusters are reasonably stable; low values mean the cluster boundaries are arbitrary." % (np.mean(aris), np.min(aris)), ""]
    except Exception as e:
        L += ["- (could not compute: %s)" % e, ""]
    # ---- E. seed neighbours (for YOUR judgement)
    if os.path.exists(seeds_path):
        by = {r["doi"]: i for i, r in enumerate(rows)}; Zn = Z / (np.linalg.norm(Z, axis=1, keepdims=True) + 1e-9)
        L += ["## 5. Nearest neighbours of your seed papers (you judge: are these really related?)", ""]
        for s in json.load(open(seeds_path, encoding="utf-8")):
            if s["doi"] not in by: L += ["- **%s**: not in results" % s["doi"], ""]; continue
            i = by[s["doi"]]; sims = Zn @ Zn[i]; nb = [j for j in np.argsort(-sims) if j != i][:5]
            L += ["**%s** (%s)" % (rows[i]["title"][:90], s["doi"]), ""] + ["  - %s  *(%s)*" % (rows[j]["title"][:100], labels[rows[j]["c"]]) for j in nb] + [""]
    # ---- F. reading list
    pick = [r for r in sorted(core, key=lambda r: r.get("pub_date", ""), reverse=True) if r["c"] in {t["cluster"] for t in emerg}][:15]
    L += ["## 6. Newest core papers in the fastest-growing clusters", ""] + ["- %s *(%s, %s)* https://doi.org/%s" % (r["title"][:110], r["journal"][:40], r.get("pub_date", ""), r["doi"]) for r in pick] + [""]
    open(out_md, "w", encoding="utf-8").write("\n".join(L))
    print("Wrote", out_md, "and cluster_table.csv"); return L

if __name__ == "__main__": main()
