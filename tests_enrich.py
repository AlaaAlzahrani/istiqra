"""Offline test of enrich.py with a fake Anthropic API (no key, no network)."""
import sys, os, json, csv; sys.path.insert(0, "src")
import enrich
os.makedirs("data", exist_ok=True); os.makedirs("output", exist_ok=True)
enrich.CACHE = "data/enrich_cache_test.json"
if os.path.exists(enrich.CACHE): os.remove(enrich.CACHE)
os.environ["ANTHROPIC_API_KEY"] = "test-key"
rows = [dict(doi="10.1/e%d" % i, title="Arabic reading in children %d" % i, journal="J", year="2026", pub_date="2026-0%d-01" % (i % 9 + 1), wos_categories="Linguistics", wos_index="x", issn="0090-6905",
             abstract=("We examined Arabic reading and vocabulary in 40 children learning to read. " * 4) if i != 3 else "", oa_link="", openalex_id="W%d" % i, new_this_run="Y") for i in range(12)]
with open("output/results_test.csv", "w", newline="", encoding="utf-8-sig") as _f:
    w = csv.DictWriter(_f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
class R:
    def __init__(s, code, js=None, text=""): s.status_code = code; s._js = js; s.text = text
    def json(s): return s._js
    def raise_for_status(s):
        if s.status_code >= 400: raise RuntimeError("http %d" % s.status_code)
class S:
    n = 0; sent = []
    def post(s, url, headers=None, data=None, timeout=0):
        s.n += 1; body = json.loads(data); s.sent.append(body)
        title = body["messages"][0]["content"]
        if s.n == 2: return R(429, text="rate")                                   # transient rate limit, must be retried
        if "reading in children 5" in title:                                      # model invents a number AND a name -> must be flagged
            txt = 'Sure! {"question": "Do 300 children in Cairo read Arabic faster?", "eli5": "Kids in Cairo read faster when the words have little marks that show how to say them, like a map for words."}'
        elif "reading in children 7" in title: txt = "I cannot do that"             # unparseable -> must not be cached
        else: txt = '{"question": "Do vowel marks help children read Arabic words?", "eli5": "Some Arabic words have tiny marks that show how to say them. We checked if the marks help kids read, like a map helps you find a toy."}'
        return R(200, {"content": [{"type": "text", "text": txt}]})
S.time = None
import time; time.sleep = lambda x: None                                           # no waiting in tests
sess = S()
cache = enrich.run(limit=None, session=sess, workers=1, results_csv="output/results_test.csv")
print("cached:", len(cache), "| requests sent:", sess.n)
assert "10.1/e3" not in cache, "paper with no abstract must be skipped"
assert "10.1/e7" not in cache, "unparseable answer must not be cached"
assert any("numbers_not_in_abstract" in f for f in cache["10.1/e5"]["flags"]), cache["10.1/e5"]
assert any("names_not_in_source" in f for f in cache["10.1/e5"]["flags"]), cache["10.1/e5"]
assert sess.sent[0]["system"].startswith("You rewrite") and "temperature" in sess.sent[0]
before = sess.n; enrich.run(session=sess, workers=1, results_csv="output/results_test.csv")
print("second run extra requests (only the unparseable one may be retried):", sess.n - before)
assert sess.n - before <= 1
print("ENRICH TEST OK; flags on invented item:", cache["10.1/e5"]["flags"])
os.remove(enrich.CACHE); os.remove("output/results_test.csv")
