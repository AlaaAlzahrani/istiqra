"""The Web of Science whitelist: journals from Clarivate's Master Journal List (MJL), looked up by ISSN or eISSN."""
import os
import sys

import config
import util
from util import norm_issn


def load(path):
    return [{"title": r["Journal title"].strip(),
             "issn": norm_issn(r["ISSN"]),
             "eissn": norm_issn(r["eISSN"]),
             "publisher": r["Publisher name"].strip(),
             "languages": r["Languages"].strip(),
             "categories": r["Web of Science Categories"].strip(),
             "wos_index": "UNKNOWN(not in file)"}          # the MJL download does not say which index
            for r in util.read_csv(path)]


def load_manual(path):
    """Journals you added that are NOT in the MJL. Flagged so they are never taken for verified WoS journals."""
    if not os.path.exists(path):
        return []
    return [{"title": r["Journal title"].strip(),
             "issn": norm_issn(r["ISSN"]),
             "eissn": norm_issn(r["eISSN"]),
             "publisher": "",
             "languages": "",
             "categories": r.get("Note", ""),
             "wos_index": "MANUAL_OVERRIDE(WoS status unverified)"}
            for r in util.read_csv(path)]


def build_index(journals):
    """{issn: journal}. If two journals share an ISSN, the first one wins."""
    index = {}
    for j in journals:
        for issn in (j["issn"], j["eissn"]):
            if issn:
                index.setdefault(issn, j)
    return index


def load_index():
    """MJL plus your manual journals, keyed by ISSN."""
    return build_index(load(config.MJL_CSV) + load_manual(config.MANUAL_CSV))


if __name__ == "__main__":
    journals = load(sys.argv[1] if len(sys.argv) > 1 else config.MJL_CSV)
    print("journals:", len(journals), "| distinct ISSN keys:", len(build_index(journals)),
          "| no ISSN at all:", sum(1 for j in journals if not j["issn"] and not j["eissn"]))
