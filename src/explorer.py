"""The explorer page: research areas -> questions (papers that share a problem, with a checked answer) -> papers.
  python run.py --explorer   ->  output/explorer.html
Works before the AI steps too: it then shows titles and keyword-named groups."""
import collections
import hashlib
import json
import os

import numpy as np

import config
import corpus
import enrich
import labeling
import questions
import util


def top_terms(rows, k=3):
    """A stand-in name for a group that has no written question yet: its k most typical title terms."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=1, sublinear_tf=True)
    weights = np.asarray(vectorizer.fit_transform([r["title"] for r in rows]).mean(axis=0)).ravel()
    terms = vectorizer.get_feature_names_out()
    out = []
    for i in weights.argsort()[::-1]:
        term = terms[i]
        if term.lower() in ("arabic", "language", "study") or any(term in o or o in term for o in out):
            continue
        out.append(term)
        if len(out) == k:
            break
    return " · ".join(out)


def paper(i, r, entry, public):
    return {"id": i, "t": r["title"], "j": r["journal"], "y": r["year"], "pd": r.get("pub_date", ""), "doi": r["doi"], "area": r["area"],
            "br": r["branches"], "sc": r["scope"], "oa": r.get("oa_link", ""),
            "q": entry.get("q", ""), "p": entry.get("p", ""), "m": entry.get("m", ""), "r": entry.get("r", ""),
            "s": entry.get("s", ""), "e5": entry.get("e5", ""), "k": entry.get("k", []),
            "ab": "" if public else (r.get("abstract") or "")[:900]}


def find_answer(store, dois):
    """A cached answer whose papers are all in this group (the group may have grown since)."""
    dois = set(dois)
    return next((a for a in store.values() if a["dois"] and set(a["dois"]) <= dois), None)


def data_script(out_path, name, var, obj):
    """Write obj beside the page as a script that sets window[var], and return the tag that loads it.
    A plain <script src> works from file:// as well as over http, unlike fetch(); JSON.parse of one
    string is faster to start than a large object literal. The ?v= hash makes a new build bypass old caches."""
    text = "window.%s=JSON.parse(%s);\n" % (var, json.dumps(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), ensure_ascii=False))
    util.write_text(os.path.join(os.path.dirname(out_path) or ".", name), text)
    return '<script src="%s?v=%s"></script>' % (name, hashlib.sha1(text.encode("utf-8")).hexdigest()[:10])


SITE_CSS = (
    'header.site{background:#fbfaf7;border-bottom:1px solid #e3e0d8;font-family:system-ui,-apple-system,"Segoe UI",sans-serif}'
    'header.site .sw{max-width:var(--sw,1040px);margin:0 auto;padding:6px 20px;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:4px 20px}'
    'header.site .brand{display:inline-flex;align-items:center;gap:10px;min-height:44px;color:#1b1f24;text-decoration:none;font:600 16px system-ui,-apple-system,"Segoe UI",sans-serif}'
    'header.site .brand [lang=ar]{font:400 20px "Noto Naskh Arabic","Geeza Pro","Traditional Arabic",serif;color:#0f6b63}'
    'header.site ul{display:flex;flex-wrap:wrap;gap:0 18px;margin:0;padding:0;list-style:none}'
    'header.site ul a{display:inline-flex;align-items:center;min-height:44px;font-size:15px;color:#1b1f24;text-decoration:none}'
    'header.site ul a:hover{color:#0f6b63;text-decoration:underline;text-underline-offset:3px}'
    'header.site a[aria-current]{color:#0f6b63;font-weight:600}'
    'header.site a:focus-visible{outline:3px solid #0f6b63;outline-offset:2px;border-radius:4px}'
    '@media (max-width:600px){header.site li.wide{display:none}header.site ul{gap:0 16px}}')


def site_header(current):
    """The home page's header, for the explorer and the map, so every page shares one navigation."""
    links = [("explorer.html", "Questions", ""), ("new.html", "What's new", ""), ("map.html", "Map", ""),
             ("index.html#method", "How it was made", "wide"), ("ar/" + current, "العربية", "")]
    items = "".join('<li%s><a href="%s"%s>%s</a></li>' % (' class="%s"' % cls if cls else "", href,
                                                          ' aria-current="page"' if href == current else
                                                          ' lang="ar" hreflang="ar"' if href.startswith("ar/") else "", text)
                    for href, text, cls in links)
    return ('<style>%s</style><header class="site"><div class="sw"><a class="brand" href="index.html">'
            'Istiqra <span lang="ar" dir="rtl">\u0627\u0633\u062a\u0642\u0631\u0627\u0621</span></a>'
            '<nav aria-label="Main"><ul>%s</ul></nav></div></header>' % (SITE_CSS, items))


def build(csv_path=config.RESULTS, out_path="output/explorer.html", public=False):
    """public=True is the website version: no abstracts, and only questions that have a written answer.
    Returns the page data, which website.py reuses."""
    rows = corpus.kept(corpus.load(csv_path).rows)
    ai = util.load_json(enrich.CACHE, {})
    store = util.load_json(questions.CACHE, {})

    newest_first = sorted(rows, key=lambda r: r.get("pub_date", ""), reverse=True)
    papers = [paper(i, r, ai.get(r["doi"], {}), public) for i, r in enumerate(newest_first)]
    paper_id = {r["doi"]: i for i, r in enumerate(newest_first)}

    enriched = [r for r in rows if r["doi"] in ai]      # corpus order: the grouping depends on it
    base = enriched if len(enriched) >= 30 else rows
    groups = questions.group(base, ai) if len(base) >= 30 else []
    qs = []
    for members in groups:
        members = [base[i] for i in members]
        ans = find_answer(store, [r["doi"] for r in members]) or {}
        qs.append({"id": len(qs),
                   "title": ans.get("question") or top_terms(members),
                   "answer": ans.get("answer", ""),
                   "status": ans.get("status", ""),
                   "claims": ans.get("claims", []),
                   "area": collections.Counter(r["area"] for r in members).most_common(1)[0][0],
                   "papers": [paper_id[r["doi"]] for r in members if r["doi"] in paper_id]})
    if public:
        qs = [q for q in qs if q["answer"]]

    meta = {"n": len(papers), "ai": len(enriched), "nq": len(qs),
            "verified": sum(q["status"] == "verified" for q in qs),
            "answered": sum(bool(q["answer"]) for q in qs),
            "inq": len({p for q in qs for p in q["papers"]}),
            "public": public, "branches": labeling.BRANCH_NAMES,
            "models": {"extract": enrich.MODEL, "write": questions.WRITER, "verify": questions.VERIFIER}}
    data = {"papers": papers, "questions": qs, "meta": meta}
    page = util.template("explorer.html").replace("__HEADMETA__", "" if not public else "__HEADMETA__")
    page = page.replace("__SITEHEADER__", site_header("explorer.html") if public else "")
    if public:      # the website loads its data from a separate script, so the page itself stays small
        tag = data_script(out_path, "explorer-data.js", "__EXPLORER__", data)
        page = page.replace("<script>const D=__DATA__", tag + "\n<script>const D=window.__EXPLORER__")
    util.write_text(out_path, page.replace("__DATA__", util.json_for_html(data)))
    print("Explorer: %d papers, %d questions (%d answered, %d verified), AI summaries for %d -> %s"
          % (meta["n"], meta["nq"], meta["answered"], meta["verified"], meta["ai"], out_path))
    return data


if __name__ == "__main__":
    build()
