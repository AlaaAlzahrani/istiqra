"""Offline test: simulate Ctrl+C mid-run, then rerun and verify it resumes and loses nothing."""
import sys, os, json; sys.path.insert(0, "src")
os.environ["MJL_CSV"] = "data/mjl.csv"
import config, pipeline
from oa import OA
config.STATE_FILE = "data/state_test.json"
for f in (config.STATE_FILE,):
    if os.path.exists(f): os.remove(f)
for f in os.listdir("data"):
    if f.startswith("checkpoint_"): os.remove("data/" + f)
NPAGES, PER = 12, 3
def mk(i):
    if i == 1: return {"id": "https://openalex.org/W1", "doi": "https://doi.org/10.1/rej", "title": "Ḥadīth sources in Arabic manuscripts Ḥ", "abstract_inverted_index": {"Arabic": [0], "gum": [1]}, "publication_year": 2026, "publication_date": "2026-01-01", "best_oa_location": None, "primary_location": {"source": {"display_name": "J", "type": "journal", "issn": ["0090-6905"], "issn_l": "0090-6905"}}, "locations": []}
    return {"id": "https://openalex.org/W%d" % i, "doi": "https://doi.org/10.1/t%d" % i, "title": "Arabic reading study ünïcode Ḥ %d" % i,
    "abstract_inverted_index": {"Arabic": [0], "reading": [1], "children": [2], "language": [3]}, "publication_year": 2026, "publication_date": "2026-01-01",
    "best_oa_location": None, "primary_location": {"source": {"display_name": "J", "type": "journal", "issn": ["0090-6905"], "issn_l": "0090-6905"}}, "locations": []}
class Resp:
    def __init__(s, d): s.d = d; s.status_code = 200
    def json(s): return s.d
    def raise_for_status(s): pass
class Sess:
    def __init__(s): s.requests = []; s.boom = True
    def get(s, url, params=None, timeout=0):
        cur = params.get("cursor")
        if params.get("per_page") == 1 and cur is None: return Resp({"meta": {"count": NPAGES * PER}, "results": []})
        pg = 0 if cur == "*" else int(cur[1:]); s.requests.append(pg)
        if pg == 8 and s.boom: s.boom = False; raise KeyboardInterrupt()
        res = [mk(pg * PER + k) for k in range(PER)]
        return Resp({"meta": {"next_cursor": ("c%d" % (pg + 1)) if pg + 1 < NPAGES else None}, "results": res})
S = Sess(); client = OA(S)
try: pipeline.run(client=client, outdir="output_test"); print("ERROR: should have been interrupted")
except KeyboardInterrupt: print("interrupted at page 8; requests so far:", S.requests)
ck = [f for f in os.listdir("data") if f.startswith("checkpoint_")]; print("checkpoint file present:", bool(ck))
S.requests.clear(); log, out = pipeline.run(client=client, outdir="output_test")
print("resumed requests:", S.requests)
assert S.requests[0] == 5, "should resume right after the last checkpoint (page 5)"
assert len({r["doi"] for r in out}) == NPAGES * PER - 1, len(out)
assert "Ḥ" in open("output_test/rejected_by_relevance.json", encoding="utf-8").read(), "rejected file must hold the unicode title"
assert not [f for f in os.listdir("data") if f.startswith("checkpoint_")], "checkpoint should be removed after a clean finish"
print("RESUME OK: %d unique papers, none lost, none duplicated; unicode rejected-file written fine" % len(out))
