import time, requests
from config import OPENALEX, API_KEY

class OA:
    def __init__(self, session=None):
        self.s = session or requests.Session()
        self.calls = 0
    def get(self, path, **params):
        params = {k: v for k, v in params.items() if v is not None}
        if API_KEY: params["api_key"] = API_KEY
        last = None
        for attempt in range(8):
            try:
                r = self.s.get(f"{OPENALEX}/{path}", params=params, timeout=60)
            except requests.exceptions.RequestException as e:
                last = type(e).__name__          # never echo the URL: it contains the API key
                time.sleep(min(2 ** attempt, 30)); continue
            self.calls += 1
            if r.status_code in (429, 500, 502, 503):
                time.sleep(2 ** attempt); continue
            r.raise_for_status()
            return r.json()
        if last:
            raise RuntimeError("Network error contacting OpenAlex after 8 tries (" + last + "). Check VPN/antivirus/firewall.") from None
        raise RuntimeError(f"OpenAlex failed after retries: {path}")
    def pages(self, path, per_page=100, max_pages=None, start_cursor="*", on_page=None, **params):
        cursor = start_cursor; n = 0
        while cursor:
            if max_pages and n >= max_pages: break
            n += 1
            d = self.get(path, per_page=per_page, cursor=cursor, **params)
            for x in d["results"]: yield x
            cursor = d["meta"].get("next_cursor")
            if on_page: on_page(cursor, n)          # called only after every work of this page was consumed
            if not d["results"]: break
