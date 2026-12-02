"""Per paper, from its title and abstract only: the question it asks, problem, method, results, a plain summary,
an "explain like I'm 5" version and keywords. Uses the Anthropic API (ANTHROPIC_API_KEY in .env).

  python run.py --enrich [--limit 50]
  python run.py --enrich-score output/enrich_sample.csv     (score your blind check of a sample)

Results are cached in data/enrich_cache.json, so a stopped run resumes and no paper is paid for twice."""
import os
import random
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

import config
import corpus
import llm
import util

VERSION = "v2"           # bump to redo every paper after changing the prompt
MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-haiku-5-5")
CACHE = "data/enrich_cache.json"
SAMPLE = "output/enrich_sample.csv"
MIN_ABSTRACT = 200       # characters; shorter abstracts give the model nothing to ground on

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
    """Reply -> cache entry with short keys (q, e5, p, m, r, s, k), or None if unusable."""
    d = llm.parse_json(text)
    if not d:
        return None
    try:
        keywords = d.get("keywords") or []
        return {"q": str(d["question"]).strip(),
                "e5": str(d["eli5"]).strip(),
                "p": str(d.get("problem", "")).strip(),
                "m": str(d.get("method", "")).strip(),
                "r": str(d.get("results", "")).strip(),
                "s": str(d.get("summary", "")).strip(),
                "k": [str(x).strip() for x in keywords][:6] if isinstance(keywords, list) else []}
    except KeyError:
        return None


def check(out, title, abstract):
    """Cheap automatic flags. They do not prove faithfulness; the blind sample does."""
    flags = []
    question, eli5 = out["q"], out["e5"]
    if not question.endswith("?"):
        flags.append("question_no_qmark")
    if len(question.split()) > 30:
        flags.append("question_long")
    if not 12 <= len(eli5.split()) <= 90:
        flags.append("eli5_length")
    source = (title + " " + abstract).lower()
    numbers = [n for n in set(re.findall(r"\d+(?:[.,]\d+)?", question + " " + eli5)) if n not in source]
    if numbers:
        flags.append("numbers_not_in_abstract:" + ",".join(numbers[:3]))
    names = set()                      # capitalised words that do not start a sentence
    for sentence in re.split(r"(?<=[.?!])\s+", question + " " + eli5):
        names.update(re.findall(r"(?<!^)(?<![.?!]\s)\b[A-Z][a-z]{3,}\b", sentence))
    missing = [w for w in names if w.lower() not in source]
    if missing:
        flags.append("names_not_in_source:" + ",".join(sorted(missing)[:3]))
    return flags


def candidates(results_csv=config.RESULTS, scopes=("core", "adjacent")):
    """Papers that survive every filter: core before adjacent, newest first."""
    rows = [r for r in corpus.load(results_csv).rows if r["scope"] in scopes]
    rows.sort(key=lambda r: r.get("pub_date", ""), reverse=True)
    rows.sort(key=lambda r: r["scope"] != "core")          # stable sort keeps the date order inside each scope
    return rows


def is_done(cache, doi):
    entry = cache.get(doi, {})
    return entry.get("v") == VERSION and entry.get("model") == MODEL


def run(limit=None, session=None, workers=4, results_csv=config.RESULTS):
    cache = util.load_json(CACHE, {})
    rows = candidates(results_csv)
    todo = [r for r in rows if not is_done(cache, r["doi"])]
    no_abstract = [r for r in todo if len((r.get("abstract") or "").strip()) < MIN_ABSTRACT]
    todo = [r for r in todo if r not in no_abstract]
    print("Papers in core+adjacent: %d | already done: %d | no usable abstract (skipped): %d | to do: %d"
          % (len(rows), len(rows) - len(todo) - len(no_abstract), len(no_abstract), len(todo)))
    if limit:
        todo = todo[:limit]
        print("Limited to", limit, "papers this run")
    if not todo:
        return cache

    key = llm.get_key()
    session = session or requests.Session()
    lock = threading.Lock()
    done = unparseable = 0

    def work(row):
        reply = llm.ask(session, key, SYSTEM, "Title: " + row["title"] + "\n\nAbstract: " + row["abstract"][:3500], MODEL)
        return row, parse(reply)

    try:
        with ThreadPoolExecutor(workers) as pool:
            for future in as_completed([pool.submit(work, r) for r in todo]):
                row, out = future.result()
                with lock:
                    if out is None:
                        unparseable += 1
                    else:
                        out.update(flags=check(out, row["title"], row["abstract"]), v=VERSION, model=MODEL)
                        cache[row["doi"]] = out
                    done += 1
                    if done % 25 == 0:
                        util.save_json(CACHE, cache)
                        print("  ...", done, "/", len(todo), "done,", unparseable, "unparseable", flush=True)
    except KeyboardInterrupt:
        print("\nStopped. Saving what is done...")
    util.save_json(CACHE, cache)
    print("Done. cached: %d | unparseable this run: %d | auto-flagged for review: %d"
          % (len(cache), unparseable, sum(1 for v in cache.values() if v.get("flags"))))
    make_sample(cache, rows)
    return cache


def make_sample(cache, rows, n=40, path=None):
    """A random sheet of papers for you to check by hand: does the AI text say only what the abstract supports?"""
    path = path or SAMPLE
    by_doi = {r["doi"]: r for r in rows}
    ids = [d for d in cache if d in by_doi]
    random.seed(3)
    picked = random.sample(ids, min(n, len(ids)))
    util.write_csv(path, [{"doi": d, "title": by_doi[d]["title"], "abstract": by_doi[d]["abstract"][:1500],
                           "question": cache[d]["q"], "eli5": cache[d]["e5"],
                           "auto_flags": "|".join(cache[d].get("flags", [])), "faithful(Y/N)": "", "notes": ""}
                          for d in picked])
    print("Blind check sheet: %s (%d papers). For each, answer Y/N: does question+eli5 say ONLY what the abstract "
          "supports?" % (path, len(picked)))


def score(path):
    rated = [r for r in util.read_csv(path) if r.get("faithful(Y/N)", "").strip()]
    faithful = [r for r in rated if r["faithful(Y/N)"].strip().upper().startswith("Y")]
    flagged = [r for r in rated if r.get("auto_flags")]
    flagged_faithful = [r for r in flagged if r in faithful]
    print("rated: %d | faithful: %d (%.0f%%)" % (len(rated), len(faithful), 100.0 * len(faithful) / max(1, len(rated))))
    print("auto-flagged items rated: %d, of which faithful: %d  (if flagged items are mostly NOT faithful, "
          "the flags are useful)" % (len(flagged), len(flagged_faithful)))
    print("Target: >= 95% faithful. Below that, do not trust the eli5 text; the question field is usually safer.")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "score":
        score(args[1])
    else:
        run(limit=int(args[args.index("--limit") + 1]) if "--limit" in args else None)
