"""Ctrl+C in the middle of a collection, then a rerun: it resumes from the last checkpoint and loses nothing."""
import os
import unittest

from common import isolate

import pipeline
from openalex import OpenAlex

PAGES, PER_PAGE, STOP_AT = 12, 3, 8


def make_work(i):
    source = {"display_name": "J", "type": "journal", "issn": ["0090-6905"], "issn_l": "0090-6905"}
    if i == 1:     # fails the relevance rule; its title checks that Unicode survives the rejected-papers file
        title, words = "Ḥadīth sources in Arabic manuscripts Ḥ", ["Arabic", "gum"]
    else:
        title, words = "Arabic reading study ünïcode Ḥ %d" % i, ["Arabic", "reading", "children", "language"]
    return {"id": "https://openalex.org/W%d" % i, "doi": "https://doi.org/10.1/t%d" % i, "title": title,
            "abstract_inverted_index": {w: [n] for n, w in enumerate(words)},
            "publication_year": 2026, "publication_date": "2026-01-01", "best_oa_location": None,
            "primary_location": {"source": source}, "locations": []}


class Response:
    status_code = 200

    def __init__(self, data):
        self.data = data

    def json(self):
        return self.data

    def raise_for_status(self):
        pass


class FakeSession:
    """Serves PAGES pages of PER_PAGE works; the first request for page STOP_AT raises KeyboardInterrupt."""

    def __init__(self):
        self.pages_requested = []
        self.interrupt = True

    def get(self, url, params=None, timeout=0):
        cursor = params.get("cursor")
        if params.get("per_page") == 1 and cursor is None:
            return Response({"meta": {"count": PAGES * PER_PAGE}, "results": []})
        page = 0 if cursor == "*" else int(cursor[1:])
        self.pages_requested.append(page)
        if page == STOP_AT and self.interrupt:
            self.interrupt = False
            raise KeyboardInterrupt()
        results = [make_work(page * PER_PAGE + k) for k in range(PER_PAGE)]
        next_cursor = "c%d" % (page + 1) if page + 1 < PAGES else None
        return Response({"meta": {"next_cursor": next_cursor}, "results": results})


class ResumeTest(unittest.TestCase):
    def setUp(self):
        self.folder = isolate(self)

    def checkpoints(self):
        return [f for f in os.listdir(self.folder) if f.startswith("checkpoint_")]

    def test_resumes_after_interrupt(self):
        session = FakeSession()
        client = OpenAlex(session)
        with self.assertRaises(KeyboardInterrupt):
            pipeline.run(client=client, outdir=self.folder)
        self.assertTrue(self.checkpoints())

        session.pages_requested.clear()
        _, rows = pipeline.run(client=client, outdir=self.folder)
        self.assertEqual(session.pages_requested[0], 5, "should resume right after the last checkpoint (page 5)")
        self.assertEqual(len({r["doi"] for r in rows}), PAGES * PER_PAGE - 1)
        with open(os.path.join(self.folder, "rejected_by_relevance.json"), encoding="utf-8") as f:
            self.assertIn("Ḥ", f.read())
        self.assertFalse(self.checkpoints(), "a clean finish removes the checkpoint")


if __name__ == "__main__":
    unittest.main()
