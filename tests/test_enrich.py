"""AI enrichment against a fake Anthropic API: retries, skipping, caching and the automatic flags."""
import json
import os
import unittest
from unittest import mock

from common import isolate

import enrich
import util

INVENTED = ('Sure! {"question": "Do 300 children in Cairo read Arabic faster?", "eli5": "Kids in Cairo read faster '
            'when the words have little marks that show how to say them, like a map for words."}')
FAITHFUL = ('{"question": "Do vowel marks help children read Arabic words?", "eli5": "Some Arabic words have tiny '
            'marks that show how to say them. We checked if the marks help kids read, like a map helps you find a toy."}')


class Response:
    def __init__(self, code, data=None, text=""):
        self.status_code, self.data, self.text = code, data, text

    def json(self):
        return self.data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError("http %d" % self.status_code)


class FakeAnthropic:
    def __init__(self):
        self.calls = 0
        self.sent = []

    def post(self, url, headers=None, data=None, timeout=0):
        self.calls += 1
        body = json.loads(data)
        self.sent.append(body)
        prompt = body["messages"][0]["content"]
        if self.calls == 2:
            return Response(429, text="rate limited")              # must be retried
        if "reading in children 5" in prompt:
            text = INVENTED                                         # invents a number and a place: must be flagged
        elif "reading in children 7" in prompt:
            text = "I cannot do that"                               # unparseable: must not be cached
        else:
            text = FAITHFUL
        return Response(200, {"content": [{"type": "text", "text": text}]})


def paper(i):
    abstract = "We examined Arabic reading and vocabulary in 40 children learning to read. " * 4 if i != 3 else ""
    return {"doi": "10.1/e%d" % i, "title": "Arabic reading in children %d" % i, "journal": "J", "year": "2026",
            "pub_date": "2026-0%d-01" % (i % 9 + 1), "wos_categories": "Linguistics", "wos_index": "x",
            "issn": "0090-6905", "abstract": abstract, "oa_link": "", "openalex_id": "W%d" % i, "new_this_run": "Y"}


class EnrichTest(unittest.TestCase):
    def setUp(self):
        folder = isolate(self)
        self.results = os.path.join(folder, "results.csv")
        util.write_csv(self.results, [paper(i) for i in range(12)])
        for patcher in (mock.patch.object(enrich, "CACHE", os.path.join(folder, "cache.json")),
                        mock.patch.object(enrich, "SAMPLE", os.path.join(folder, "sample.csv")),
                        mock.patch("llm.get_key", return_value="test-key"),
                        mock.patch("time.sleep")):
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_enrich(self):
        api = FakeAnthropic()
        cache = enrich.run(session=api, workers=1, results_csv=self.results)
        self.assertNotIn("10.1/e3", cache, "a paper with no abstract is skipped")
        self.assertNotIn("10.1/e7", cache, "an unparseable reply is not cached")
        flags = cache["10.1/e5"]["flags"]
        self.assertTrue(any(f.startswith("numbers_not_in_abstract") for f in flags), flags)
        self.assertTrue(any(f.startswith("names_not_in_source") for f in flags), flags)
        self.assertTrue(api.sent[0]["system"].startswith("You rewrite"))
        self.assertIn("temperature", api.sent[0])

        before = api.calls
        enrich.run(session=api, workers=1, results_csv=self.results)
        self.assertLessEqual(api.calls - before, 1, "a second run only retries the unparseable paper")


if __name__ == "__main__":
    unittest.main()
