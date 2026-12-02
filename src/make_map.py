"""The interactive map (one self-contained HTML file): every paper is a dot, nearby dots are about similar things.
Usage: python src/make_map.py [results.csv] [map.html]"""
import csv
import os
import random
import re
import sys

import config
import corpus
import embedding
import enrich
import explorer
import labeling
import util

HOME_LINK = explorer.site_header("map.html")    # the site's shared header, on the public map

MIN_CLUSTER = 15

LABELED_COLUMNS = ["doi", "title", "journal", "year", "scope", "out_reason", "area", "adjacent_type", "branches", "domains", "methods",
                   "populations", "scope_why", "abstract", "oa_link", "new_this_run"]


def write_audit_files(rows, folder):
    """results_labeled.csv (every paper with its labels) and label_sample.csv (a blind sample for you to label)."""
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "results_labeled.csv"), "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(LABELED_COLUMNS)
        for r in rows:
            writer.writerow(["|".join(r[c]) if isinstance(r.get(c), list) else r.get(c, "") for c in LABELED_COLUMNS])

    random.seed(7)
    sample = []
    for scope in ("core", "adjacent", "out"):
        pool = [r for r in rows if r["scope"] == scope]
        sample += random.sample(pool, min(35, len(pool)))
    random.shuffle(sample)             # shuffled and without the predicted label, so your labelling is blind
    with open(os.path.join(folder, "label_sample.csv"), "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["doi", "title", "journal", "abstract_start", "my_scope(core/adjacent/out)",
                         "my_domains(education|processing|learning|linguistics)"])
        for r in sample:
            writer.writerow([r["doi"], r["title"], r.get("journal", ""), (r.get("abstract") or "")[:400], "", ""])
    print("Wrote results_labeled.csv and label_sample.csv (%d papers to label blind)" % len(sample))


def merge_small_clusters(rows, clusters, labels, vectors):
    """Clusters with fewer kept papers than max(15, 1% of kept papers) join the nearest larger cluster (by centroid)
    and lose their label, so the map never names a topic held by a handful of papers."""
    import numpy as np
    clusters = np.array(clusters)
    vectors = np.asarray(vectors)
    in_scope = np.array([r["scope"] != "out" for r in rows])
    floor = max(MIN_CLUSTER, 0.01 * in_scope.sum())
    sizes = {c: int((in_scope & (clusters == c)).sum()) for c in range(len(labels))}
    big = [c for c in sizes if sizes[c] >= floor]
    small = [c for c in sizes if sizes[c] < floor and (clusters == c).any()]
    if not big:
        return clusters, labels
    centre = {c: vectors[clusters == c].mean(axis=0) for c in big + small}
    for c in small:
        target = min(big, key=lambda b: float(((centre[c] - centre[b]) ** 2).sum()))
        clusters[clusters == c] = target
    labels = [t if c in big else "" for c, t in enumerate(labels)]
    print("Merged %d topic clusters with fewer than %d papers: %s" % (len(small), floor, [sizes[c] for c in small]))
    return clusters, labels


def paper(i, r, cluster, xy, ai, public):
    """One dot. Short keys keep the embedded JSON small."""
    entry = ai.get(r.get("doi"), {})
    return {"id": i, "t": r["title"], "j": r.get("journal", ""),
            "y": int(r["year"]) if (r.get("year") or "").isdigit() else 0,
            "d": r["branches"], "p": r["branch"],
            "a": "" if public else (r.get("abstract") or "")[:1500],
            "doi": r.get("doi", ""), "oa": r.get("oa_link", ""),
            "wos": "manual" if "MANUAL" in (r.get("wos_index") or "") else "mjl",
            "q": entry.get("q", ""), "e5": entry.get("e5", ""), "ef": bool(entry.get("flags")),
            "s": entry.get("s", ""), "pr": entry.get("p", ""), "me": entry.get("m", ""), "re": entry.get("r", ""),
            "k": entry.get("k", []),
            "new": r.get("new_this_run") == "Y", "sc": r["scope"], "ar": r.get("area", "Unclassified"),
            "at": r["adjacent_type"], "m": r["methods"], "pop": r["populations"], "why": r["scope_why"],
            "c": int(cluster), "x": float(xy[0]), "y2": float(xy[1])}


def build(csv_path=config.RESULTS, out_path="output/map.html", public=False, questions=()):
    """public=True is the website version: no abstracts (copyright), no audit files, a link back home.
    questions: [{"t": title, "st": status, "dois": [...]}], so a paper can link to the shared question it is part of."""
    data = corpus.load(csv_path)
    rows, xy, clusters, labels, layout = data.rows, data.xy, data.clusters, data.cluster_labels, data.layout
    if public:      # lay out only the papers that survived, so cluster labels never name removed topics
        rows = corpus.kept(rows)
        xy, clusters, labels, layout, vectors = embedding.embed(rows)
    else:
        vectors = data.vectors
    if len(rows) < 3:
        raise SystemExit("Need at least 3 papers to draw a map (found %d)." % len(rows))
    clusters, labels = merge_small_clusters(rows, clusters, labels, vectors)
    if not public:
        write_audit_files(rows, os.path.dirname(out_path) or ".")
    ai = util.load_json(enrich.CACHE, {})
    papers = [paper(i, r, clusters[i], xy[i], ai, public) for i, r in enumerate(rows)]
    question_of = {doi: n for n, q in enumerate(questions) for doi in q["dois"]}
    for p in papers:
        if p["doi"] in question_of:
            p["qi"] = question_of[p["doi"]]
    payload = {"papers": papers, "branches": labeling.BRANCH_NAMES, "clusters": labels, "layout": layout, "model": enrich.MODEL,
               "questions": [{"t": q["t"], "st": q["st"], "n": len(q["dois"])} for q in questions], "public": public}
    page = util.template("map.html").replace("__HOME__", HOME_LINK if public else "")
    page = page.replace("__HEADMETA__", "__HEADMETA__" if public else "")
    if public:      # the website loads its data from a separate script, so the page itself stays small
        tag = explorer.data_script(out_path, "map-data.js", "__MAP__", payload)
        page = re.sub(r"<script>(\r?\n)const DATA=__DATA__;", lambda m: tag + m.group(1) + "<script>" + m.group(1) + "const DATA=window.__MAP__;", page, count=1)
    util.write_text(out_path, page.replace("__DATA__", util.json_for_html(payload)))
    print("Map written: %s  (%d papers, %d clusters, layout %s)" % (out_path, len(papers), sum(1 for t in labels if t), layout))
    return papers


if __name__ == "__main__":
    build(*sys.argv[1:3])
