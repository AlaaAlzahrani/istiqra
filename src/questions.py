"""Merge papers that investigate the same problem into QUESTIONS (>=3 papers), then write and VERIFY an answer for each.
Writer and verifier are different models. Needs the enrichment cache (python run.py --enrich). Cached in data/questions_cache.json.
   python run.py --questions [--limit N]"""
import os, sys, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import enrich, llm, util

WRITER = os.environ.get("ANSWER_MODEL", "claude-sonnet-5-5")
VERIFIER = os.environ.get("VERIFY_MODEL", "claude-haiku-5-5")
QCACHE = "data/questions_cache.json"
MIN_PAPERS = 3
THRESHOLD = 0.95        # looser = bigger, vaguer questions (checked on real summaries: 0.95 gave coherent groups; 1.05 mixed unrelated papers)
MEMBER_FLOOR = 0.6      # every member must be at least this similar (cosine) to its group centre

W_SYS = """You write an evidence-based answer to a research question using ONLY the numbered paper records you are given (each has a stated problem, method and results).
Return ONLY JSON: {"question": "<one merged plain-English question, max 25 words, ends with ?>", "answer": "<3 to 5 sentences answering it from the papers; say plainly where papers disagree or evidence is thin>",
 "claims": [{"text": "<one factual claim used in the answer>", "papers": [<record numbers that support it>]}]}
Never add facts that are not in the records. Do not cite numbers that are not in the records."""
V_SYS = """You check claims against source records. For each claim, decide using ONLY the records given:
"supported" (a record states it), "partly" (partly or loosely supported, or over-generalised), or "unsupported" (not in the records or contradicted).
Return ONLY JSON: {"verdicts": [{"i": <claim number>, "v": "supported|partly|unsupported", "why": "<max 15 words>"}]}"""

def group(rows, cache, min_papers=MIN_PAPERS):
    """Cluster papers by the problem they address. Returns list of lists of row indices (only groups >= min_papers) and the rest."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.decomposition import TruncatedSVD
    from sklearn.cluster import AgglomerativeClustering
    def txt(r):
        c = cache.get(r["doi"]) or {}
        return (c.get("q", "") + " " + c.get("p", "")) if c else (r["title"] or "")
    X = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=2, sublinear_tf=True).fit_transform([txt(r) for r in rows])
    Z = TruncatedSVD(min(80, X.shape[1] - 1, X.shape[0] - 1), random_state=0).fit_transform(X)
    Z /= (np.linalg.norm(Z, axis=1, keepdims=True) + 1e-9)
    try: ag = AgglomerativeClustering(n_clusters=None, distance_threshold=THRESHOLD, metric="euclidean", linkage="average")
    except TypeError: ag = AgglomerativeClustering(n_clusters=None, distance_threshold=THRESHOLD, affinity="euclidean", linkage="average")   # older scikit-learn
    lab = ag.fit_predict(Z); groups = []
    for c in np.unique(lab):
        m = list(np.where(lab == c)[0])
        while len(m) >= min_papers:                      # drop the paper least like the rest until every member clearly belongs
            cen = Z[m].mean(0); cen /= np.linalg.norm(cen) + 1e-9; sim = Z[m] @ cen
            if sim.min() >= MEMBER_FLOOR: break
            m.pop(int(sim.argmin()))
        if len(m) >= min_papers: groups.append([int(i) for i in m])
    groups.sort(key=len, reverse=True)
    return groups, THRESHOLD

def record(r, c, n):
    return "[%d] problem: %s | method: %s | results: %s" % (n, c.get("p", "?"), c.get("m", "?"), c.get("r", "?"))

def answer(session, key, members, cache, store):
    ds = sorted(r["doi"] for r in members); h = hashlib.md5(("|".join(ds) + WRITER + VERIFIER).encode()).hexdigest()
    if h in store: return store[h]
    members = [r for r in members if r["doi"] in cache][:12]
    recs = "\n".join(record(r, cache[r["doi"]], i + 1) for i, r in enumerate(members))
    d = llm.parse_json(llm.ask(session, key, W_SYS, recs, WRITER, 900))
    if not d or not d.get("claims"): return None
    cl = d["claims"]
    chk = "Records:\n" + recs + "\n\nClaims:\n" + "\n".join("%d. %s" % (i + 1, c["text"]) for i, c in enumerate(cl))
    v = llm.parse_json(llm.ask(session, key, V_SYS, chk, VERIFIER, 700)); verd = {x["i"]: x for x in (v or {}).get("verdicts", []) if isinstance(x, dict)}
    vs = [verd.get(i + 1, {}).get("v", "unsupported") for i in range(len(cl))]
    ok = sum(x == "supported" for x in vs); part = sum(x == "partly" for x in vs)
    status = "verified" if ok == len(vs) else ("partly verified" if (ok + part) >= 0.5 * len(vs) else "no consensus")
    out = {"question": str(d.get("question", "")).strip(), "answer": str(d.get("answer", "")).strip(), "status": status,
           "claims": [{"text": c["text"], "v": vs[i], "why": verd.get(i + 1, {}).get("why", "")} for i, c in enumerate(cl)],
           "n": len(members), "dois": [r["doi"] for r in members], "writer": WRITER, "verifier": VERIFIER}
    store[h] = out; return out

def run(rows, session=None, limit=None):
    import requests
    cache = util.load_json(enrich.CACHE, {}); rows = [r for r in rows if r["doi"] in cache]
    if len(rows) < 30: raise SystemExit("Only %d enriched papers. Run  python run.py --enrich  first." % len(rows))
    groups, T = group(rows, cache)
    print("%d papers -> %d questions (>=%d papers each, threshold %.2f), covering %d papers" % (len(rows), len(groups), MIN_PAPERS, T, sum(map(len, groups))))
    store = util.load_json(QCACHE, {})
    key = llm.get_key(); session = session or requests.Session(); n = 0
    for g in (groups[:limit] if limit else groups):
        answer(session, key, [rows[i] for i in g], cache, store); n += 1
        if n % 5 == 0:
            util.save_json(QCACHE, store); print("  ...", n, "questions answered", flush=True)
    util.save_json(QCACHE, store)
    st = [v["status"] for v in store.values()]; print("Done. verified: %d | partly: %d | no consensus: %d" % (st.count("verified"), st.count("partly verified"), st.count("no consensus")))
    return store
