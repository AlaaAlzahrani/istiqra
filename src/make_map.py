"""Build a self-contained interactive map (map.html) from results.csv.
Usage: python make_map.py [results.csv] [map.html]
Needs: pip install scikit-learn numpy   (umap-learn optional: better layout)"""
import csv, json, sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corpus, util

HOME = '<a href="index.html" style="position:fixed;right:12px;bottom:12px;z-index:9;background:#1b1f24;color:#fff;padding:7px 12px;border-radius:8px;font:13px system-ui;text-decoration:none">\u2190 Home</a>'
HTML = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "map_template.html"), encoding="utf-8").read()

def write_labeled(rows, out_path):
    d = os.path.dirname(out_path) or "."
    os.makedirs(d, exist_ok=True)
    cols = ["doi", "title", "journal", "year", "scope", "out_reason", "area", "adjacent_type", "domains", "methods", "populations", "scope_why", "abstract", "oa_link", "new_this_run"]
    with open(os.path.join(d, "results_labeled.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f); w.writerow(cols)
        for r in rows:
            w.writerow([("|".join(r[c]) if isinstance(r.get(c), list) else r.get(c, "")) for c in cols])
    random.seed(7); sample = []
    for s in ("core", "adjacent", "out"):
        pool = [r for r in rows if r["scope"] == s]; sample += random.sample(pool, min(35, len(pool)))
    random.shuffle(sample)             # shuffled and WITHOUT the predicted label, so your labelling is blind
    with open(os.path.join(d, "label_sample.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f); w.writerow(["doi", "title", "journal", "abstract_start", "my_scope(core/adjacent/out)", "my_domains(education|processing|learning|linguistics)"])
        for r in sample: w.writerow([r["doi"], r["title"], r.get("journal", ""), (r.get("abstract") or "")[:400], "", ""])
    print("Wrote results_labeled.csv and label_sample.csv (%d papers to label blind)" % len(sample))

def build(csv_path="output/results.csv", out_path="output/map.html", public=False):
    """public=True: for the website. No abstracts (copyright), no audit files, a link back home."""
    C = corpus.load(csv_path); rows, XY, cl, labels, how = C.rows, C.XY, C.cl, C.labels, C.how
    if public:      # lay out ONLY the papers that survived, so topic labels never name things the site says it left out
        import embedding
        rows = corpus.kept(rows); XY, cl, labels, how, _ = embedding.embed(rows)
    if len(rows) < 3:
        raise SystemExit("Need at least 3 papers to draw a map (found %d)." % len(rows))
    if not public: write_labeled(rows, out_path)
    enr = util.load_json("data/enrich_cache.json", {})
    papers = []
    for i, r in enumerate(rows):
        papers.append({"id": len(papers), "t": r["title"], "j": r.get("journal", ""), "y": int(r["year"]) if (r.get("year") or "").isdigit() else 0,
                       "d": r["domain_list"], "p": r["primary"], "a": "" if public else (r.get("abstract") or "")[:1500], "doi": r.get("doi", ""),
                       "oa": r.get("oa_link", ""), "wos": "manual" if "MANUAL" in (r.get("wos_index") or "") else "mjl",
                       "q": enr.get(r.get("doi"), {}).get("q", ""), "e5": enr.get(r.get("doi"), {}).get("e5", ""), "ef": bool(enr.get(r.get("doi"), {}).get("flags")), "new": r.get("new_this_run") == "Y", "sc": r["scope"], "ar": r.get("area","Unclassified"), "at": r["adjacent_type"], "m": r["methods"], "pop": r["populations"], "why": r["scope_why"], "c": int(cl[i]), "x": float(XY[i][0]), "y2": float(XY[i][1])})
    payload = {"papers": papers, "clusters": labels, "layout": how, "public": public}
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    open(out_path, "w", encoding="utf-8").write(HTML.replace("__HOME__", HOME if public else "").replace("__DATA__", data))
    print("Map written: %s  (%d papers, %d clusters, layout %s)" % (out_path, len(papers), len(labels), how))
    return out_path

if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "output/results.csv", sys.argv[2] if len(sys.argv) > 2 else "output/map.html")
