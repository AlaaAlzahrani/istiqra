"""A written analysis of the corpus and the map:  python run.py --analyze  ->  output/analysis.md + cluster_table.csv
No internet needed. Needs scikit-learn and numpy."""
import collections
import itertools
import os
import random

import numpy as np

import config
import corpus
import labeling
import util

Counter = collections.Counter


def md_table(head, rows):
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    return "\n".join(lines + ["| " + " | ".join(str(x) for x in r) + " |" for r in rows])


def pct(a, b):
    return "%d%%" % round(100.0 * a / b) if b else "-"


def areas_section(rows):
    kept = [r for r in rows if r["scope"] != "out"]
    by_area = [(area, [r for r in kept if r["area"] == area]) for area in sorted({r["area"] for r in rows})]
    by_area.sort(key=lambda pair: -len(pair[1]))
    table = [[area, len(g), pct(len(g), len(kept)), sum(r["scope"] == "core" for r in g),
              sum(r["scope"] == "adjacent" for r in g), "; ".join(r["title"][:60] for r in g[:2])]
             for area, g in by_area if g]
    return ["## 0. Research areas (rule-based, unvalidated)", "",
            md_table(["area", "papers (core+adjacent)", "share", "core", "adjacent", "example titles"], table), ""]


def corpus_section(rows, core, years):
    n = len(rows)
    by_scope = [[s, sum(r["scope"] == s for r in rows), pct(sum(r["scope"] == s for r in rows), n)]
                for s in ("core", "adjacent", "out")]
    by_year = [[y, sum(r["year"] == y for r in rows), sum(r["year"] == y for r in core)] for y in years]
    domains = Counter(d for r in core for d in r["domain_list"])
    unlabeled = sum(1 for r in core if not r["domain_list"])
    return ["## 1. Corpus", "", md_table(["scope", "papers", "share"], by_scope), "",
            md_table(["year", "all", "core"], by_year), "",
            "Core papers by domain (a paper can have several): "
            + ", ".join("%s %d" % kv for kv in domains.most_common()) + ". Unlabeled core: %d." % unlabeled, "",
            "### Top journals (core papers)", "",
            md_table(["journal", "papers"], Counter(r["journal"] for r in core).most_common(15)), ""]


def cluster_table(rows, labels, years):
    """One dict per non-empty cluster. growth = papers in the last year / papers in the first year (+1 smoothing)."""
    first, last = (years[0], years[-1]) if years else ("", "")
    table = []
    for c in range(len(labels)):
        members = [r for r in rows if r["c"] == c]
        if not members:
            continue
        per_year = Counter(r["year"] for r in members)
        method = Counter(x for r in members for x in r["methods"]).most_common(1)
        population = Counter(x for r in members for x in r["populations"]).most_common(1)
        row = {"cluster": c, "label": labels[c], "papers": len(members),
               "core_share": round(sum(r["scope"] == "core" for r in members) / float(len(members)), 2)}
        row.update({"n_" + y: per_year.get(y, 0) for y in years})
        row.update({"growth_last_vs_first": round((per_year.get(last, 0) + 1.0) / (per_year.get(first, 0) + 1.0), 2),
                    "top_journals": "; ".join("%s (%d)" % kv for kv in
                                              Counter(r["journal"] for r in members).most_common(3)),
                    "top_method": method[0][0] if method else "",
                    "top_population": population[0][0] if population else ""})
        table.append(row)
    return table


def clusters_section(table, years, growing):
    rows = [[t["cluster"], t["label"], t["papers"], "%d%%" % round(100 * t["core_share"]), t["growth_last_vs_first"],
             t["top_journals"], t["top_method"], t["top_population"]] for t in sorted(table, key=lambda t: -t["papers"])]
    return ["## 2. Topic clusters", "",
            "Labels are the terms most specific to each cluster. growth = papers in %s / papers in %s (+1 smoothing). "
            "Clusters that are mostly out-of-scope (low core share) are not research areas of Arabic language science."
            % (years[-1] if years else "?", years[0] if years else "?"), "",
            md_table(["#", "cluster", "papers", "core", "growth", "main journals", "main method", "main population"],
                     rows), "",
            "### Fastest-growing core-heavy clusters", "",
            ", ".join("**%s** (growth %.2f)" % (t["label"], t["growth_last_vs_first"]) for t in growing)
            or "none with >=30 papers and >=50% core", ""]


