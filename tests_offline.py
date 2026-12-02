import sys, os, json; sys.path.insert(0, "src")
os.environ["MJL_CSV"] = "data/mjl.csv"
import config, pipeline
config.STATE_FILE = "data/state_test.json"
if os.path.exists(config.STATE_FILE): os.remove(config.STATE_FILE)
def inv(t): 
    ws = t.split(); return {w: [i] for i, w in enumerate(ws)}
def W(i, doi, title, abs_, issns, jtype="journal"):
    return {"id": f"https://openalex.org/W{i}", "doi": f"https://doi.org/{doi}", "title": title, "abstract_inverted_index": inv(abs_),
            "publication_year": 2026, "publication_date": "2026-03-01", "best_oa_location": None,
            "primary_location": {"source": {"display_name": "X", "type": jtype, "issn": issns, "issn_l": issns[0]}}, "locations": []}
FIX = [
 W(1, "10.1/seed", "Vowelization effect in Arabic reading", "We review diacritics and reading in Arabic readers", ["0090-6905", "1573-6555"]),
 W(2, "10.1/gum", "Gum arabic emulsions", "arabic gum used as a stabilizer for food", ["0090-6905"]),
 W(3, "10.1/nonwos", "Arabic dialect syntax", "Arabic syntax and morphology of dialects", ["9999-0000"]),
 W(4, "10.1/dup", "Arabic reading development", "Arabic reading in children learning vocabulary", ["0001-6918"]),
 W(5, "10.1/dup", "Arabic reading development", "Arabic reading in children learning vocabulary", ["0001-6918"]),
 W(6, "10.1/arabnumerals", "Arabic numerals in cognition", "Hindu-Arabic numerals magnitude", ["0001-6918"]),
 W(8, "10.1016/j.ssaho.2025.102281", "Arabic diglossia teaching review", "Arabic diglossia and reading learning in schools", ["2590-2911"]),
 W(7, "10.1/med", "Arabic patients survey", "cardiac outcomes in hospital", ["0001-6918"]),
]
class Fake:
    calls = 1
    def pages(self, path, **kw): yield from FIX
log, out = pipeline.run(client=Fake(), outdir="output_test")
print(log["counts"]); print([(r["doi"], r["new_this_run"]) for r in out])
assert [r["doi"] for r in out] == ["10.1/seed", "10.1/dup", "10.1016/j.ssaho.2025.102281"], out
log2, out2 = pipeline.run(client=Fake(), outdir="output_test")
assert all(r["new_this_run"] == "" for r in out2); print("incremental OK")
