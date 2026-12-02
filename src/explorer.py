"""The explorer page: research areas -> questions (papers that share a problem, with a checked answer) -> papers.
  python run.py --explorer   ->  output/explorer.html
Works before the AI steps too: it then shows titles and keyword-named groups."""
import collections
import os

import numpy as np

import config
import corpus
import enrich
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
    return {"id": i, "t": r["title"], "j": r["journal"], "y": r["year"], "doi": r["doi"], "area": r["area"],
            "sc": r["scope"], "oa": r.get("oa_link", ""),
            "q": entry.get("q", ""), "p": entry.get("p", ""), "m": entry.get("m", ""), "r": entry.get("r", ""),
            "s": entry.get("s", ""), "e5": entry.get("e5", ""), "k": entry.get("k", []),
            "ab": "" if public else (r.get("abstract") or "")[:900]}


def find_answer(store, dois):
    """A cached answer whose papers are all in this group (the group may have grown since)."""
    dois = set(dois)
    return next((a for a in store.values() if a["dois"] and set(a["dois"]) <= dois), None)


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
            "public": public,
            "models": {"extract": enrich.MODEL, "write": questions.WRITER, "verify": questions.VERIFIER}}
    data = {"papers": papers, "questions": qs, "meta": meta}
    util.write_text(out_path, util.template("explorer.html").replace("__DATA__", util.json_for_html(data)))
    print("Explorer: %d papers, %d questions (%d answered, %d verified), AI summaries for %d -> %s"
          % (meta["n"], meta["nq"], meta["answered"], meta["verified"], meta["ai"], out_path))
    return data


if __name__ == "__main__":
    build()
