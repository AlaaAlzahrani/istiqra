"""Things you removed by hand, read from plain-text files in data/:
  excluded_journals.txt   one journal name or ISSN per line (made with the journal review page)
  excluded_areas.txt      one research-area name, or its first words, per line
  strict.txt              'on' keeps only SCIE/SSCI/AHCI journals listed in data/mjl_premium*.csv"""
import glob
import os
import re
import shutil

import config
import util
from util import norm_issn

JOURNALS_FILE = "data/excluded_journals.txt"
AREAS_FILE = "data/excluded_areas.txt"
STRICT_FILE = "data/strict.txt"
PREMIUM_GLOB = "data/mjl_premium*.csv"

_stoplist = None
_premium = None


def name_key(name):
    """Journal or area name reduced to lowercase words, so punctuation and case never matter."""
    return re.sub(r"[^a-z0-9]+", " ", (name or "").lower()).strip()


def load_stoplist(path=None):
    """Returns (journal name keys, ISSNs)."""
    names, issns = set(), set()
    for line in util.read_list(path or JOURNALS_FILE):
        if norm_issn(line):
            issns.add(norm_issn(line))
        else:
            names.add(name_key(line))
    return names, issns


def premium():
    """Returns (ISSNs in the premium indexes, strict mode on?). Strict needs both the files and strict.txt = on."""
    global _premium
    if _premium is None:
        issns = set()
        for path in glob.glob(PREMIUM_GLOB):
            for row in util.read_csv(path):
                for col, value in row.items():
                    if col and "issn" in col.lower() and norm_issn(value):
                        issns.add(norm_issn(value))
        strict = [line.lower() for line in util.read_list(STRICT_FILE)][:1] == ["on"]
        _premium = (issns, bool(issns) and strict)
    return _premium


def is_excluded(journal="", issn="", issns=()):
    global _stoplist
    if _stoplist is None:
        _stoplist = load_stoplist()
    names, bad_issns = _stoplist
    all_issns = [norm_issn(i) for i in [issn, *issns] if norm_issn(i)]
    premium_issns, strict = premium()
    if strict and (issn or issns) and not any(i in premium_issns for i in all_issns) \
            and not (issn or "").upper().startswith("MANUAL"):
        return True
    if name_key(journal) in names:
        return True
    return any(i in bad_issns for i in all_issns)


def filter_rows(rows):
    """rows: dicts with 'journal' and 'issn'. Returns (kept rows, number removed)."""
    kept = [r for r in rows if not is_excluded(r.get("journal", ""), r.get("issn", ""))]
    return kept, len(rows) - len(kept)


def apply_to_results(path=config.RESULTS):
    """Drop stop-listed journals from results.csv for good (backup: results_before_exclusions.csv)."""
    rows = util.read_csv(path)
    kept, removed = filter_rows(rows)
    if removed:
        shutil.copyfile(path, os.path.join(os.path.dirname(path), "results_before_exclusions.csv"))
        util.write_csv(path, kept, list(rows[0].keys()))
    print("Removed %d papers from %s" % (removed, path))


def excluded_areas(path=None):
    return [name_key(line) for line in util.read_list(path or AREAS_FILE)]
