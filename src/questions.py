"""Group papers that address the same problem into questions (3 or more papers each), then write an answer for each
question and check every claim in it. The writer and the checker are different models.
Needs the enrichment cache (python run.py --enrich). Answers are cached in data/questions_cache.json.

  python run.py --questions [--limit N]"""
import hashlib
import os

import numpy as np

import enrich
import llm
import util

WRITER = os.environ.get("ANSWER_MODEL", "claude-sonnet-5-5")
VERIFIER = os.environ.get("VERIFY_MODEL", "claude-haiku-5-5")
CACHE = "data/questions_cache.json"
MIN_PAPERS = 3
MAX_PAPERS_PER_ANSWER = 12
# Clustering distance cut-off. Checked on real summaries: 0.95 gave coherent groups, 1.05 mixed unrelated papers.
THRESHOLD = 0.95
MEMBER_FLOOR = 0.6       # every member must have at least this cosine similarity to its group centre

WRITER_PROMPT = """You write an evidence-based answer to a research question using ONLY the numbered paper records you are given (each has a stated problem, method and results).
Return ONLY JSON: {"question": "<one merged plain-English question, max 25 words, ends with ?>", "answer": "<3 to 5 sentences answering it from the papers; say plainly where papers disagree or evidence is thin>",
 "claims": [{"text": "<one factual claim used in the answer>", "papers": [<record numbers that support it>]}]}
Never add facts that are not in the records. Do not cite numbers that are not in the records."""

VERIFIER_PROMPT = """You check claims against source records. For each claim, decide using ONLY the records given:
"supported" (a record states it), "partly" (partly or loosely supported, or over-generalised), or "unsupported" (not in the records or contradicted).
Return ONLY JSON: {"verdicts": [{"i": <claim number>, "v": "supported|partly|unsupported", "why": "<max 15 words>"}]}"""


def group(rows, cache, min_papers=MIN_PAPERS):
    """Cluster papers by the question and problem the AI extracted. Returns lists of row indices, biggest first."""
    from sklearn.cluster import AgglomerativeClustering
    from sklearn.decomposition import TruncatedSVD
    from sklearn.feature_extraction.text import TfidfVectorizer

    def text(row):
        entry = cache.get(row["doi"]) or {}
        return (entry.get("q", "") + " " + entry.get("p", "")) if entry else (row["title"] or "")

    tfidf = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=2,
                            sublinear_tf=True).fit_transform([text(r) for r in rows])
    vectors = TruncatedSVD(min(80, tfidf.shape[1] - 1, tfidf.shape[0] - 1), random_state=0).fit_transform(tfidf)
    vectors /= (np.linalg.norm(vectors, axis=1, keepdims=True) + 1e-9)
    try:
        clustering = AgglomerativeClustering(n_clusters=None, distance_threshold=THRESHOLD,
                                             metric="euclidean", linkage="average")
    except TypeError:            # scikit-learn before 1.2 calls the metric "affinity"
        clustering = AgglomerativeClustering(n_clusters=None, distance_threshold=THRESHOLD,
                                             affinity="euclidean", linkage="average")
    assignments = clustering.fit_predict(vectors)

    groups = []
    for c in np.unique(assignments):
        members = list(np.where(assignments == c)[0])
        while len(members) >= min_papers:          # drop the least typical paper until every member clearly belongs
            centre = vectors[members].mean(0)
            centre /= np.linalg.norm(centre) + 1e-9
            similarity = vectors[members] @ centre
            if similarity.min() >= MEMBER_FLOOR:
                break
            members.pop(int(similarity.argmin()))
        if len(members) >= min_papers:
            groups.append([int(i) for i in members])
    groups.sort(key=len, reverse=True)
    return groups


def record(entry, number):
    return "[%d] problem: %s | method: %s | results: %s" % (number, entry.get("p", "?"), entry.get("m", "?"),
                                                           entry.get("r", "?"))


def status_of(verdicts):
    supported = verdicts.count("supported")
    partly = verdicts.count("partly")
    if supported == len(verdicts):
        return "verified"
    if supported + partly >= 0.5 * len(verdicts):
        return "partly verified"
    return "no consensus"


def answer(session, key, members, cache, store):
    """Write and check the answer for one group. Cached by the group's DOIs and the two model names."""
    dois = sorted(r["doi"] for r in members)
    cache_key = hashlib.md5(("|".join(dois) + WRITER + VERIFIER).encode()).hexdigest()
    if cache_key in store:
        return store[cache_key]
    members = [r for r in members if r["doi"] in cache][:MAX_PAPERS_PER_ANSWER]
    records = "\n".join(record(cache[r["doi"]], i + 1) for i, r in enumerate(members))

    written = llm.parse_json(llm.ask(session, key, WRITER_PROMPT, records, WRITER, 900))
    if not written or not written.get("claims"):
        return None
    claims = written["claims"]
    to_check = "Records:\n" + records + "\n\nClaims:\n" + "\n".join("%d. %s" % (i + 1, c["text"])
                                                                   for i, c in enumerate(claims))
    checked = llm.parse_json(llm.ask(session, key, VERIFIER_PROMPT, to_check, VERIFIER, 700)) or {}
    by_number = {v["i"]: v for v in checked.get("verdicts", []) if isinstance(v, dict)}
    verdicts = [by_number.get(i + 1, {}).get("v", "unsupported") for i in range(len(claims))]

    out = {"question": str(written.get("question", "")).strip(),
           "answer": str(written.get("answer", "")).strip(),
           "status": status_of(verdicts),
           "claims": [{"text": c["text"], "v": verdicts[i], "why": by_number.get(i + 1, {}).get("why", "")}
                      for i, c in enumerate(claims)],
           "n": len(members),
           "dois": [r["doi"] for r in members],
           "writer": WRITER,
           "verifier": VERIFIER}
    store[cache_key] = out
    return out


def run(rows, session=None, limit=None):
    import requests
    cache = util.load_json(enrich.CACHE, {})
    rows = [r for r in rows if r["doi"] in cache]
    if len(rows) < 30:
        raise SystemExit("Only %d enriched papers. Run  python run.py --enrich  first." % len(rows))
    groups = group(rows, cache)
    print("%d papers -> %d questions (>=%d papers each, threshold %.2f), covering %d papers"
          % (len(rows), len(groups), MIN_PAPERS, THRESHOLD, sum(map(len, groups))))
    store = util.load_json(CACHE, {})
    key = llm.get_key()
    session = session or requests.Session()
    for n, members in enumerate(groups[:limit] if limit else groups, 1):
        answer(session, key, [rows[i] for i in members], cache, store)
        if n % 5 == 0:
            util.save_json(CACHE, store)
            print("  ...", n, "questions answered", flush=True)
    util.save_json(CACHE, store)
    statuses = [v["status"] for v in store.values()]
    print("Done. verified: %d | partly: %d | no consensus: %d"
          % (statuses.count("verified"), statuses.count("partly verified"), statuses.count("no consensus")))
    return store
