"""OpenAlex API client (retries, cursor paging) and helpers for reading its work records."""
import os
import time

import requests

import config
from util import norm_issn

RETRY_STATUS = (429, 500, 502, 503)
WORK_FIELDS = "id,doi,title,publication_year,primary_location,locations,abstract_inverted_index"


class OpenAlex:
    def __init__(self, session=None):
        self.session = session or requests.Session()
        self.calls = 0
        self.api_key = os.environ.get("OPENALEX_API_KEY", "")

    def get(self, path, **params):
        params = {k: v for k, v in params.items() if v is not None}
        if self.api_key:
            params["api_key"] = self.api_key
        network_error = None
        for attempt in range(8):
            try:
                r = self.session.get(config.OPENALEX + "/" + path, params=params, timeout=60)
            except requests.exceptions.RequestException as e:
                network_error = type(e).__name__        # never print the URL: it contains the API key
                time.sleep(min(2 ** attempt, 30))
                continue
            self.calls += 1
            if r.status_code in RETRY_STATUS:
                time.sleep(2 ** attempt)
                continue
            r.raise_for_status()
            return r.json()
        if network_error:
            raise RuntimeError("Network error contacting OpenAlex after 8 tries (%s). "
                               "Check VPN/antivirus/firewall." % network_error) from None
        raise RuntimeError("OpenAlex failed after retries: " + path)

    def pages(self, path, per_page=100, max_pages=None, start_cursor="*", on_page=None, **params):
        """Yields every result, page by page. on_page(next_cursor, page_number) runs after a page is fully consumed."""
        cursor, page = start_cursor, 0
        while cursor:
            if max_pages and page >= max_pages:
                break
            page += 1
            data = self.get(path, per_page=per_page, cursor=cursor, **params)
            for item in data["results"]:
                yield item
            cursor = data["meta"].get("next_cursor")
            if on_page:
                on_page(cursor, page)
            if not data["results"]:
                break


def work_issns(work):
    """Normalised ISSNs of every journal the work appears in."""
    out = []
    for location in [work.get("primary_location") or {}] + (work.get("locations") or []):
        source = location.get("source") or {}
        if source.get("type") not in (None, "journal"):
            continue
        for issn in (source.get("issn") or []) + [source.get("issn_l")]:
            if issn:
                out.append(norm_issn(issn))
    return [x for x in out if x]


def abstract_text(work):
    """OpenAlex stores abstracts as {word: [positions]}; rebuild the text."""
    inverted = work.get("abstract_inverted_index")
    if not inverted:
        return ""
    words = {}
    for word, positions in inverted.items():
        for i in positions:
            words[i] = word
    return " ".join(words[i] for i in sorted(words))
