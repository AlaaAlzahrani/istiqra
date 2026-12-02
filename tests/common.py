"""Test set-up: point every file the code reads or writes at a temp folder and the small fixtures,
so the tests need no keys, no network, no Clarivate file, and never touch data/ or output/."""
import os
import sys
import tempfile
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXTURES = os.path.join(ROOT, "tests", "fixtures")
sys.path.insert(0, os.path.join(ROOT, "src"))

import config      # noqa: E402
import exclusions  # noqa: E402
import topics      # noqa: E402


def isolate(test):
    """Call from setUp. Returns the temp folder; everything is undone after the test."""
    tmp = tempfile.TemporaryDirectory()
    test.addCleanup(tmp.cleanup)
    folder = tmp.name
    missing = os.path.join(folder, "missing.txt")
    patches = [(config, "MJL_CSV", os.path.join(FIXTURES, "mjl_sample.csv")),
               (config, "MANUAL_CSV", os.path.join(FIXTURES, "manual_journals.csv")),
               (config, "STATE_FILE", os.path.join(folder, "state.json")),
               (config, "CHECKPOINT_DIR", folder),
               (exclusions, "JOURNALS_FILE", missing),
               (exclusions, "AREAS_FILE", missing),
               (exclusions, "STRICT_FILE", missing),
               (exclusions, "PREMIUM_GLOB", os.path.join(folder, "missing*.csv")),
               (exclusions, "_stoplist", None),
               (exclusions, "_premium", None),
               (topics, "FILE", missing)]
    for module, name, value in patches:
        patcher = mock.patch.object(module, name, value)
        patcher.start()
        test.addCleanup(patcher.stop)
    return folder


def work(n, doi, title, abstract, issns=("0090-6905",), source_type="journal"):
    """A minimal OpenAlex work record."""
    return {"id": "https://openalex.org/W%d" % n, "doi": "https://doi.org/" + doi, "title": title,
            "abstract_inverted_index": {w: [i] for i, w in enumerate(abstract.split())},
            "publication_year": 2026, "publication_date": "2026-03-01", "best_oa_location": None,
            "primary_location": {"source": {"display_name": "J", "type": source_type,
                                            "issn": list(issns), "issn_l": issns[0]}},
            "locations": []}
