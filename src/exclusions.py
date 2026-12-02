"""Journals you want removed everywhere. Edit data/excluded_journals.txt (one name or ISSN per line)."""
import os, re, glob
import util

FILE = "data/excluded_journals.txt"

def _name(s): return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()
def _issn(s):
    s = (s or "").strip().upper().replace("-", "")
    return s if re.fullmatch(r"\d{7}[\dX]", s) else ""

def load(path=FILE):
    names, issns = set(), set()
    if os.path.exists(path):
        for line in open(path, encoding="utf-8-sig"):
            line = line.strip()
            if not line or line.startswith("#"): continue
            (issns if _issn(line) else names).add(_issn(line) or _name(line))
    return names, issns

PREMIUM_GLOB = "data/mjl_premium*.csv"; STRICT_FILE = "data/strict.txt"
def premium():
    """ISSNs of journals in the premium indexes (SCIE/SSCI/AHCI), from MJL downloads you put in data/mjl_premium*.csv.
    Returns (set, strict_on). Strict only applies if such files exist AND data/strict.txt says on."""
    if "p" in _cache: return _cache["p"]
    s = set()
    for fn in glob.glob(PREMIUM_GLOB):
        for r in util.read_csv(fn):
            for k, v in r.items():
                if k and "issn" in k.lower() and _issn(v): s.add(_issn(v))
    on = os.path.exists(STRICT_FILE) and open(STRICT_FILE).read().strip().lower() == "on"
    _cache["p"] = (s, bool(s) and on); return _cache["p"]

_cache = {}
def is_excluded(journal="", issn="", issns=()):
    if "x" not in _cache: _cache["x"] = load()
    names, bad = _cache["x"]
    prem, strict = premium()
    if strict and not any(_issn(i) in prem for i in [issn] + list(issns) if _issn(i)) and not (issn or "").upper().startswith("MANUAL"): 
        if (issn or issns): return True
    if not names and not bad: return False
    if _name(journal) in names: return True
    return any(_issn(i) in bad for i in [issn] + list(issns) if _issn(i))

def filter_rows(rows):
    """rows: dicts with 'journal' and 'issn'. Returns (kept, removed_count)."""
    kept = [r for r in rows if not is_excluded(r.get("journal", ""), r.get("issn", ""))]
    return kept, len(rows) - len(kept)

def apply_to_results(path="output/results.csv"):
    """Permanently drop stop-listed journals from results.csv (backup kept as results_before_exclusions.csv)."""
    import shutil
    rows = util.read_csv(path); kept, n = filter_rows(rows)
    if n:
        shutil.copyfile(path, os.path.join(os.path.dirname(path), "results_before_exclusions.csv"))
        util.write_csv(path, kept, list(rows[0].keys()))
    print("Removed %d papers from %s" % (n, path))

# ---------- whole research AREAS you want removed (data/excluded_areas.txt, one area name per line, prefixes allowed)
AREAS_FILE = "data/excluded_areas.txt"
def excluded_areas(path=AREAS_FILE):
    out = []
    if os.path.exists(path):
        for line in open(path, encoding="utf-8-sig"):
            line = line.strip()
            if line and not line.startswith("#"): out.append(_name(line))
    return out