def methods_section(core, years):
    methods, domains = list(labeling.METHODS), list(labeling.DOMAINS)

    def share_by_year(field, value, y):
        in_year = [r for r in core if r["year"] == y]
        return pct(sum(value in r[field] for r in in_year), len(in_year))

    return ["## 3. What is studied and how (core papers)", "", "### Domain x method (counts)", "",
            md_table(["domain"] + methods,
                     [[d] + [sum(1 for r in core if d in r["domain_list"] and m in r["methods"]) for m in methods]
                      for d in domains]), "",
            "### Method share by year (core papers; one paper can use several methods)", "",
            md_table(["method"] + years, [[m] + [share_by_year("methods", m, y) for y in years] for m in methods]), "",
            "### Population share by year (core)", "",
            md_table(["population"] + years,
                     [[p] + [share_by_year("populations", p, y) for y in years] for p in labeling.POPS]), "",
            "Gaps to look at: methods with very few papers (for example eye-tracking, EEG/ERP) while rule-based method "
            "tags are still unvalidated; treat as leads, not findings.", ""]


def quality_section(vectors, xy, k):
    lines = ["## 4. Is the map trustworthy?", ""]
    try:
        from sklearn.cluster import KMeans
        from sklearn.manifold import trustworthiness
        from sklearn.metrics import adjusted_rand_score
        random.seed(0)
        sample = random.sample(range(len(vectors)), min(1500, len(vectors)))
        trust = trustworthiness(vectors[sample], xy[sample], n_neighbors=10)
        runs = [KMeans(k, n_init=1, random_state=seed).fit(vectors).labels_ for seed in range(5)]
        aris = [adjusted_rand_score(a, b) for a, b in itertools.combinations(runs, 2)]
        lines += ["- **Trustworthiness (10 neighbours): %.3f.** 1.0 = every map neighbour was also a neighbour in the "
                  "text space; above ~0.90 is good, below ~0.80 the 2D picture misleads." % trust,
                  "- **Cluster stability (ARI across 5 K-means seeds): mean %.2f, min %.2f.** Above ~0.6 the clusters "
                  "are reasonably stable; low values mean the cluster boundaries are arbitrary."
                  % (np.mean(aris), np.min(aris)), ""]
    except Exception as e:
        lines += ["- (could not compute: %s)" % e, ""]
    return lines


def seeds_section(rows, vectors, labels, seeds_path):
    if not os.path.exists(seeds_path):
        return []
    position = {r["doi"]: i for i, r in enumerate(rows)}
    unit = vectors / (np.linalg.norm(vectors, axis=1, keepdims=True) + 1e-9)
    lines = ["## 5. Nearest neighbours of your seed papers (you judge: are these really related?)", ""]
    for seed in util.load_json(seeds_path):
        if seed["doi"] not in position:
            lines += ["- **%s**: not in results" % seed["doi"], ""]
            continue
        i = position[seed["doi"]]
        neighbours = [j for j in np.argsort(-(unit @ unit[i])) if j != i][:5]
        lines += ["**%s** (%s)" % (rows[i]["title"][:90], seed["doi"]), ""]
        lines += ["  - %s  *(%s)*" % (rows[j]["title"][:100], labels[rows[j]["c"]]) for j in neighbours] + [""]
    return lines


def main(path=config.RESULTS, out_md="output/analysis.md", seeds_path=config.SEEDS):
    data = corpus.load(path)
    rows, labels = data.rows, data.cluster_labels
    for i, r in enumerate(rows):
        r["c"] = int(data.clusters[i])
    years = sorted({r["year"] for r in rows if (r.get("year") or "").isdigit()})
    latest = max((r.get("pub_date") or "") for r in rows)
    core = [r for r in rows if r["scope"] == "core"]

    table = cluster_table(rows, labels, years)
    util.write_csv(os.path.join(os.path.dirname(out_md) or ".", "cluster_table.csv"), table)
    growing = sorted([t for t in table if t["papers"] >= 30 and t["core_share"] >= 0.5],
                     key=lambda t: -t["growth_last_vs_first"])[:3]
    growing_ids = {t["cluster"] for t in growing}
    newest = [r for r in sorted(core, key=lambda r: r.get("pub_date", ""), reverse=True) if r["c"] in growing_ids][:15]

    lines = ["# Arabic language research: map analysis", "",
             "%d papers, %d topic clusters (layout: %s). Latest publication date in the data: %s (the last year is "
             "partial)." % (len(rows), len(labels), data.layout, latest), ""]
    lines += areas_section(rows)
    lines += corpus_section(rows, core, years)
    lines += clusters_section(table, years, growing)
    lines += methods_section(core, years)
    lines += quality_section(data.vectors, data.xy, len(labels))
    lines += seeds_section(rows, data.vectors, labels, seeds_path)
    lines += ["## 6. Newest core papers in the fastest-growing clusters", ""]
    lines += ["- %s *(%s, %s)* https://doi.org/%s" % (r["title"][:110], r["journal"][:40], r.get("pub_date", ""), r["doi"])
              for r in newest] + [""]
    util.write_text(out_md, "\n".join(lines))
    print("Wrote", out_md, "and cluster_table.csv")
    return lines


if __name__ == "__main__":
    main()
