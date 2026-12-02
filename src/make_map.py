"""The interactive map (one self-contained HTML file): every paper is a dot, nearby dots are about similar things.
Usage: python src/make_map.py [results.csv] [map.html]"""
import csv
import os
import random
import sys

import config
import corpus
import embedding
import enrich
import util

HOME_LINK = ('<a href="index.html" style="position:fixed;right:12px;bottom:12px;z-index:9;background:#1b1f24;'
             'color:#fff;padding:7px 12px;border-radius:8px;font:13px system-ui;text-decoration:none">← Home</a>')

LABELED_COLUMNS = ["doi", "title", "journal", "year", "scope", "out_reason", "area", "adjacent_type", "domains", "methods",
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


def paper(i, r, cluster, xy, ai, public):
    """One dot. Short keys keep the embedded JSON small."""
    entry = ai.get(r.get("doi"), {})
    return {"id": i, "t": r["title"], "j": r.get("journal", ""),
            "y": int(r["year"]) if (r.get("year") or "").isdigit() else 0,
            "d": r["domain_list"], "p": r["primary"],
            "a": "" if public else (r.get("abstract") or "")[:1500],
            "doi": r.get("doi", ""), "oa": r.get("oa_link", ""),
            "wos": "manual" if "MANUAL" in (r.get("wos_index") or "") else "mjl",
            "q": entry.get("q", ""), "e5": entry.get("e5", ""), "ef": bool(entry.get("flags")),
            "new": r.get("new_this_run") == "Y", "sc": r["scope"], "ar": r.get("area", "Unclassified"),
            "at": r["adjacent_type"], "m": r["methods"], "pop": r["populations"], "why": r["scope_why"],
            "c": int(cluster), "x": float(xy[0]), "y2": float(xy[1])}


def build(csv_path=config.RESULTS, out_path="output/map.html", public=False):
    """public=True is the website version: no abstracts (copyright), no audit files, a link back home."""
    data = corpus.load(csv_path)
    rows, xy, clusters, labels, layout = data.rows, data.xy, data.clusters, data.cluster_labels, data.layout
    if public:      # lay out only the papers that survived, so cluster labels never name removed topics
        rows = corpus.kept(rows)
        xy, clusters, labels, layout, _ = embedding.embed(rows)
    if len(rows) < 3:
        raise SystemExit("Need at least 3 papers to draw a map (found %d)." % len(rows))
    if not public:
        write_audit_files(rows, os.path.dirname(out_path) or ".")
    ai = util.load_json(enrich.CACHE, {})
    papers = [paper(i, r, clusters[i], xy[i], ai, public) for i, r in enumerate(rows)]
    payload = {"papers": papers, "clusters": labels, "layout": layout, "public": public}
    page = util.template("map.html").replace("__HOME__", HOME_LINK if public else "")
    util.write_text(out_path, page.replace("__DATA__", util.json_for_html(payload)))
    print("Map written: %s  (%d papers, %d clusters, layout %s)" % (out_path, len(papers), len(labels), layout))
    return out_path


if __name__ == "__main__":
    build(*sys.argv[1:3])
