"""Collection filters: whitelist, relevance rule, DOI de-duplication and the 'new this run' marker."""
import unittest

from common import isolate, work

import pipeline

WORKS = [
    work(1, "10.1/seed", "Vowelization effect in Arabic reading", "We review diacritics and reading in Arabic readers",
         ["0090-6905", "1573-6555"]),
    work(2, "10.1/gum", "Gum arabic emulsions", "arabic gum used as a stabilizer for food"),
    work(3, "10.1/nonwos", "Arabic dialect syntax", "Arabic syntax and morphology of dialects", ["9999-0000"]),
    work(4, "10.1/dup", "Arabic reading development", "Arabic reading in children learning vocabulary", ["0001-6918"]),
    work(5, "10.1/dup", "Arabic reading development", "Arabic reading in children learning vocabulary", ["0001-6918"]),
    work(6, "10.1/numerals", "Arabic numerals in cognition", "Hindu-Arabic numerals magnitude", ["0001-6918"]),
    work(8, "10.1016/j.ssaho.2025.102281", "Arabic diglossia teaching review",
         "Arabic diglossia and reading learning in schools", ["2590-2911"]),
    work(7, "10.1/med", "Arabic patients survey", "cardiac outcomes in hospital", ["0001-6918"]),
]


class FakeClient:
    calls = 1

    def pages(self, path, **kw):
        yield from WORKS


class CollectionTest(unittest.TestCase):
    def setUp(self):
        self.folder = isolate(self)

    def test_keeps_only_whitelisted_relevant_unique_papers(self):
        log, rows = pipeline.run(client=FakeClient(), outdir=self.folder)
        # Gum arabic, numerals and the hospital survey fail the relevance rule; 9999-0000 is not a WoS journal;
        # the manual journal (2590-2911) is trusted; the duplicate DOI appears once.
        self.assertEqual([r["doi"] for r in rows], ["10.1/seed", "10.1/dup", "10.1016/j.ssaho.2025.102281"])
        self.assertEqual(log["counts"]["rejected_by_relevance"], 3)
        self.assertTrue(all(r["new_this_run"] == "Y" for r in rows))

    def test_second_run_marks_nothing_new(self):
        pipeline.run(client=FakeClient(), outdir=self.folder)
        _, rows = pipeline.run(client=FakeClient(), outdir=self.folder)
        self.assertTrue(rows)
        self.assertTrue(all(r["new_this_run"] == "" for r in rows))


if __name__ == "__main__":
    unittest.main()
