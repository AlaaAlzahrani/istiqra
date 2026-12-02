"""Per paper, using ONLY its title+abstract: the question it investigates, problem, method, results, a plain summary,
an 'explain like I'm 5' version and keywords. Calls the Anthropic API (key in .env as ANTHROPIC_API_KEY; separate from claude.ai).
Usage:  python run.py --enrich [--limit 50]      score your blind check:  python run.py --enrich-score output/enrich_sample.csv
Results are cached in data/enrich_cache.json (resumable, nothing is paid for twice)."""
import os, sys, re, random, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import requests, llm, util, corpus

VERSION = "v2"
MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-haiku-5-5")
CACHE = "data/enrich_cache.json"
SYSTEM = """You rewrite scientific abstracts for a reading-list map. Use ONLY the title and abstract you are given.
Never add facts, numbers, names, places, methods or conclusions that are not in the text. If the abstract does not state something, write "Not stated in the abstract." for that field (for "results", say what the researchers wanted to find out instead of what they found).
Return ONLY a JSON object with these keys:
"question": the main question the paper investigates, ONE plain-English question of at most 25 words, ending with "?".
"problem": the problem or gap the paper addresses, one sentence.
"method": what the researchers did (design, data, participants, tools), one sentence.
"results": what they found, one or two sentences, only what the abstract states.
"summary": a 2-sentence plain summary.
"eli5": an explanation for a five-year-old in 2 to 4 short sentences, very simple words, faithful to the abstract.
"keywords": a list of 3 to 6 short keywords."""

def parse(text):
    d = llm.parse_json(text)
    if not d: return None
    try:
        kw = d.get("keywords") or []
        return {"q": str(d["question"]).strip(), "e5": str(d["eli5"]).strip(), "p": str(d.get("problem", "")).strip(),
                "m": str(d.get("method", "")).strip(), "r": str(d.get("results", "")).strip(), "s": str(d.get("summary", "")).strip(),
                "k": [str(x).strip() for x in kw][:6] if isinstance(kw, list) else []}
    except KeyError:
        return None

def check(out, title, abstract):
    """Cheap automatic faithfulness flags. They do NOT prove faithfulness; the blind sample does."""
    f = []; q, e = out["q"], out["e5"]
    if not q.endswith("?"): f.append("question_no_qmark")
    if len(q.split()) > 30: f.append("question_long")
    if not 12 <= len(e.split()) <= 90: f.append("eli5_length")
    src = (title + " " + abstract).lower()
    nums = [n for n in set(re.findall(r"\d+(?:[.,]\d+)?", q + " " + e)) if n not in src]
    if nums: f.append("numbers_not_in_abstract:" + ",".join(nums[:3]))
    names = set()
    for sent in re.split(r"(?<=[.?!])\s+", q + " " + e):
        for w in re.findall(r"(?<!^)(?<![.?!]\s)\b[A-Z][a-z]{3,}\b", sent): names.add(w)
    miss = [w for w in names if w.lower() not in src]
    if miss: f.append("names_not_in_source:" + ",".join(sorted(miss)[:3]))
    return f

def candidates(results_csv="output/results.csv", scopes=("core", "adjacent")):
    """Papers that survive every filter (journal stop-list, scope, areas, topics): newest first, core before adjacent."""
    rows = [r for r in corpus.load(results_csv).rows if r["scope"] in scopes]
    rows.sort(key=lambda r: r.get("pub_date", ""), reverse=True)
    rows.sort(key=lambda r: r["scope"] != "core")          # stable: core first
    return rows

def run(limit=None, session=None, workers=4, results_csv="output/results.csv"):
    cache = util.load_json(CACHE, {}); rows = candidates(results_csv)
    todo = [r for r in rows if not (cache.get(r["doi"], {}).get("v") == VERSION and cache[r["doi"]].get("model") == MODEL)]
    noabs = [r for r in todo if len((r.get("abstract") or "").strip()) < 200]
    todo = [r for r in todo if r not in noabs]
    print("Papers in core+adjacent: %d | already done: %d | no usable abstract (skipped, nothing to ground on): %d | to do: %d"
          % (len(rows), len(rows) - len(todo) - len(noabs), len(noabs), len(todo)))
    if limit: todo = todo[:limit]; print("Limited to", limit, "papers this run")
    if not todo: return cache
    key = llm.get_key(); session = session or requests.Session(); lock = threading.Lock(); done = bad = 0

    def work(r):
        txt = llm.ask(session, key, SYSTEM, "Title: " + r["title"] + "\n\nAbstract: " + r["abstract"][:3500], MODEL, 700)
        return r, parse(txt)
    try:
        with ThreadPoolExecutor(workers) as ex:
            for fu in as_completed([ex.submit(work, r) for r in todo]):
                r, out = fu.result()
                with lock:
                    if out is None: bad += 1
                    else:
                        out.update(flags=check(out, r["title"], r["abstract"]), v=VERSION, model=MODEL); cache[r["doi"]] = out
                    done += 1
                    if done % 25 == 0: util.save_json(CACHE, cache); print("  ...", done, "/", len(todo), "done,", bad, "unparseable", flush=True)
    except KeyboardInterrupt:
        print("\nStopped. Saving what is done...")
    util.save_json(CACHE, cache)
    print("Done. cached: %d | unparseable this run: %d | auto-flagged for review: %d" % (len(cache), bad, sum(1 for v in cache.values() if v.get("flags"))))
    make_sample(cache, rows)
    return cache

def make_sample(cache, rows, n=40, path="output/enrich_sample.csv"):
    by = {r["doi"]: r for r in rows}
    ids = [d for d in cache if d in by]; random.seed(3); pick = random.sample(ids, min(n, len(ids)))
    util.write_csv(path, [{"doi": d, "title": by[d]["title"], "abstract": by[d]["abstract"][:1500], "question": cache[d]["q"], "eli5": cache[d]["e5"],
                           "auto_flags": "|".join(cache[d].get("flags", [])), "faithful(Y/N)": "", "notes": ""} for d in pick])
    print("Blind check sheet:", path, "(%d papers). Read each abstract, answer Y/N: does question+eli5 say ONLY what the abstract supports?" % len(pick))

def score(path):
    rows = [r for r in util.read_csv(path) if r.get("faithful(Y/N)", "").strip()]
    y = sum(1 for r in rows if r["faithful(Y/N)"].strip().upper().startswith("Y"))
    fl = [r for r in rows if r.get("auto_flags")]; fy = sum(1 for r in fl if r["faithful(Y/N)"].strip().upper().startswith("Y"))
    print("rated: %d | faithful: %d (%.0f%%)" % (len(rows), y, 100.0 * y / max(1, len(rows))))
    print("auto-flagged items rated: %d, of which faithful: %d  (if flagged items are mostly NOT faithful, the flags are useful)" % (len(fl), fy))
    print("Target: >= 95% faithful. Below that, do not trust the eli5 text; the question field is usually safer.")

if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "score": score(a[1])
    else: run(limit=int(a[a.index("--limit") + 1]) if "--limit" in a else None)
